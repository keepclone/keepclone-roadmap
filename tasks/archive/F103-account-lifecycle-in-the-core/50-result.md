# Result

## Commit

Five commits on `agent1`: one per phase, the fourth carrying the footer,
and one more for what review sent back.

```text
feat(auth): let a device know itself before any account is open
feat(auth): take a device from a server address to an open account
feat(auth): let an open account change its passphrase and its devices
doc(auth): write down the lifecycle, and prove it against a server

Closes F103

fix(auth): make an enrolment survive a keychain that says no
```

## Summary

The core now owns everything between a server address and an open
account. A shell hands in a database, an `Http` port and a
`SecureStore`, and gets back an account id, a device id and an opened
`Account`; it speaks no HTTP and holds no key. The whole path is
generic over the ports and compiles for `wasm32-unknown-unknown`, which
is the mechanical proof that nothing on it reaches for `reqwest`.

A reviewer should look at four things: the order the ladder in
`src/enrolment.rs` writes in — the keyring is in the secret store
before the server is told about it, and the token is written last, so
no single failure strands an account or pairs a token with another
account's keys; the ladder itself against `doc/encryption.md`'s
(adoption, the lost race, the repair, and what each refusal leaves
behind); what `bind` does to the database when a device comes back to
the same account against when it moves to another; and
`Storage::clear_account_data`, which drops every table and rebuilds the
schema rather than emptying a list of tables.

## Changes

```yaml
core/crates/keepclone-core/src/ports.rs:      new — SecureStore, its two
    entry names and its error; asynchronous, string-valued, and the port
    a shell fills with the platform's secret store
core/crates/keepclone-core/src/device.rs:     new — the device id minted
    once, the account fingerprint, the server address, and the one row a
    sign-out keeps
core/crates/keepclone-core/src/api.rs:        new — the account and auth
    endpoints over the Http port: one request builder, one place a status
    becomes a kind, and a neutral `Wire` both surfaces convert
core/crates/keepclone-core/src/secret.rs:     new — SecretString: a
    credential or key material as a string whose Debug is a placeholder
    and whose bytes are wiped on drop; reveal() is the one way back
core/crates/keepclone-core/src/enrolment.rs:  new — Enrolment<H, S>:
    server_info, create_account, enrol and its ladder, restore_keys,
    sign_out, into_storage, and open_account under the Account's cfg.
    The write order: the keyring is held before the material built from
    it is uploaded, the token is taken away before the keyring beside it
    is replaced and written back last, a refusal puts the store back,
    and the ladder tries the keyring this device holds before it asks
    for a secret
core/crates/keepclone-core/src/account/keys.rs: new — has_passphrase,
    set_passphrase, remove_passphrase, the recovery kit and its flag
core/crates/keepclone-core/src/account/devices.rs: new — the devices and
    API keys over the wire, joined with the names record
core/crates/keepclone-core/src/account.rs:    keeps its ServerConfig,
    whose Debug is hand-written so the token is not in it; AccountError
    gained the kinds a command a person pressed can fail with
core/crates/keepclone-core/src/storage.rs:    clear_account_data, and the
    inner handle the one sync call without an engine needs
core/crates/keepclone-core/src/lib.rs:        the new re-exports —
    SecretString among them, and only the readers of this device's own
    facts: binding the database to an account and emptying it are the
    lifecycle's, not a shell's
core/crates/keepclone-core/Cargo.toml:        keepclone-sync on both
    targets; serde, serde_json and zeroize as dependencies
core/crates/keepclone-storage/src/lib.rs:     clear_account_data: drops
    every table, builds the schema again, puts the kept meta rows back
core/crates/keepclone-storage/src/migrations.rs: rebuild, inside a
    caller's transaction
core/crates/keepclone-crypto/src/record_ids.rs: random_uuid_v4, the drawn
    id beside the derived one
core/crates/keepclone-sync/src/rejoin.rs:     new — the pull position back
    to zero and a signed-out state forgotten, without an engine
core/crates/keepclone-sync/src/engine.rs:     http() and keyring()
core/crates/keepclone-sync/src/ports.rs:      Method::Put, and the native
    adapter with it
core/crates/keepclone-sync/src/change_id.rs:  calls the crypto crate's
    v4 rather than holding a second copy of the bit-pinning
core/crates/keepclone-sync/tests/support/fake_server.rs: the account and
    auth routes, a bearer token it checks, and the switches that stage a
    lost race, a lost answer and a server that lost its key material
core/crates/keepclone-core/tests/support/mod.rs: new — the hand-written
    SecureStore fake, which refuses everything or one named entry's
    writes; a manual clock, block_on, a temporary location
core/crates/keepclone-core/tests/device.rs:     new — 4 tests
core/crates/keepclone-core/tests/enrolment.rs:  new — 28 tests
core/crates/keepclone-core/tests/account_keys.rs: new — 17 tests
core/crates/keepclone-core/tests/live_account.rs: new — 6 ignored tests
core/crates/keepclone-core/tests/live_support/mod.rs: enrols through the
    facade; its raw HTTP reads the server's log back and nothing else
core/doc/architecture/account.md:             new page, with the write
    order and what each failure point leaves, and what a binding owes
    the secrets that cross it
core/doc/architecture.md:                     its row, and the traps
core/doc/slices/application/application.md:   the new files
core/doc/slices/application/meta.yml:         why the sync edge is not
    native-only any more
doc/toolbox.md:                               the live row names the third
    --test and what it drives
doc/encryption.md:                            four calls, and adoption is
    a POST
doc/adr/0038-…:                               built_note
```

