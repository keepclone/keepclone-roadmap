# Log

## Baseline, before the first edit

Run from the checkout on branch `agent1`, tree clean at `a2fbb59`:

```text
cd core && cargo fmt --check                     clean
cd core && cargo clippy --all-targets -- -D warnings    clean
cd core && cargo test                            all green, 15 + 5 ignored
                                                 (the two live files)
cd core && cargo clippy --target wasm32-unknown-unknown \
    -p keepclone-wasm -- -D warnings             clean
cairn arch check                                 10 findings, all the
                                                 pre-existing "unused
                                                 may_depend_on" notices
grep -rn "mockall\|mockito" core/                nothing
```

`clang 14` and the `wasm32-unknown-unknown` target are both on this
machine, so the wasm line is a real gate here rather than a skipped one.

`cairn arch check`'s ten findings are notices, not failures, and predate
the branch: every `may_depend_on` edge in the core's registry is declared
with a `via` no import matches. Nothing this task adds is expected to
change the count; a change in it is mine to explain.

## Phase 1 — the ports and the local facts

Built: `SecureStore` and its two entry names in
`keepclone-core/src/ports.rs`; the device's own facts in
`keepclone-core/src/device.rs`; `Storage::clear_account_data` in
`keepclone-storage` and on the facade's `Storage`; a hand-written
`FakeSecureStore` in the facade's `tests/support/`, with `block_on` and
a temporary database location beside it; `tests/device.rs`.

Phase 2 inherits: `device_id`, `account_settings_id` and
`server_base_url` as free functions over the facade's `Storage`;
`KEPT_ON_SIGN_OUT` as the list a sign-out passes to
`clear_account_data`; `FakeSecureStore`, which can be made to refuse
with `refuse_with` when the error path needs driving.

Decided, and open to veto:

- **The accessors got a module of their own, `src/device.rs`.** The
  plan named the three `meta` keys but no home for them, and the module
  that uses them is phase 2's. Keeping them out of `storage.rs` leaves
  that file a database handle with no idea what an account is.
- **`clear_account_data` drops every table and builds the schema
  again**, rather than emptying the tables it finds. Migration 0002
  seeds `sync_cursor`'s single row and `keepclone-sync/src/store.rs`
  reads it with `query_row`, not `optional()`: a wipe that only deleted
  rows would leave the engine unable to read its own cursor. Dropping
  and rebuilding also keeps the plan's claim — a table a later step
  adds is cleared without editing this code — and F104's blob tables
  are covered by it.
- **A sign-out keeps `device_id` and nothing else**, which is veto item
  7 read literally. The plan's checklist says "the device-scoped `meta`
  rows" in the plural, and two of the three rows cannot survive: the
  account fingerprint describes tables that are gone, and `peer_id`
  surviving is the cross-account correlation `peer.rs` exists to
  prevent. The server address is something a person supplies again with
  the rest of a sign-in.
- **`random_uuid_v4` moved into `keepclone-crypto::record_ids`, and
  `keepclone-sync::change_id::new_random_id` calls it.** The facade has
  to mint a device id on `wasm32`, where `keepclone-sync` is not one of
  its dependencies, and a third copy of the v4 bit-pinning would be a
  third place for the shape to drift. No caller of `new_random_id`
  changed.
- **`SecureStoreError` has two variants**: a store that cannot be
  reached at all, and one that answered and refused. A shell tells a
  person those apart — "unlock your device" against "the keychain said
  no" — which is what earns a second variant.

Checks after the phase, from `core/`: `cargo fmt --check` clean,
`cargo clippy --all-targets -- -D warnings` clean, the same for
`--target wasm32-unknown-unknown -p keepclone-wasm`, `cargo test` all
52 binaries ok with the 20 live tests ignored, `cairn arch check` still
the same 10 notices.

## Phase 2 — the server calls, enrolment and sign-out

