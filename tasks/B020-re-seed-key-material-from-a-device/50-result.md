# Result

## Commit

```
fix(auth): let a device put back keys the server lost

An account can end up with its records intact and its key material
gone -- an operator restores a backup that did not carry the row.
`doc/security.md` warned about it and stopped there: the app could
not repair the state even with the repair sitting on a phone in the
room, and the next device to join adopted the account with fresh
keys, making the split permanent.

The recovery code lives inside the keyring, so a device holding one
rebuilds the whole material document with no secret from the user.
It uploads it to a route of its own, and adoption is refused once an
account has written -- read off `accounts.last_seq`, never off the
log -- so a device holding nothing cannot take the account out from
under it. A repaired account carries the recovery wrap alone,
because a passphrase wrap cannot be rebuilt, and the app says so
before the repair runs.

The passphrase screen stops answering `no_key_material` with "sign
in again with your recovery kit", which in this state wiped the only
copy of the account's keys.

Closes B020
```

## Summary

Three things, and the middle one is where to look first.

**The server refuses adoption of an account that has written**, with `409
account_has_records`, decided from `accounts.last_seq` and never from a
record. Every legitimate adoption happens on an untouched log — an account
cannot push before it has keys — so the rule costs nothing a real client
does, and it closes the destructive path at its source instead of racing it.

**The repair has a route of its own**, `POST /account/key-material:restore`.
This is the plan's one correction and the thing worth reviewing: the plan put
the guard on `POST /account/key-material` and had the repair use that same
call, but a damaged account has records by definition, so the repair was
refused by its own guard. The two calls are indistinguishable on the wire —
both fill an empty slot on an account with records — and the server cannot
tell a device holding the keyring from one holding nothing without reading a
record, which the Boundaries forbid. Settled with the maintainer: the claim
rides the route, the shape `/sync/records:fetch` already uses and the same
"never a flag a client could forget" `KeyMaterialController` already argues
for. `:restore` is create-only, so it can no more overwrite existing material
than adoption can.

**The client notices and offers.** `AccountKeysService` asks once per session
whether the account still has keys; `AuthModule` publishes the answer as a
`ValueListenable<bool>` — the shape `SyncModule.updateRequired` has — so the
banner on the notes list and the offer on the account screen read one value
and neither polls.

## Changes

### backend

| File | What it now does |
|---|---|
| `account/KeyMaterialService.kt` | `create` refuses `lastSeq > 0` with a new `AccountHasRecordsException`, before the insert; `restore` beside it is the same create-only write without that guard; `hasWritten` reads the account row |
| `account/KeyMaterialController.kt` | class mapping moved to `/account` so `POST /key-material:restore` composes; kdoc says what each refusal means and why the repair is a route |
| `config/ApiExceptionHandler.kt` | `AccountHasRecordsException` → 409 `account_has_records` |
| `test/.../KeyMaterialApiTest.kt` | five cases: a pushed-to account is refused and stays keyless; enrolling devices and a retried adoption still adopt; the repair puts keys back on an account with records; a repair arriving second is refused and changes nothing; the route needs a token |
| `test/.../support/ApiTestClient.kt` | `restoreKeyMaterial` |
| `tool/smoke_test.py` | after section 3's push: adoption refused with `account_has_records`, the repair refused with `key_material_exists`, and the keyring untouched by both |

### frontend

| File | What it now does |
|---|---|
| `auth/domain/keyring_vault.dart` | `materialFor(Keyring)` — the recovery wrap of a keyring that exists, which `create()` now calls |
| `auth/data/auth_api_client.dart` | `restoreKeyMaterial`, and `createKeyMaterial` documents the second refusal |
| `auth/domain/account_keys_service.dart` | new: `keysMissing()` (false for a device holding no keyring, so the repair is never offered to one that cannot perform it) and `restoreFromThisDevice()` returning `KeyRestoration.restored` or `.alreadyRestored` |
| `auth/auth_module.dart` | builds the service, publishes `keysMissing`, checks once per session, clears the flag after a repair; every write to the flag is guarded against the module being disposed mid-flight |
| `auth/domain/auth_service.dart` | `_adopt` rethrows `account_has_records` instead of re-reading; `accountHasRecords` is a named constant two layers branch on |
| `auth/presentation/keys_missing_banner.dart` | new, on `UpdateRequiredBanner`'s model: no dismissal, one action, which opens the account screen |
| `notes/presentation/notes_list/notes_list_screen.dart` | mounts it after `UpdateRequiredBanner`, before `SystemicHoldBanner` |
| `auth/presentation/account_screen.dart` | the offer, shown only while the keys are gone, with a confirm dialog naming the lost passphrase before it runs |
| `auth/presentation/passphrase_screen.dart` | `no_key_material` points at the repair instead of advising a sign-in |
| `auth/presentation/login_screen.dart` | `account_has_records` reads as "this account's keys are missing; a device that has them must put them back" |
| `test/support/test_harness.dart` | provides a real `AuthModule`, and takes an optional `accountServer` for a test about what the shell says once a server has answered |
| `test/auth/auth_module_test.dart` | its fake answers the key-material call the module now makes itself |
| `test/auth/account_keys_service_test.dart` | new, 11 cases |
| `test/auth/keys_missing_banner_test.dart` | new, 5 cases |
| `test/auth/account_screen_test.dart` | three cases for the offer, the confirmation and the losing repair |
| `test/auth/auth_service_test.dart` | enrolment stops on `account_has_records`, and does not re-read |

