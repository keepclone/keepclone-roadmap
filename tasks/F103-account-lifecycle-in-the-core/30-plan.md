# Plan

Four phases. Each is one executing agent's session; each ends by
appending a handoff entry to `40-log.md` naming what is built, what the
next phase inherits and anything it had to decide. A phase does not
start before the one above it is committed.

## Analysis

What the core has today:

```yaml
keepclone-crypto:
  vault.rs:         create, material_for, unlock, with_passphrase,
                    without_passphrase — every rule already here
  keyring.rs:       Keyring, KeyMaterial, KeyringWrap, their JSON
  recovery_code.rs: generate, normalize (Crockford base32, 24 chars)
  record_ids.rs:    settings_id(id_key) — the account's fingerprint
keepclone-document:
  account/settings.rs: recovery_kit_saved, mark_recovery_kit_saved,
                       adopt_*_record_id — the kit flag is already there
  account/devices.rs:  names, rename
keepclone-sync:
  ports.rs:   Http (impl Future), Clock, Request, Response, Unreachable
  wire.rs:    API_VERSION, API_VERSION_HEADER
  engine.rs:  SyncEngine over Storage + Keyring + SyncConfig; bootstrap;
              set_keyring; peer id per account
  store.rs:   cursor / save_cursor — the pull position, resettable
keepclone-storage:
  lib.rs:     open, migrate, meta get/set, transaction, close
keepclone-core:
  crypto.rs:  unlock(material_json, secret) -> keyring_json  (all there is)
  account.rs: Account::open(storage, keyring_json, ServerConfig) — the
              caller supplies keyring and token from nowhere
  account/labels.rs: device_names, rename_device
  tests/live_support/mod.rs: enrols by hand over NativeHttp; no key
              material ever reaches the server
```

What is missing is the whole path in front of that: no `SecureStore`,
no device id, no server call outside `/sync/*`, no command that creates
an account, unlocks one, changes a passphrase, lists a device or signs
out. `frontend/lib/auth/` is the reference for every one of them and is
read-only here.

The endpoints, from `backend/doc/architecture/api.md`:

```yaml
GET    /server/info                     anonymous, exempt from the header
POST   /accounts                        anonymous -> 201 {account_id, api_key}
POST   /auth/enrol                      anonymous {api_key, device_id}
                                        -> {token, account_id, device_id}
GET    /account/key-material            -> {material_json} | 404 no_key_material
POST   /account/key-material            adopt -> 204 | 409 key_material_exists
                                        | 409 account_has_records
POST   /account/key-material:restore    repair -> 204 | 409 key_material_exists
PUT    /account/key-material            rewrap -> 204 | 404 no_key_material
GET    /auth/devices                    -> [{id, device_id, created_at,
                                             last_seen_at, current}]
DELETE /auth/devices/{row id}           -> 204 | 404
GET    /auth/keys                       -> [{id, created_at, last_used_at}]
POST   /auth/keys                       -> 201 {id, api_key}
DELETE /auth/keys/{id}                  -> 204 | 404
POST   /sync/records:fetch              the bootstrap the engine already does
```

Every one but `/server/info` carries `Keepclone-Api-Version: 1`, and a
426 is a stop rather than a retry (ADR-0029). A device is renamed by
writing the account's `devices` record, never over HTTP.

## Implementation Strategy

**One new module in the facade, generic over the ports, with no default
type parameters.** `core/crates/keepclone-core/src/enrolment.rs` holds
`Enrolment<H: Http, S: SecureStore>` — with a `Clock` alongside them if
opening the account needs one — and calls through `Http` alone. It
carries no `NativeHttp` default, so it compiles for
`wasm32-unknown-unknown` today and `cargo clippy --target
wasm32-unknown-unknown -p keepclone-wasm` is the mechanical proof that
nothing here assumes `reqwest`. Only the one method that hands back an
`Account` sits under the `cfg` `Account` already has; F099 lifts that
one `cfg` when it brings a `fetch` adapter.

**Message-shaped throughout.** Plain owned data in and out — `String`,
`bool`, `i64`, small structs of those. A device is named by its id, an
API key by its id; no handle is ever handed out. The one object a shell
holds is the `Account` it already holds. Errors are one `thiserror`
enum per surface whose variants *are* the kinds a caller matches on,
each with a message for the person behind the shell; nothing crosses as
a status code.

