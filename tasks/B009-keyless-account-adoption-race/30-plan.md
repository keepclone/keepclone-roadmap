# Analysis

## What happens today

```
device A                     server                     device B
GET  /account/key-material -> 404 no_key_material
                                                    <- GET 404 no_key_material
vault.create()                                         vault.create()
PUT  material_A            -> save()   (blind)
                                save()   (blind)    <- PUT material_B
A writes records sealed under keyring A; nobody else can ever open them.
```

- `backend/.../account/KeyMaterialService.kt:37-47` — `store` is a blind
  `save()`, documented as such: "the server cannot tell a newer document from
  an older one without reading both".
- `backend/.../account/KeyMaterialController.kt` — one `PUT`, no precondition.
- `backend/src/main/resources/db/migration/V1__init.sql:72` —
  `account_key_material(account_id pk, material_json)`. One row per account,
  no version column.
- `frontend/lib/auth/domain/auth_service.dart:254-275` —
  `_unlockOrCreateKeys`: `keyMaterial()` returns null on the 404, the device
  generates a keyring, uploads it, and returns it. The kdoc above it records
  the race as undefended.
- `frontend/lib/auth/domain/passphrase_service.dart:135-137` — the other
  writer. It reads, unlocks, rewraps and `PUT`s; it can only run on an
  account that already has material.
- `frontend/lib/core/network/api_client.dart:155-190` — `postJson` already
  tolerates a 204 (`_send` returns `{}` for an empty body), and `ApiException`
  already carries the server's `error` code, so a 409 arrives ready to branch
  on.

## What the ambiguous upload costs

`enrol` fails whole on any `ApiException`, so a device whose upload timed out
drops the keyring it generated. If that upload had in fact landed, the
account's recovery code went with it: the material on the server is opened by
a code that now exists nowhere. Re-enrolling generates a *fresh* keyring and
hits the same wall from the other side. The account is unopenable. Older than
this task, same three lines, and settled by the same re-read.

## Decisions taken in preparation

```yaml
guard:        POST creates (409 key_material_exists), PUT replaces
              (404 no_key_material). The intent rides the verb, so no
              client can adopt by forgetting a flag.
api_version:  stays 1. ADR-0029 §1 calls PUT-no-longer-creating a breaking
              change and would bump it; the maintainer's call is that v1
              has not shipped, no client is deployed and there is no
              production data, so there is no build the bump would
              protect. Named here because the task departs from an ADR.
ambiguity:    the re-read is in scope, and only the re-read. The 409 path
              has to fetch what the winner stored anyway, so trying our own
              recovery code first is three lines on a path that must exist.
residual:     accepted, and deliberately unfixed. A device that cannot
              complete even the re-read - offline throughout, or killed
              mid-upload - still loses the keyring it generated. It costs
              an empty account, because adoption only runs where there are
              no sealed notes; the user starts again and the abandoned
              account is a garbage-collection question for later (created
              long ago, no notes, no devices). No dialog, no keyring kept
              on disk: both were designed in preparation and dropped
              against that cost.
backups:      F045 is not a mitigation here and was not treated as one. An
              export defends against losing the server, and against losing
              keys only if it is plaintext - which is F045's own open
              question.
recording:    docs plus a dated Revisions entry on ADR-0020. No new ADR:
              nothing ADR-0020 argues becomes false.
rejected:     a `version` column with `expected_version` on the write. It
              would also close the concurrent-rewrap lost update, but that
              loss is benign — both wraps hold the same keyring, so a
              passphrase silently fails to take and setting it again fixes
              it — and it costs a migration and a version threaded through
              both client paths.
rejected:     an `expect_absent` flag on PUT. Purely additive, but the
              guard becomes opt-in and the next client races again.
```

# Implementation Strategy

**The server's guard is a row count, not a read.** Both writes become
conditional statements whose affected-row count is the answer:
`insert … on conflict (account_id) do nothing` for create, `update … where
account_id = :accountId` for replace. Zero rows means the precondition
failed. This keeps the check atomic under two concurrent adoptions — a
`existsById` followed by `save()` would let both through, because neither
transaction sees the other's uncommitted row — and it stays inside the rule
the whole slice rests on: the server counts rows, it never looks at the
document. `on conflict do nothing` is already the idiom this backend uses for
idempotent inserts (`backend/doc/architecture/persistence.md`).

**The client settles the race by re-reading, not by guessing.** Adoption
becomes: generate, `POST`, and on *any* failure of that `POST` ask the server
what the account holds now.

