# Give the engine's meta pass-through a namespace

# Abstract

`SyncEngine::set_meta` writes an unnamespaced key into the same `meta`
table that holds `peer_id`, `device_id`, `account_settings_id` and
`server_base_url`, so one caller-supplied string away is an
engine-owned row overwritten.

# Context

`F109` gave the device's own settings a home by passing them through
the engine into `meta`. The pass-through takes the key as a string and
writes it beside the rows the engine needs to function.

```yaml
engine.rs:599  pub fn set_meta(…)          the pass-through
meta rows the engine owns:
  peer_id, device_id, account_settings_id, server_base_url
keys that reach it today:
  note_sort, watching_since                two constants, in the core
```

Nothing is broken now: both keys are constants in the core, and no
caller supplies one. It is a shape rather than a defect — the surface
makes an engine-owned key reachable, and a prefix on the pass-through
or a typed key enum makes it unreachable at compile time. Doing it
while there are two keys is cheaper than doing it later.

# Goal

A caller of the pass-through cannot name a row the engine owns.

# Acceptance Criteria

- Device settings are written under a namespace the engine's own rows
  are not in, or through a closed key type — whichever is chosen, an
  engine-owned key is not reachable through the pass-through.
- A test shows that the engine's own rows survive a write of every key
  the pass-through accepts.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- `F109`'s `50-result.md` — the review that found it
- `core/crates/keepclone-sync/src/engine.rs:599` — `set_meta`
- `core/doc/architecture/sync.md` — the `meta` table and what it holds
- `core/doc/architecture/application-api.md` — the settings split
  between the account's and this device's