**`SecureStore` is two named entries and no more.** `device_token` and
`keyring`, written and cleared independently, which is the whole of
ADR-0008 r2 and ADR-0020's independent locking. The trait returns `impl
Future` in the style `keepclone-sync/src/ports.rs` already sets (and
its trap heading on `sync.md` explains), because a Flutter keychain read
and a WebCrypto unwrap are both asynchronous.

**What identifies but does not authorize stays in `meta`.** `device_id`
(a v4 UUID minted once and kept across a sign-out), `account_settings_id`
(the derived settings id, which is what tells a rejoin from a different
account and reveals nothing), `server_base_url`.

**Sign-out empties the database by reading `sqlite_master`**, not by a
list of tables, so F104's blob tables are covered without editing this
code. It keeps the device-scoped `meta` rows and clears both
`SecureStore` entries.

**The enrolment ladder is `doc/encryption.md`'s, not a new one.** Server
info, enrol, read the material; on 404 adopt; on `key_material_exists`
re-read and open — first with the recovery code of the keyring just
generated, then with the secret the user typed; on `account_has_records`
stop and leave no session. The repair is its own command and its own
route.

Shapes rejected on the way:

- **A crate of its own for the lifecycle.** The facade already reaches
  crypto, storage, document and sync, and a binding sees the facade
  alone; a sixth crate would add an edge and a registry entry for code
  with one caller.
- **A `SecureStore` that stores bytes, or one entry holding both
  secrets.** Bytes buy nothing over a string the keychain already
  takes, and one entry would make a revocation drop the keyring, which
  is exactly what ADR-0008 forbids.
- **Changing `Account::open`'s signature to take the ports.** Every
  existing test and both live files open that way, and F104 edits the
  same file; the lifecycle produces the three arguments instead.
- **A rejoin reconciler.** The Dart client compares record heads after
  a re-read because its server dropped the cursor. Here the engine's
  horizon, fork and tombstone machinery already answers a device coming
  back; resetting the pull position to zero is all this task does, and
  anything the engine then gets wrong is a finding for a task of its
  own, not a second mechanism built blind.

## Files to Modify

```yaml
core/crates/keepclone-core/src/ports.rs:      new — SecureStore, its error
core/crates/keepclone-core/src/enrolment.rs:  new — the server calls and
                                              the pre-account commands
core/crates/keepclone-core/src/account/keys.rs: new — passphrase, the
                                              recovery kit, the kit flag
core/crates/keepclone-core/src/account/devices.rs: new — devices and API
                                              keys over the wire, joined
                                              with the names record
core/crates/keepclone-core/src/account.rs:    ServerConfig kept on the
                                              Account so its own calls
                                              have a base URL and a token
core/crates/keepclone-core/src/lib.rs:        the new re-exports
core/crates/keepclone-storage/src/lib.rs:     clear_account_data
core/crates/keepclone-sync/src/engine.rs:     http() accessor, so the
                                              facade sends through the
                                              port the engine holds
core/crates/keepclone-sync/tests/support/fake_server.rs:
                                              the account and auth routes
core/crates/keepclone-core/tests/:            the fake SecureStore and
                                              the new test files
core/crates/keepclone-core/tests/live_support/mod.rs:
                                              enrol through the facade
core/crates/keepclone-core/tests/live_account.rs: new — the live run
core/doc/architecture/account.md:             new page
core/doc/architecture.md:                     its row in the table
core/doc/slices/application/application.md:   the new files
doc/toolbox.md:                               the live row names the
                                              third --test
doc/encryption.md:                            adoption is POST, not PUT
doc/adr/0038-…​.md:                            built_note: SecureStore and
                                              the lifecycle are built