Built: `enrolment.rs` and `enrolment/api.rs` in the facade —
`Enrolment<H, S>` with `server_info`, `create_account`, `enrol`,
`restore_keys`, `sign_out`, `into_storage`, and `open_account` under the
`Account`'s own `cfg`; `keepclone_sync::rejoin`; the account and auth
routes on the engine's fake server; `tests/enrolment.rs`, 22 tests over
the whole ladder.

Phase 3 inherits: `api::call`, which is the one place a status becomes a
kind and the only place a request is built — a new endpoint is a path
constant and a match arm, not a second request builder;
`EnrolmentError`, which the account's own commands can reuse or mirror;
and a fake server that already authenticates a bearer token and can
revoke one (`revoke_token`).

`Method` has no `Put`. The rewrap (`PUT /account/key-material`) needs
one added to `keepclone-sync/src/ports.rs` and to the native adapter —
phase 3's first step, and not a wire change.

Decided, and open to veto:

- **`keepclone-sync` is now an unconditional dependency of the facade.**
  `Enrolment` is generic over the `Http` port, which is that crate's, so
  the lifecycle cannot compile for `wasm32` while the crate is behind a
  `cfg`. The crate itself already built for `wasm32`; only its native
  adapter is native. The facade also gained `serde`, `serde_json` and
  `zeroize` as dependencies rather than dev-dependencies: the endpoints
  are JSON, and the keyring document is key material that has to be
  wiped when it is dropped.
- **`rejoin` is a public function of `keepclone-sync`, taking the
  database rather than an engine.** The reconcile happens before the
  account is opened, and the facade must not write the sync crate's
  tables itself. It puts the pull position back to zero, forgets
  `last_pull_at`, and clears a `signed_out` state — that last one is not
  cosmetic: `pass.rs` ends every pass immediately while the stored state
  says `signed_out`, so a device re-enrolled after a revocation would
  never sync again without it.
- **`open_account` returns `OpenedAccount { account, bootstrap }`.** The
  plan says the command bootstraps; an outcome of `Unreachable` or
  `SignedOut` is a state a shell shows rather than a failure, so it
  travels beside the account instead of being swallowed.
- **A repair refused `key_material_exists` is a success.** Another
  device put the same keyring back first; the account holds its keys
  either way, and failing here would leave the second device off an
  account that is now fine. `doc/encryption.md` already says the state
  is the same either way.
- **The `Enrolment` owns the database.** It has to read `meta`, empty
  the tables and hand the storage to the `Account`, and a shell that
  changes its mind gets it back with `into_storage`.

The risk the plan named — the engine dropping or duplicating work when
its cursor goes back to zero — did not appear. Two tests drive it: a
note edited and never sent survives the second enrolment and reads back,
and what the device owed reaches the server on the pass after it. No
reconciler was written, as the plan says.

Checks: `cargo fmt --check` clean, `cargo clippy --all-targets -- -D
warnings` clean, `cargo clippy --target wasm32-unknown-unknown -p
keepclone-wasm` clean — which is the proof that the ladder goes through
the port, since that build has no `reqwest` in it — `cargo test` 53
binaries ok, `cairn arch check` the same 10 notices. The two greps the
gate names over `enrolment.rs` and `ports.rs` find nothing.

## Phase 3 — the account's own commands

Built: `Method::Put` on the sync crate's port and its native adapter;
`SyncEngine::http()` and `SyncEngine::keyring()`; the `ServerConfig` kept
on the `Account`; `account/keys.rs` — `has_passphrase`, `set_passphrase`,
`remove_passphrase`, `recovery_kit`, `recovery_kit_saved`,
`mark_recovery_kit_saved` — and `account/devices.rs` — `devices`,
`revoke_device`, `api_keys`, `mint_api_key`, `revoke_api_key`; the
fake server's device, key and rewrap routes; `tests/account_keys.rs`,
14 tests.

Phase 4 inherits everything the live run needs: an account is created,
enrolled on, opened and bootstrapped through the facade alone, a second
device joins with the recovery code or the passphrase, a device is
revoked by its row id, and a sign-out empties the database. The live
file can be written against the same commands `tests/enrolment.rs` and
`tests/account_keys.rs` drive.

