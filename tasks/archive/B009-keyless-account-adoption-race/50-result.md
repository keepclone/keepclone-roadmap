# Result

## Commit

```
fix(auth): make adopting a keyless account a create the server refuses twice

Two devices enrolling into an account with no key material both generated
a keyring and the later PUT won, leaving the first device writing records
under keys the account no longer names -- unreadable for good, silently.
The same three lines hid an older loss: a device whose upload was answered
ambiguously discarded the keyring it had just uploaded, and with it the
only copy of the recovery code for material the server may already hold.

POST /account/key-material now stores an account's first material and
answers 409 key_material_exists to any later one; PUT stops creating and
answers 404 no_key_material when there is none. Both are single
conditional statements whose affected-row count is the answer, so two
adoptions arriving together cannot both win and the server still never
reads the document. The client settles a refused upload by re-reading:
whatever the POST failed with, it fetches what the account holds and opens
that -- with the recovery code of the keyring it just generated first, so
a lost response lands on the keys it uploaded, and with the user's secret
otherwise. It never writes again.

apiVersion stays 1 against ADR-0029 §1: v1 has not shipped, no client is
deployed, and there is no build the bump would protect.

Closes B009
```

## Summary

Adoption of a keyless account was a blind `PUT`, and the last writer won.
The guard now rides the verb — `POST` creates, `PUT` replaces — and both
refusals are enforced by an affected-row count rather than a read, which is
what makes them hold under two concurrent adoptions. On the client, one
branch settles both failure modes the old code had: losing the race, and
losing the answer to an upload that landed.

Where to look: `KeyMaterialService` and `KeyMaterialRepository` for the
guard, `AuthService._adopt` / `_open` for how the loser lands on the
winner's keys, and `KeyMaterialApiTest.two devices adopting at once leave
exactly one keyring` for the test that distinguishes this from a
read-then-write.

## Changes

### backend

| File | What it now does |
|---|---|
| `account/KeyMaterialRepository.kt` | two `@Modifying` native writes returning `Int`: `insertIfAbsent` (`on conflict do nothing`) and `replaceExisting` (a filtered `update`) |
| `account/KeyMaterialService.kt` | `store` is gone; `create` raises `KeyMaterialExistsException` on zero rows, `replace` raises `KeyMaterialMissingException`. The "blind replace" kdoc is replaced by what each verb promises |
| `account/KeyMaterialController.kt` | `POST` adopts (204), `PUT` rewraps only (204). The kdoc says why the intent rides the verb |
| `config/ApiExceptionHandler.kt` | `KeyMaterialExistsException` -> 409 `key_material_exists` |
| `test/.../account/KeyMaterialApiTest.kt` | 15 cases: adoption, the refused second adoption, the rewrap and the refused rewrap, both verbs' auth, opacity and size on the create, and two threads racing into `create` |
| `test/.../support/ApiTestClient.kt` | `createKeyMaterial` beside `replaceKeyMaterial` (was `storeKeyMaterial`) |
| `tool/smoke_test.py` | section 2 drives both verbs and both refusals, and checks the winner's document is unchanged |

### frontend

| File | What it now does |
|---|---|
| `auth/data/auth_api_client.dart` | `createKeyMaterial` (POST) and `replaceKeyMaterial` (PUT); each kdoc names what the server refuses |
| `auth/domain/auth_service.dart` | `_unlockOrCreateKeys` split into `_unlockOrAdoptKeys`, `_adopt` and `_open`. `_adopt` re-reads on any `ApiException` and rethrows it when nothing came back; `_open` is the one place material plus a secret becomes a keyring, and tries `ours` first |
| `auth/domain/passphrase_service.dart` | the one call site, renamed |
| `test/auth/auth_service_test.dart` | the fake server answers the two verbs separately, refuses a second adoption, and can lose an answer or the whole upload; five cases added |
| `test/auth/login_screen_test.dart` | its fake server learned the same two verbs (see the log) |

### docs

`doc/encryption.md` (adoption is a create, what the loser does, what is still
accepted), `doc/adr/0020-key-management.md` (dated revision: the write
contract, the older loss it closes, and why `apiVersion` stayed 1),
`backend/doc/architecture/api.md` (the `POST` row and the two codes),
`backend/doc/slices/account/account.md` (created once, replaced by a holder,
and why not `existsById` + `save`), `frontend/doc/architecture/keys.md`
(adoption, and how the loser lands on the winner's keys).

## Tests

| Check | Result |
|---|---|
| `cd backend && ./gradlew test` | green — `KeyMaterialApiTest` 15/15, including the two-thread adoption |
| `cd frontend && fvm dart format .` | clean |
| `cd frontend && fvm flutter analyze` | no issues (after regenerating stale build_runner output — see the log) |
| `cd frontend && fvm flutter test` | green, 1262 tests, with the live-backend tests pointed at the stack below |
| `cairn arch check`, `cairn adr check` | no findings |
| the three `grep` rails in the plan | nothing |
| `cd backend && python3 tool/smoke_test.py` | 69/69, by hand |

The by-hand pair ran against a parallel stack rather than the one already on
`:8080`, which belongs to the `main` checkout and is not this task's to
replace: `BACKEND_PORT=8081 docker compose -p keepclone-b009 up --build -d`,
then `smoke_test.py --base-url http://localhost:8081` and the suite with
`--dart-define=KEEPCLONE_SERVER_URL=http://localhost:8081`. Torn down after.
Against the stale `:8080` server the 11 live-backend tests fail with `401` on
`POST /account/key-material`, which is what an un-rebuilt server does; they
pass against a rebuilt one.

Not run: `frontend/tool/golden_path_check.py`, which needs a device and whose
golden path this change does not touch.

## Documentation

Updated: the five files above, in the same pass as the code.

Left alone deliberately:

- **`doc/adr/0029-api-version-negotiation.md`** — the departure from its §1 is
  argued in ADR-0020's revision, where the decision was taken. No edge was
  added between the records; see the log.
- **`login_screen.dart` and its `_unlockMessage` wrapper** — a boundary of the
  plan. The race message reads slightly off inside the existing trailing
  sentence about "the recovery kit you saved when the account was created";
  that is accepted, not overlooked.
- **`backend/doc/architecture/persistence.md`** — the two new statements are
  ordinary uses of the idiom already written up there.

## Follow-up

- **Concurrent rewrap is still a lost update.** Two devices setting a
  passphrase at once: the later `PUT` wins and the earlier wrap is gone. It is
  benign — both wraps hold the same keyring, so the cost is a passphrase that
  silently did not take, and setting it again fixes it — and closing it wants
  a `version` column and an `expected_version` on the write, which the plan
  ruled out.
- **An abandoned empty account.** A device that cannot complete even the
  re-read still loses the keyring it generated, leaving an account with no
  material, no notes and no devices. Collecting those is a garbage-collection
  question nobody has asked yet.
- **`smoke_test.py` and the live-backend tests both assume `:8080`.** Running
  them side by side with another worktree's stack meant passing a URL to each
  by hand; nothing records that this is possible except this file.