```

## Task Checklist

### Phase 1 — the ports and the local facts

1. `SecureStore` in `core/crates/keepclone-core/src/ports.rs`: read,
   write and remove a named string entry, each returning `impl Future`;
   one error enum. The entry names `device_token` and `keyring` are
   constants beside it.
2. A hand-written in-memory fake for it in the facade's tests, shared by
   every test file that needs one. No mocking crate, and no test reaches
   a keychain.
3. `Storage::clear_account_data(keep_meta_keys)` in
   `keepclone-storage`: in one transaction, empty every table the
   database has and put the kept `meta` rows back. Claim to prove: a
   table added after this code is written is emptied without editing it.
4. The `meta` keys and their accessors: `device_id` minted once as a v4
   UUID, `account_settings_id`, `server_base_url`. Claim: the device id
   a sign-out leaves behind is the one the next enrolment sends.
5. Handoff entry in `40-log.md`.

### Phase 2 — the server calls, enrolment and sign-out

6. The request builder for the account and auth endpoints over `Http`:
   the version header on everything but `/server/info`, the bearer token
   where one is required, and one place that turns a status into a kind.
7. `Enrolment<H, S>` and its commands: `server_info`, `create_account`,
   `enrol`, `restore_keys`, `sign_out`, and — under `Account`'s own
   `cfg` — `open_account`, which hands back the opened `Account` and
   bootstraps it.
8. The ladder inside `enrol`, each branch a claim to prove against the
   fake server: material present and the secret opens it; material
   present and it does not (`WrongSecret`, and nothing more); no
   material, adoption succeeds; adoption refused
   `key_material_exists`, the re-read opens with the generated
   keyring's own recovery code; the same with only the user's secret;
   adoption refused `account_has_records`, no session and no stored
   keyring left behind.
9. The local reconcile, in `enrol`: the same `account_settings_id`
   keeps the database and resets the pull position to zero; a different
   one, or none, clears it first; the fingerprint is written after.
10. Sign-out: both `SecureStore` entries gone, the database emptied but
    for the device-scoped `meta` rows. Claim: nothing a later launch
    reads can open the account.
11. The fake server grows the routes phases 2 and 3 drive, including the
    refusals above.
12. Handoff entry in `40-log.md`.

### Phase 3 — the account's own commands

13. `Account` keeps the `ServerConfig` it is opened with, and
    `SyncEngine` gains a read accessor for its `Http`, so the account's
    own calls go through the same port the engine sends on.
14. Passphrase, in `account/keys.rs`: `has_passphrase`, `set_passphrase`
    and `remove_passphrase`, each reading the stored material, opening
    it with the secret given or with this device's own recovery code,
    rewrapping and replacing it. Claims: a passphrase set on one device
    opens the account on another; the recovery code is accepted in the
    current-secret field; removing it leaves the recovery wrap alone;
    nothing local changes and no record is written.
15. The recovery kit: the code out of the keyring, a freshly minted API
    key, and the server address as one answer; the kit flag read and
    marked over the settings view, which never goes back to false.
16. Devices and API keys, in `account/devices.rs`: the server's list
    joined with the names record on the device id, revoke, and the three
    key commands. Claim: revoking is by the row id the list carries, not
    by the device id.
17. Handoff entry in `40-log.md`.

### Phase 4 — the live run and the pages

18. `tests/live_account.rs`, every test `#[ignore]`d and failing rather
    than passing vacuously without `KEEPCLONE_SERVER_URL`: an account
    created and bootstrapped through the facade alone; a second device
    enrolled with the recovery code; a passphrase set and a third device
    enrolled with it; a device revoked; a sign-out after which the same
    location cannot be unlocked.
19. `live_support/mod.rs` enrols through the facade and keeps its raw
    HTTP only for reading the server's log back. Claim: no
    `/auth/enrol` string is left in it.
20. `doc/toolbox.md`'s live row names the third `--test`.
21. `core/doc/architecture/account.md`: the ladder, what each port
    holds, what a sign-out takes and what a revocation leaves, the
    rejoin rule, and any trap the work turned up, written as
    `doc/architecture/traps/schema.yml` has it.
22. Its row in `core/doc/architecture.md`; the files listed in
    `core/doc/slices/application/application.md`; `cairn arch check`
    clean.
23. `doc/encryption.md`: account creation adopts with `POST`, and the
    row is reached through four calls, not two. ADR-0038's `built_note`
    names the account lifecycle and `SecureStore` as built.
24. The done gate, and `50-result.md`.

## Boundaries

- **Do not change `Account::open` or `Account::open_with`'s
  parameters.** Both live test files, `account_sync.rs` and
  `facade.rs` open that way, and F104 edits `account.rs` next; adding
  the `ServerConfig` field is the only change that file takes here.
- **Do not touch `frontend/`.** It is the read-only reference. Nothing
  in `frontend/lib/auth/` is edited, moved or deleted by this task.
- **Do not touch the bindings.** `bindings/flutter/src/api.rs`,
  `bindings/wasm/src/lib.rs` and the committed generated files stay as
  they are; unit 4 bridges this surface, and a change here makes that
  merge worse. They only have to go on compiling.