Decided, and open to veto:

- **`enrolment/api.rs` became `src/api.rs`.** The account's own
  commands call the same server, and the plan's one place that turns a
  status into a kind cannot sit inside the enrolment if two surfaces
  use it. What it hands back is now a neutral `Wire` — unreachable,
  not-serving, below the floor — which each surface converts into its
  own error, so `EnrolmentError` and `AccountError` each stay the
  vocabulary of one surface.
- **`AccountError` grew the kinds those commands need**:
  `Unreachable`, `ServerUnavailable`, `UpgradeRequired`, `SignedOut`,
  `SecretRequired`, `WrongSecret`, `NoKeyMaterial`, `KeysUnusable`. The
  passes still report offline and signed-out as a `PassOutcome`; a
  command a person pressed has to fail rather than report.
- **The account sends through `SyncEngine::http()`**, which the plan's
  first risk asked to be decided and recorded: the engine hands out a
  reference, so no `H: Clone` bound was needed and no signature the
  boundaries protect moved.
- **`set_passphrase` opens the document the server holds, not this
  device's copy of the keyring.** A rewrap replaces the whole document,
  so it has to be built on what is there; opening it is also what
  proves the secret the caller typed. `current` may be `None` only
  while the account has no passphrase.
- **The Argon2id cost is named in `account/keys.rs`**, not in the
  crypto crate, which compiles no parameter in: `m = 65536, t = 2,
  p = 1`, with `doc/encryption.md`'s reason for `p` beside it.
- **Showing the recovery kit mints an API key**, as `doc/recovery.md`
  describes, and the old keys stay until they are revoked.
- **The device list joins the names record here; renaming stays in
  `account/labels.rs`.** A rename is a record edit and not a call, and
  moving it would have churned a file F104 is about to touch.

Checks: `cargo fmt --check`, `cargo clippy --all-targets -- -D
warnings` and the wasm clippy line all clean — the device and key rows
in `api.rs` carry the `Account`'s own `cfg`, since nothing on `wasm32`
calls them yet — `cargo test` 54 binaries ok, `cairn arch check` the
same 10 notices.

## Phase 4 — the live run and the pages

Built: `tests/live_account.rs`, six ignored tests; `live_support/`
rewritten to enrol through the facade; `core/doc/architecture/account.md`
and its row in the index; the slice registry and its page; the toolbox
row; `doc/encryption.md` and ADR-0038's `built_note`.

Decided, and open to veto:

- **`live_support::LiveAccount::create` adopts through the facade**, so
  the engine's own live tests now run on the path a shell takes; the
  account's keyring is the one its first device generated rather than
  one the support made. `LiveDevice::open` stays synchronous and keeps
  building an `Account` from the token and keyring the enrolment
  stored, so no call site in `live_sync.rs` or `live_convergence.rs`
  changed. `enrol(name)` keeps its parameter as what the test calls the
  device and what names its database file; the device id is the core's
  to mint.
- **ADR-0038's `built_note` lost "the document, sync" from its not-built
  list.** The line dated from F096 and the core's own architecture index
  says both are built and proven live; leaving them there beside a
  sentence saying the lifecycle over them is built would have been a
  record contradicting itself. The five ports are now named: `Http` and
  `Clock` were the engine's already, `SecureStore` is this task's, and
  `Lifecycle` and `Image` are not built. No rationale and no revision
  line was touched.
- **`doc/encryption.md` now says the row is reached through four calls
  and that account creation adopts with `POST`.** The page said `GET`
  and `PUT`, which is what the plan's last risk predicted; the code and
  the backend's own page say `POST`, and a `PUT` answers 404 on an
  account with no keys.

The live run was made against a stack of this branch under its own
project name on port 8093 (`backend/README.md`), never the shared one,
and taken down afterwards. All three live files were run: 6 + 5 + 15
tests, all passing — the 20 that existed before go through the rewritten
support, which is what proves the facade's enrolment against a real
server for them too.