### docs

| File | What changed |
|---|---|
| `doc/encryption.md` | the two meanings of a 404 and their opposite remedies; a "Putting back keys the server lost" section; the pre-encryption adoption case retired, the `enc: "none"` reader kept |
| `doc/security.md` | the operator bullet now says the app can repair it, that adoption is refused meanwhile, and that it is a repair rather than a backup |
| `doc/recovery.md` | a "My server has lost my account's keys" section, in the user's voice |
| `doc/adr/0020-key-management.md` | dated Revisions entry; `binds` gains the new service |
| `backend/doc/architecture/api.md` | the route, the second refusal, and why the repair is not the same call |
| `backend/doc/slices/account/account.md` | "Whether an account may be adopted is read off `last_seq`" |
| `frontend/doc/architecture/keys.md` | the repair path, where it is offered, and the one exception to settle-by-reading |

## Tests

| Check | Result |
|---|---|
| `cd backend && ./gradlew test` | green |
| `cd frontend && fvm flutter analyze` | no issues |
| `cd frontend && fvm flutter test` | green — 1283 tests |
| `cairn arch check` | no findings |
| `cairn adr check` | no findings |
| `grep "Sign in again with your recovery kit" frontend/lib` | nothing |
| `grep "sync_snapshots" backend/.../account/` | nothing |
| `cd backend && python3 tool/smoke_test.py` | 73/73, by hand against a rebuilt stack |

Two notes on the run:

- The 11 tests in `frontend/test/integration/` failed at first with a 401 on
  enrolment. They failed identically on `main`: the stack on `:8080` was 12
  hours old and predated `main`'s tip. They all pass against a stack rebuilt
  from this branch, which is also what the smoke test ran against.
- No successful repair is checked over HTTP. Reaching the damaged state means
  deleting an `account_key_material` row, which no endpoint may do and none
  was added — `KeyMaterialApiTest` deletes its own account's row through the
  repository to get there, and the smoke test checks the two refusals only.

Not run, and not in this task's gate: `frontend/tool/golden_path_check.py`,
which needs a device and covers nothing this change touches.

## Documentation

Every page the plan named, in the same pass — listed above. Two deliberate
omissions:

- **`doc/architecture.md` and its `doc/architecture/` pages are untouched.**
  The sync protocol and wire contract are unchanged; the new route is an
  account-scoped call, and `backend/doc/architecture/api.md` is where the
  endpoint table lives.
- **`enc: "none"` stays documented as readable.** Only *adopting* a
  pre-encryption account was retired, which is what the plan's "Decided in
  preparation" says: the reader ladder still opens those envelopes.

## Follow-up

- **The banner reaches the account screen rather than offering the repair
  itself.** One action, one place that runs it, and no duplicated confirm
  dialog — but it is two taps rather than one. If that reads as friction,
  a shared `showRestoreKeysDialog` in the shape of `recovery_kit_dialog.dart`
  would collapse it.
- **`AuthModule` now makes one `GET /account/key-material` per session
  start.** The plan's Risks anticipated this and named the fallback: if it
  shows up on a cold start, move the check behind the first sync. Nothing
  measured says it does.
- **A device that cannot reach the server is told nothing**, and the flag
  stays down until a session starts again. A user who opens the app offline
  after the loss sees no banner; the next launch with a server asks again.
  Re-asking on reconnect would need the module to watch sync's health, which
  is a wider edge than this task draws.
- **Nothing verifies the uploaded keyring is the one the records were sealed
  under.** It cannot be, without the server reading a record. What stands in
  its place is that `AccountKeysService` only ever reads the keyring behind
  the live session — there is no path that passes one in.
