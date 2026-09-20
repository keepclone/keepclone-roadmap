# Let a binding reach a server through the facade

# Abstract

`keepclone-core` exports `Enrolment` but no `Http` implementation to
give it, so no binding can call `server_info` or enrol through the
facade alone.

# Context

The facade's own doc comment promises "the `Enrolment` that gets from a
server address to an open account", and that a shell "sees this crate
and nothing behind it". Both cannot be true at once today:

```yaml
Enrolment::new(storage, http: H, secrets: S)   needs an Http
keepclone-core re-exports                      SecureStore, not Http
Http and NativeHttp live in                    keepclone-sync, which a
                                               binding does not depend on
Account::open(storage, keyring_json, server)   fills NativeHttp::new()
                                               and SystemClock itself,
                                               with open_with beside it
                                               for the ports
Enrolment                                      has no equivalent
```

So the account path has a defaulted entry and the enrolment path in
front of it does not. This was found while preparing `F106`, whose
measurement had to work around it.

`F110` bridges the application API and `F111` fills the enrolment
screens; both cross this line. Neither names this gap today.

## Open questions

- Which shape: re-export `Http` and `NativeHttp` from the facade, or
  give `Enrolment` a defaulted constructor beside a `new_with`, as
  `Account::open` / `open_with` already do. The second keeps the port
  types off the facade's surface; the first lets a binding hand in its
  own adapter.
- Whether the wasm target needs the same entry, or stays on the generic
  constructor with the worker's own adapter.

# Goal

A binding that depends on `keepclone-core` alone can ask a server for
its `server_info` and enrol, without naming an `Http` implementation.

# Acceptance Criteria

- A caller with only `keepclone-core` in scope constructs an
  `Enrolment` that speaks to a real server, proved by a test that
  compiles against nothing but the facade.
- The generic path stays: a fake `Http` can still be handed in, and the
  existing enrolment tests keep driving one.
- The facade's doc comment and `core/doc/architecture/account.md` say
  which entry a shell takes and which a test takes.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean, and the wasm check still passes.

# Evidence

- `core/crates/keepclone-core/src/lib.rs` — the module doc and the
  `pub use` list: `ports::{DEVICE_TOKEN_ENTRY, KEYRING_ENTRY,
  SecureStore, SecureStoreError}`, with no `Http`
- `core/crates/keepclone-core/src/enrolment.rs` — `Enrolment::new`
- `core/crates/keepclone-core/src/account.rs` — `Account::open` filling
  `NativeHttp::new()`, and `open_with` beside it
- `F106`'s preparation, where the workaround was needed