## Review found five things, and this pass fixed them

The task came back from review with three blockers and four cheap
fixes. What is worth keeping from the repair:

**The enrolment ordering was the whole finding.** The ladder uploaded
key material built from a keyring the secret store had not taken yet,
and wrote the token before the keyring. Both orders are now the other
way round, and the invariants they buy are written on
`core/doc/architecture/account.md` as a trap — with what each failure
point leaves and what a retry does with it. Three decisions inside it
that the page states but does not argue:

- **A retry converges because the ladder tries the keyring this device
  already holds before it asks for a secret.** Without that, a device
  whose adoption landed has nothing to type: the recovery code is
  inside the keyring it is holding. It also means a second enrolment on
  the same account needs no secret, which the live run exercises.
- **A refusal puts the store back.** The 409s and every other refusal
  prove the server took nothing this device generated, so the keyring
  and the token the store held before the attempt are written back. A
  wire error is not a refusal and does not: whether the material landed
  is unknown, and the generated keyring is the only thing that could
  open it.
- **A keyring being replaced is not irreplaceable** — its own server
  holds material the user's recovery code opens — which is why
  overwriting it for a pending adoption is a cost worth paying and
  losing a freshly generated one is not.

**`SecretString` rather than five hand-written `Debug` impls.** The
recovery code, the device token and the API keys are one kind of thing;
one newtype that redacts, zeroizes and hands the string back through
`reveal()` covers `RecoveryKit`, `CreatedAccount`, `MintedApiKey`,
`Session` and `MintedKey`, and makes every place that needs the secret
itself greppable. `ServerConfig.token` stayed a `String` with a
hand-written `Debug`: the plan's boundary protects that struct's shape
because both live files and `account_sync.rs` build one, and changing
the field type is churn a binding task would have to redo. It is the
one mixed case and it is deliberate.

**`Session` has no `{:?}` test.** It is `pub(crate)`, the crate has no
`#[cfg(test)]` module anywhere in `src/`, and adding the first one to
prove a field's type would be a convention change for no new fact: the
field is a `SecretString` and the newtype's own redaction test covers
what it prints.

**Narrowed, and what it cost.** `set_account_settings_id`,
`set_server_base_url`, `KEPT_ON_SIGN_OUT` and the facade's
`Storage::clear_account_data` are `pub(crate)`; the readers stay public
because a shell shows the server address and `tests/enrolment.rs` and
`tests/live_account.rs` assert on them. No test outside the crate needs
the setters: the two in `tests/device.rs` that used them drove the
storage layer through the facade rather than the lifecycle, and what
they claimed — the bound facts read back, a clear that keeps the device
id — is what `a_sign_out_leaves_nothing_a_later_launch_could_unlock`
and `signing_in_again_on_the_same_account_keeps_what_this_device_holds`
already prove through `Enrolment`. Deleted with the three that
exercised only the fake; `tests/device.rs` is now the device id and one
reader test.

**The tests were checked against the old code.** The three ordering
tests were run with `adopt` uploading before it holds, `bind` writing
the token first, and the ladder not trying what is held: all three
fail, two on the assertion they name and the retry one on the
`SecretRequired` its `unwrap` gets. The rewritten
`signing_in_on_another_account_clears_the_records_of_the_first` was run
with `bind` treating every account as the same one: it fails on the
note the second account's database must not hold.

The fake secure store grew `refuse_writing(name, error)` and
`stop_refusing()` beside `refuse_with`, because a test that stops one
write in a sequence has to let the rest of it run. A removal is not
refused by the targeted form, on purpose: it is the writes that put
something where it does not belong.

Gate, all of it re-run after the fixes: `cargo fmt --check`,
`cargo clippy --all-targets -- -D warnings`, the wasm clippy line and
`cairn arch check` (the same 10 notices) clean; `cargo test` 55 binaries
ok; `live_account` 6 passed, and `live_sync` + `live_convergence` 5 + 15
passed, against a stack of this branch under `keepclone-f103` on
8094/9094, taken down with `-v`.
