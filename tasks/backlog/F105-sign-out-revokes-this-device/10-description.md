# Sign out revokes this device on the server, best effort

# Abstract

Signing out is purely local today. The device's row and its token stay
valid on the server until somebody revokes them from another device.

# Context

`Enrolment::sign_out` in `core/crates/keepclone-core/src/enrolment.rs`
removes the keyring entry and the device token from the `SecureStore`
and clears the account's local data. It makes no server call, so the
token it just discarded still authenticates.

Two things compound it. A sign-out also clears the device id (commit
`19491bc`), so a re-enrol onto the same account mints a new device
rather than reusing the old row — every sign-out and re-enrol cycle
leaves one more row behind, each with a live token. And the person
signing out is usually the only one who would notice: a device handed
on or sold is exactly the case where nobody goes to another device to
tidy up afterwards.

Being offline is a normal state here, not an error. A sign-out that
cannot reach the server still has to complete, clear the secrets and
say nothing alarming.

# Goal

On sign-out, ask the server to revoke this device before the local
secrets are gone, and proceed with the local sign-out whatever the
answer is.

# Acceptance Criteria

- A sign-out with the server reachable revokes this device's row, and a
  later request carrying the old token is rejected.
- A sign-out with the server unreachable still clears the keyring entry,
  the device token, the device id and the account's local data, reports
  no error to the caller, and leaves nothing queued to retry.
- A sign-out whose revoke call is refused behaves as the unreachable
  case: the local sign-out is not conditional on the server's answer.
- The revoke attempt is made by the core, so both shells get it without
  doing anything of their own.

# Open questions

- Does the backend let a device revoke itself? `DELETE
  /auth/devices/{id}` exists in `backend/doc/architecture/api.md` as
  "sign a device out for good", but whether the caller's own id is an
  accepted argument, or whether a revoke-self call has to be added, is
  not settled. If it has to be added, this task grows a backend half.

# Evidence

- `core/crates/keepclone-core/src/enrolment.rs` — `sign_out` touches
  only the `SecureStore` and local storage.
- Commit `19491bc`, which made the device id part of what a sign-out
  clears.
- `backend/doc/architecture/api.md` — the device endpoints as they
  stand.
