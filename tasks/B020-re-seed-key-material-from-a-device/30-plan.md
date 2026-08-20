# Analysis

## The state, and why nothing gets out of it

`account_key_material` is one row per account, `on delete cascade` from
`accounts`, and no endpoint deletes it — so the only way it goes missing is an
operator restoring a backup that did not carry it (`doc/security.md` names
exactly this). The log survives, the notes are still sealed, and one device
still holds the keyring in its keychain.

```
frontend/lib/auth/domain/passphrase_service.dart  _storedMaterial reads the
    material first and throws on the 404 — the only writer outside enrolment
frontend/lib/auth/domain/auth_service.dart        adoption lives inside enrol,
    and this device is already enrolled
frontend/lib/auth/presentation/passphrase_screen.dart:182-186
    answers no_key_material with "Sign in again with your recovery kit",
    which signs out (clearing local data and the keyring) and then adopts
    with a fresh one — destroying the last copy of the account's keys
```

## What the repair is made of

`Keyring` carries its own recovery code, so a device holding one can rebuild
the material document with no secret from the user:
`KeyringVault._wrapUnderRecoveryCode` already does it inside `create()`; it
needs to become reachable for a keyring that exists.

## The guard, and where it reads from

`Account.lastSeq` is "the highest sequence this account has allocated; 0
before its first write", on a table the `account` slice owns. That answers
"has this account ever written" without a record being read, counted or
parsed — the property ADR-0001 rests on — and without the `account` slice
growing an edge to `sync`.

Every legitimate adoption happens at `lastSeq == 0`: a fresh account cannot
push before it has keys, so the create-account flow and every retry of it
adopt on an untouched log. `lastSeq > 0` with no key material is the damaged
state and nothing else.

## What B009 leaves for this task

`B009` gives `POST /account/key-material` its create semantics and the client
its `_adopt` path. This adds a second refusal to that endpoint and a second
branch to that path: `account_has_records` is not a race to re-read but a
stop.

# Implementation Strategy

**One new refusal and one new route on the server, one new service on the
client, two places that show it.**

```
POST /account/key-material                 adoption
  account.lastSeq > 0        -> 409 account_has_records   (new)
  insert … on conflict → 0   -> 409 key_material_exists   (B009)
  else                       -> 204

POST /account/key-material:restore         the repair               (new)
  insert … on conflict → 0   -> 409 key_material_exists
  else                       -> 204

AccountKeysService (frontend/lib/auth/domain)
  keysMissing()            GET → null means yes
  restoreFromThisDevice()  material = vault.materialFor(keyring); POST
                           :restore. 409 key_material_exists ->
                           "already put back", which is still keys back
```

The order matters: the records check runs before the insert, so an account
that has written is refused whether or not the slot is free.

**Why two routes and not one refusal.** A damaged account has records by
definition, so the guard above would refuse the repair as well — the two
calls are indistinguishable on the wire, and the server cannot tell a device
holding the keyring from one holding nothing without reading a record, which
the Boundaries forbid. The intent therefore rides the route, the shape
`/sync/records:fetch` and `/sync/snapshots:purge` already use and the same
"never a flag a client could forget" `KeyMaterialController` already argues
for. Both routes insert-if-absent, so neither can overwrite material that
exists; only adoption carries the `lastSeq` guard, because only adoption is
the destructive act.

`AuthModule` owns the service and a `ValueNotifier<bool>` beside it — the
shape `SyncModule.updateRequired` already has, which is what
`UpdateRequiredBanner` listens to. It checks once when a session arrives and
clears the flag after a successful repair, so neither surface polls.

The repair is a **create, never a replace**. A device holding a keyring can
fill an empty slot; nothing anywhere lets it overwrite material that exists,
because that is the mistake B009 exists to prevent.

Rejected on the way:

- **Reading `enc` on the server** to refuse only accounts with sealed
  records. It means parsing `content_json`, which is the one thing ADR-0001
  forbids.
- **A named call into the `sync` slice** to count rows. Correct and
  affordable, but `accounts.last_seq` answers a stronger question from a
  column this slice already owns.
- **Carrying the passphrase across the repair.** The passphrase wrap cannot
  be rebuilt from the keyring; asking for it would make the repair conditional
  on the user remembering a secret they set months ago, for no gain.

# Files to Modify

## backend

| File | Why |
|---|---|
| `account/KeyMaterialService.kt` | `create` reads the account and refuses when `lastSeq > 0`; new `restore`, create-only and unguarded; new `AccountHasRecordsException` |
| `account/KeyMaterialController.kt` | the `:restore` route, and kdoc: what each refusal means |
| `config/ApiExceptionHandler.kt` | `AccountHasRecordsException` -> 409 `account_has_records` |
| `test/.../account/KeyMaterialApiTest.kt` | adoption after a push is refused; a fresh account still adopts; the refusal leaves the account keyless |
| `tool/smoke_test.py` | push first, then show the refusal, then the repair |

## frontend