```
_adopt(account, secret):
  created = vault.create()
  try:    POST create(created.material) -> return created.keyring
  catch ApiException e:
    stored = GET keyMaterial()        # a failure here propagates as itself
    if stored == null: rethrow e      # the upload never landed
    return _open(stored, secret, ours: created.keyring)

_open(material, secret, {ours}):
  if ours != null and ours.recoveryCode opens material: return that keyring
  if secret is null or blank: throw UnlockFailure(<race message>)
  return vault.unlock(material, secret)
```

Trying `ours` first is what makes the lost response harmless: if our own
upload did land, our own recovery code opens what came back and the enrolment
succeeds on the keys we generated. If it does not open, another device won,
and the user's typed secret is the only way in. One path covers both, and
neither branch ever overwrites.

`_open` is also what the existing "account already has keys" branch calls,
with `ours: null`, so there is one place that turns material plus a secret
into a keyring.

# Files to Modify

## backend

| File | Why |
|---|---|
| `account/KeyMaterialRepository.kt` | two `@Modifying @Query(nativeQuery = true)` writes returning `Int`: `insertIfAbsent`, `replaceExisting`. `@Param` on each argument rather than relying on parameter names surviving compilation |
| `account/KeyMaterialService.kt` | `store` becomes `create` and `replace`; zero rows raises `KeyMaterialExistsException` / `KeyMaterialMissingException`. The "blind replace" kdoc is replaced by what the two verbs now promise |
| `account/KeyMaterialController.kt` | `@PostMapping` create, 204; `@PutMapping` replaces only. The kdoc says which verb adopts and which rewraps |
| `config/ApiExceptionHandler.kt` | `KeyMaterialExistsException` -> 409 `key_material_exists` |
| `test/.../account/KeyMaterialApiTest.kt` | the create/replace cases below |
| `test/.../support/ApiTestClient.kt` | `createKeyMaterial` beside `replaceKeyMaterial` (renamed from `storeKeyMaterial`) |
| `tool/smoke_test.py` | section 2 drives both verbs and both refusals |

## frontend

| File | Why |
|---|---|
| `auth/data/auth_api_client.dart` | `createKeyMaterial` (POST) and `replaceKeyMaterial` (PUT, renamed from `storeKeyMaterial`); each kdoc says what the server refuses |
| `auth/domain/auth_service.dart` | `_unlockOrCreateKeys` splits into `_adopt` and `_open`; the undefended-race kdoc becomes what the client now does |
| `auth/domain/passphrase_service.dart` | one call site: `replaceKeyMaterial` |
| `test/auth/auth_service_test.dart` | fake server answers POST and PUT separately; the race, no-secret and lost-response cases |
| `test/auth/passphrase_service_test.dart` | its fake keeps answering PUT; check nothing there assumed PUT creates |

## docs

| File | Why |
|---|---|
| `doc/encryption.md` (~100-108) | the adoption paragraph: the 404, the create, what a second one gets, and what the loser does. The "not defended against" sentence goes |
| `doc/adr/0020-key-management.md` (Revisions, ~310) | dated entry: adoption is a create the server refuses twice, and `apiVersion` stayed 1 against ADR-0029 §1 because nothing has shipped |
| `backend/doc/architecture/api.md:16-17` | two rows, and a line on the two codes |
| `backend/doc/slices/account/account.md:29` | key material is created once and replaced by a holder |
| `frontend/doc/architecture/keys.md:21-27` | enrolment: adoption, and how the loser lands on the winner's keys |

# Task Checklist

1. `KeyMaterialRepository`: the two conditional writes.
2. `KeyMaterialService`: `create` / `replace`, `KeyMaterialExistsException`,
   kdoc.
3. `KeyMaterialController`: `POST` create (204), `PUT` replace-only.
4. `ApiExceptionHandler`: the 409.
5. `ApiTestClient`: `createKeyMaterial` / `replaceKeyMaterial`; move the
   existing tests that used `PUT` to create onto `POST`.
6. `KeyMaterialApiTest`:
   - adoption stores an account's first key material
   - a second adoption is refused and changes nothing
   - a rewrap replaces what the account had
   - a rewrap of an account with no keys is refused and stores nothing
   - storing key material requires a token, for both verbs
   - the existing opacity, size and cross-account cases, on the right verb
   - **two concurrent adoptions: exactly one wins** — autowire
     `KeyMaterialService`, create an account over the API, release two
     threads from a `CyclicBarrier` into `create`, assert one
     `KeyMaterialExistsException` and that the stored document is the
     winner's. This is the one test that would catch a read-then-write.