## Tests

```text
cd core && cargo fmt --check                             clean
cd core && cargo clippy --all-targets -- -D warnings     clean
cd core && cargo clippy --target wasm32-unknown-unknown \
    -p keepclone-wasm -- -D warnings                     clean
cd core && cargo test                                    55 binaries ok,
                                                         no failures
cd core && KEEPCLONE_SERVER_URL=http://localhost:8094 \
    cargo test -p keepclone-core --test live_account \
    -- --ignored                                         6 passed
cd core && KEEPCLONE_SERVER_URL=http://localhost:8094 \
    cargo test -p keepclone-core --test live_sync \
    --test live_convergence -- --ignored                 5 + 15 passed
cairn arch check                                         10 notices, the
                                                         same as before
```

The wasm clippy line is a real gate on this machine: `clang 14` and the
`wasm32-unknown-unknown` target are both installed.

The four greps the plan names all answer as it says: nothing in
`enrolment.rs`, `ports.rs`, `api.rs` or `device.rs` names `reqwest` or
`NativeHttp`; no `auth/enrol` string is left in `live_support/mod.rs`;
`doc/toolbox.md` carries `live_account` in three places; and `core/`
holds no mocking crate.

The live run used a stack of this branch under its own project name on
ports 8094/9094, brought up and taken down with `-v` by this task. The
shared stack on 8080/9090 was not touched.

49 new tests in all, every one named after the behaviour it pins. Four
of them are about what a keychain that says no leaves behind, and three
of those were run against the previous write order to check they fail
for what they name (`40-log.md`).

## Documentation

- `core/doc/architecture/account.md` is the new page: where the four
  things a device holds live, the ladder as a sequence diagram with
  every refusal on it, what a rejoin keeps and a move clears, sign-out
  against revocation, why the passphrase changes no key, and four traps
  — the write order and what each failure point leaves, what a binding
  owes a secret that crosses it, the device list's two ids, and the
  wasm build that proves the port.
- `doc/encryption.md` was wrong about the key-material row: adoption is
  a `POST` and the row is reached through four calls. Fixed in this
  pass, as the plan's last risk expected.
- ADR-0038's `built_note` names the lifecycle and `SecureStore`, and its
  not-built list now names the two ports that really remain. No
  rationale and no revision line was touched.
- `doc/toolbox.md`'s live row names the third `--test` and says what it
  drives.

## Follow-up

- **The bindings do not expose any of this.** Unit 4 bridges it, as the
  plan says; `bindings/flutter` and `bindings/wasm` only had to go on
  compiling, and they do.
- **No shell fills `SecureStore` yet.** Every test uses the hand-written
  in-memory fake; the Flutter keychain and the browser's store arrive
  with the shells.
- **A biometric gate and a locked-but-syncing mode are still not built**
  (`doc/encryption.md` says so), and nothing here moved towards them.
- **A binding must not print these types.** `SecretString` redacts
  itself in Rust and arrives in Dart as a plain `String`:
  `flutter_rust_bridge` generates a `toString()` that prints every
  field, so the task that bridges `RecoveryKit`, `CreatedAccount` and
  `MintedApiKey` owns that (`core/doc/architecture/account.md`).
- **`ServerConfig.token` is a `String` with a hand-written `Debug`.**
  It redacts, but it is not zeroized, because the plan's boundary keeps
  that struct's shape for `Account::open_with`'s callers. Making it a
  `SecretString` is a line of work for whichever task next opens that
  signature.
- **A sign-out keeps `device_id`**, which is the maintainer's call and
  what keeps a device one row on the account's list rather than a new
  one per sign-out. The cost is that the same id is sent to
  `POST /auth/enrol` for whichever account signs in next, so two
  accounts enrolled from one device carry a value a server can join
  them on. Nothing outside the device's own database has to be the same
  id; making it per-account is a task of its own.
- **The wasm bundle now carries Loro.** `keepclone-sync` is an
  unconditional dependency of the facade, so the browser build pulls
  the document crate in whether or not a caller there uses it. Nothing
  measured what it costs the bundle.
- **`Account::devices` makes two reads that could be one call each way
  round.** It fetches the list and then the names record; a shell
  refreshing a device screen pays both. Nothing measured says it
  matters.