| File | Why |
|---|---|
| `auth/domain/keyring_vault.dart` | `materialFor(Keyring)` — the recovery wrap of a keyring that already exists, extracted from `create()` |
| `auth/data/auth_api_client.dart` | `restoreKeyMaterial`, the `:restore` call |
| `auth/domain/account_keys_service.dart` | new: `keysMissing()`, `restoreFromThisDevice()` |
| `auth/auth_module.dart` | builds it with the session, exposes `keysMissing` as a `ValueListenable`, clears it after a repair |
| `auth/domain/auth_service.dart` | `_adopt` treats `account_has_records` as a stop, not a re-read |
| `auth/presentation/keys_missing_banner.dart` | new, modelled on `UpdateRequiredBanner`: no dismissal, one action |
| `notes/presentation/notes_list/notes_list_screen.dart` | mounts it after `UpdateRequiredBanner` and before `SystemicHoldBanner` |
| `auth/presentation/account_screen.dart` | the offer, and a confirm dialog saying the passphrase must be set again |
| `auth/presentation/passphrase_screen.dart` | `_messageFor`'s `no_key_material` stops advising a sign-in and points at the repair |
| `auth/presentation/login_screen.dart` | `account_has_records` reads as "this account's keys are missing; a device that has them must put them back" |
| tests | `account_keys_service_test.dart`, and the cases below in the existing auth tests |

## docs

| File | Why |
|---|---|
| `doc/encryption.md` | adoption is for an account that has never written; the pre-encryption adoption case goes, the `enc: "none"` reader stays |
| `doc/security.md` | the operator bullet gains the repair |
| `doc/recovery.md` | a section for "the server lost the account's keys" |
| `doc/adr/0020-key-management.md` | dated Revisions entry: adoption is refused once an account has written, and a device holding the keyring can re-seed |
| `backend/doc/architecture/api.md` | the second refusal, and the `:restore` route |
| `backend/doc/slices/account/account.md` | the rule, and that it reads `last_seq` rather than the log |
| `frontend/doc/architecture/keys.md` | the repair path and where it is offered |

# Task Checklist

1. `KeyMaterialService.create`: the `lastSeq` check and its exception, and
   `restore` beside it.
2. `KeyMaterialController`: the `:restore` route.
3. `ApiExceptionHandler`: the 409.
4. Backend tests: a pushed-to account cannot be adopted; a fresh one still
   can; after a refusal the account still has no material; the repair puts
   keys back on an account with records and still cannot overwrite.
5. `smoke_test.py`: the refusal and the repair, after section 3's push.
6. `KeyringVault.materialFor`.
7. `AccountKeysService` and its unit tests.
8. `AuthModule`: build it, expose `keysMissing`, clear it after a repair.
9. `AuthService._adopt`: `account_has_records` stops rather than re-reads.
10. `KeysMissingBanner`, mounted in the notes list.
11. `AccountScreen`: the offer and its confirm dialog.
12. `passphrase_screen` and `login_screen` messages.
13. Widget tests: the banner appears only when keys are missing; the account
    screen's repair uploads and the banner goes.
14. Docs, in the same pass.
15. The done gate.

# Boundaries

- **The server never reads a record to decide this.** `accounts.last_seq`
  only. No count over `sync_snapshots`, no look at `enc`, no new dependency
  from the `account` slice to `sync` (ADR-0001, ADR-0025).
- **The repair creates, it never replaces.** No path anywhere may overwrite
  key material that exists — that is the defect `B009` closes. A repair that
  finds material reports it and stops. That holds for `:restore` too: it is
  create-only, and drops the `lastSeq` guard alone.
- **No key material deletion endpoint**, for any purpose, including tests.
- **Sync is untouched.** No outbox hold, no new gate reason, no change to
  push, pull or the loop. The decision is that records ride.
- **The passphrase is not asked for and not carried.** A repaired account has
  the recovery wrap alone, and the UI says so.
- **The banner is not a gate and does not dismiss.** The device works; the
  fact stays true until the repair happens, so a "not now" would hide
  something that has an action. `UpdateRequiredBanner`'s reasoning, one
  action instead of none.
- **`B009`'s `key_material_exists` behaviour does not change** — the loser of
  the adoption race still re-reads and unlocks.
- **Sign-out, `_reconcileLocalData` and the keyring store are out of scope.**

# Definition of done

```sh
cd backend  && ./gradlew test            # green
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze       # no issues
cd frontend && fvm flutter test          # green
cairn arch check                         # no findings — the account slice
                                         # gained no dependency
cairn adr check                          # no findings

grep -rn "Sign in again with your recovery kit" frontend/lib   # nothing
grep -rn "sync_snapshots" backend/src/main/kotlin/com/keepclone/backend/account/
                                                               # nothing
```

By hand, against a stack from `backend/docker compose up --build -d`:

```sh
cd backend && python3 tool/smoke_test.py   # every check passes
```

# Risks

| Risk | What would show it |
|---|---|
| The `lastSeq` guard refuses a legitimate adoption nobody thought of | the backend test that a fresh account, and a retried enrolment, still adopt; if one is found, the rule is wrong rather than the test |
| The repair uploads a keyring that is not the one the account's records were sealed under — a device that enrolled into a *different* account | `AccountKeysService` reads the keyring behind the live session only, and the widget test drives it through the session; there is no path that passes a keyring in |
| The banner checks key material on every session start and adds a request to a cold start | one GET per session, behind the module rather than the screen; if it shows up, move it behind the first sync instead |
| Two devices repair at the same moment | the second gets `key_material_exists` from `B009`'s create and reports "already put back"; both uploaded the same keyring anyway |
| The passphrase silently disappears from an account after a repair | the confirm dialog says it, and `doc/recovery.md` says it |