7. `smoke_test.py` section 2: `PUT` on a fresh account is 404; `POST` adopts
   and returns 204; a second `POST` is 409 and the document is unchanged;
   `PUT` still rewraps.
8. `AuthApiClient`: `createKeyMaterial` / `replaceKeyMaterial`.
9. `AuthService`: `_adopt` and `_open` as above; the race message names what
   happened — "another device set up this account's keys first, so this one
   needs that device's recovery code" — and must read sensibly inside
   `login_screen.dart`'s existing wrapper.
10. `PassphraseService`: the renamed call.
11. Frontend tests:
    - adopting a keyless account uploads once and keeps those keys
    - losing the race with the winner's recovery code enrols on the winner's
      keys and leaves the server's material untouched
    - losing the race with no secret throws `UnlockFailure`, leaves no
      session, no stored keyring, and the server's material untouched
    - an upload whose answer was lost still enrols, on the uploaded keys
    - an upload that never landed fails with its own error and no session
12. Docs, in the same pass.
13. The done gate.

# Boundaries

- **No `version` column, no migration, no `expected_version`.** The
  concurrent-rewrap lost update stays open, deliberately: both wraps hold the
  same keyring, so the cost is a passphrase that silently did not take, and
  setting it again fixes it. Say so in `50-result.md` rather than fixing it
  here.
- **`apiVersion` stays 1.** Do not touch
  `backend/.../server/ApiVersionProperties.kt` or
  `frontend/lib/core/network/api_version.dart`. This is the maintainer's
  call against ADR-0029 §1 and it is recorded in ADR-0020's revision, not
  re-argued in code.
- **`KeyringVault`'s API does not change.** `create`, `unlock`,
  `withPassphrase`, `withoutPassphrase` stay as they are; the race is settled
  in `AuthService`. Trying a second secret means catching `UnlockFailure`,
  not adding a `tryUnlock`.
- **`login_screen.dart` is not touched** — not its flow, not `_unlockMessage`,
  not the trailing "the recovery kit you saved when the account was created"
  sentence. It reads slightly off on the race path; that is accepted.
- **Enrolment still fails whole.** Do not reorder `enrol`: keys before
  `_reconcileLocalData`, before the session, before either store. A device
  that cannot produce keys must leave no session and no stored keyring.
- **`_reconcileLocalData`, `_rejoinAfterSignOut`, the session and keyring
  stores, and every sync path are out of scope.**
- **The server still never parses `material_json`.** The guard is existence.
  No validation, no comparison of documents, no logging of one.
- **No recovery-kit prompt after adoption.** `RecoveryKitBanner` already asks
  on any device, off the settings record.
- **Nothing is kept for an enrolment that failed.** No pending keyring in the
  keychain, no "write this code down" dialog on the failure branch, no retry
  state. A device that cannot finish adoption leaves an empty account behind
  and the user starts again; that is the decision, not an oversight. The
  failure the user sees stays the ordinary one.

# Definition of done

```sh
cd backend  && ./gradlew test            # green, including the concurrent adoption
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze       # no issues
cd frontend && fvm flutter test          # green
cairn arch check                         # no findings
cairn adr check                          # no findings

grep -rni "not defended against" doc/ frontend/lib backend/src   # nothing
grep -rn  "blind replace" backend/src                            # nothing
grep -rn  "storeKeyMaterial" frontend/lib frontend/test          # nothing
```

By hand, against a stack from `backend/docker compose up --build -d`:

```sh
cd backend && python3 tool/smoke_test.py   # every check passes
```

# Risks

| Risk | What would show it |
|---|---|
| A read-then-write creeps back in (`existsById` + `save`), and two adopters both "succeed" | the two-thread test in step 6; it is the only check that distinguishes them |
| `@Modifying` native queries are a new pattern in this backend — parameter binding or the persistence context fights it | `./gradlew test`; the fallback is `JdbcClient`, as `SnapshotsRepository` already does for statements JPA cannot express |
| The re-read after an ambiguous upload runs while offline and fails too, and the user is told "no key material" instead of "could not reach the server" | the "an upload that never landed" test asserts the original error survives |
| A wrong typed secret on the race path is reported as a bad recovery code, hiding that the account's keys belong to another device now | the no-secret and wrong-secret tests assert on the message |
| `smoke_test.py` is only ever run by hand, so a stale `PUT` there fails on the maintainer's machine | step 7 is in the checklist before the client work, and the gate names the command |