- **Do not change the wire, the envelope, the padding or the sealed
  header.** Nothing in `keepclone-crypto/src/record_envelope.rs`,
  `keepclone-sync/src/wire.rs` or `header.rs` moves; no `V1__init.sql`
  edit, and no backend change of any kind.
- **Do not change `vault.rs`.** `create`, `unlock`, `with_passphrase`
  and `without_passphrase` are the rules already; this task calls them.
  If one needs a new argument, say so in the log rather than widening
  the crate quietly.
- **No rotation, no epoch change, no re-encryption.** Setting a
  passphrase rewraps the keyring and changes no key (ADR-0020).
- **Do not add a migration that a later task has to reorder.** If a
  table is needed, it is one step appended to `MIGRATIONS`; F104
  appends its own after it, and neither edits a committed step.
- **Do not build a rejoin reconciler, a biometric gate, a locked-but-
  syncing mode, or encryption at rest.** Each is named elsewhere and
  none is this task's.
- **Do not narrate history.** Nothing has shipped: no migration path,
  no back-compat branch, no comment or doc line saying what something
  used to be.

## Definition of done

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm \
    -- -D warnings
cd core && cargo test

# the live run, against a stack of your own from this branch
cd core && KEEPCLONE_SERVER_URL=http://localhost:<your port> \
    cargo test -p keepclone-core --test live_account -- --ignored

cairn arch check

# the calls go through the port, not through reqwest
grep -rn "reqwest\|NativeHttp" core/crates/keepclone-core/src/enrolment.rs \
    core/crates/keepclone-core/src/ports.rs            # nothing

# the live support enrols through the facade
grep -rn "auth/enrol" core/crates/keepclone-core/tests/live_support/mod.rs
                                                        # nothing

# the new live target is a shipped command
grep -n "live_account" doc/toolbox.md                   # at least one row

# the fake is hand-written, and no test reaches a keychain
grep -rn "mockall\|mockito" core/                       # nothing
```

The wasm clippy line needs a system `clang` 14 or newer able to target
`wasm32` (`core/doc/architecture/storage.md`). That is a machine
prerequisite, not a failing gate: if it is missing, say so in
`50-result.md` rather than reporting the line as passed.

## Risks

- **`Account` sends through the engine's `Http`.** If `SyncEngine`
  cannot hand out a reference to it, the fallback is an `H: Clone`
  bound on `Account`, which widens a signature the boundaries above
  protect. Decide it in phase 3 and record it; do not carry both.
- **Re-enrolling into the same account after a revocation.** The claim
  is that unsynced edits survive and the log is re-read from zero. If
  the engine drops or duplicates work when its cursor goes back to
  zero, that is a finding, not something to paper over: log it, prove
  it with a test, and stop rather than inventing a reconciler.
- **The adoption race is timing-shaped.** Both losing branches — the
  refusal, and an upload whose answer never came back — have to be
  provable against the fake server without a real race; if a branch
  cannot be isolated there, the live run is where it is shown.
- **Scope pressure from the 404 branch.** Adoption, the lost race and
  the repair are three paths for what looks like one call. They are in
  scope on purpose; if phase 2 runs long, the repair (`:restore`) is
  the one piece that can move to its own task without leaving a hole a
  user can walk into — say so in the log rather than dropping it
  silently.
- **`doc/encryption.md` currently says adoption is a `PUT`.** The code
  and `backend/doc/architecture/api.md` say `POST`, and `PUT` answers
  404 on an account with none. Follow the code, and fix the page in
  phase 4.

## Open to veto

Settled without the maintainer; each is a default, and reversing one
costs a phase at most. They are the reason `ai_confidence` is capped.

1. `SecureStore` holds exactly `device_token` and `keyring`; everything
   else is a `meta` row.
2. The port is asynchronous and string-valued.
3. The lifecycle is a module in the facade, not a crate.
4. The module compiles for `wasm32` today; only `open_account` is
   native.
5. Devices, API keys and the recovery kit are in scope; their screens
   are not.
6. The 404 branch — adopt, lose the race, repair — is in scope.
7. Sign-out empties every table by reading `sqlite_master` and keeps
   only `device_id`.
8. Re-enrolling into the same account resets the pull position and
   builds no reconciler.
9. The live run is a third test file, `live_account.rs`, with its own
   `--test` in the toolbox row.
10. ADR-0038's `built_note` is updated; no rationale and no revision
    line is touched.
