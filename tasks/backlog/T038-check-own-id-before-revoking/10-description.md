# Stop a device revoking itself by checking its own id

# Abstract

The check that keeps a person from revoking the device they are holding
trusts a flag the server sets on the device list, although the core
knows its own device id and the list carries one to compare. A server
that set the flag wrongly would let a device revoke its own access;
nothing has seen this happen. Comparing the two ids costs one comparison
and makes the answer the core's own.

# Context

`F109` gave a shell the account's devices and a revocation. The guard
that keeps a person from revoking the device they are holding reads the
server's word for it:

```yaml
application/devices.rs:80   if listing.current { ThisDeviceCannotBeRevoked }
                            — `current` is a field the server set
the core already holds:     device_id, in its own meta row
the listing already has:    listing.device_id, read in the same call
```

The listing is fetched, parsed and iterated in this same function, so
comparing `listing.device_id` against the core's own costs one
comparison and no extra call. It makes a guard about *this device* the
core's own answer rather than a remote one — which is the direction
everything else in the core goes.

This is not a reported failure. A server that mis-sets `current` would
let a device revoke itself and then find its own token dead; nothing has
shipped and nothing has seen it.

# Goal

The refusal to revoke this device is decided by the core, from the id it
holds.

# Acceptance Criteria

- `RevokeDevice` refuses when the listing's `device_id` equals the
  core's own, and the refusal is `ThisDeviceCannotBeRevoked` as before.
- A test with a listing whose `current` flag is wrong in each direction
  shows the core's own answer standing — the guard refuses on the id and
  is not fooled by the flag.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- `F109`'s `50-result.md` — the review that found it
- `core/crates/keepclone-core/src/application/devices.rs:80-86` — the
  guard
- `core/crates/keepclone-core/src/account/devices.rs` — the listing it
  reads
- `core/doc/architecture/account.md` — the device list the server keeps
  no names in
