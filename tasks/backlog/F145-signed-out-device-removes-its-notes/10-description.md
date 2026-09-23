# Let a device the server signed out remove the notes it still holds

# Abstract

A device the server signed out keeps its notes, so it can rejoin
without losing unsent work. The screen it lands on offers only to join
an account or create one. A person who wants the notes off that device
cannot remove them from the app.

# Context

Found in `F131`'s preparation (the lead's note: "dropped device cannot
discard what it holds"). Checked at `cfd1ad4`:

```yaml
core/crates/keepclone-core/src/application/session.rs:
  the drop (server sign-out) removes the token alone and keeps the
  keyring and every record (F131's 30-plan.md: session.rs:391-400);
  SignOut is allowed in every phase (out_of_phase, :153-160), and it
  removes both secrets and empties the tables
mobile/lib/auth/connect_screen.dart:317-343:
  Connect this device, Join the account just created, put the keys back
  and join, Create a new account; no way to remove what the device holds
mobile/lib/auth/account_screen.dart:312:
  "Removes every note from this device": the sign-out an open account
  offers
frontend/lib/auth/domain/auth_service.dart:144:
  the old client kept that work on purpose after a revocation and
  offered no removal either
```

The old client did not have this, so it is new to the product (v4).
Whether Google Keep offers it after an account is removed from a
device was not checked.

# Goal

A person on a device the server signed out can remove the notes it
holds, knowing that unsent work goes with them.

# Acceptance Criteria

- The connect screen, when the device was signed out by the server and
  still holds an account's data, offers to remove it, and asks first
  (the question says unsent changes are lost).
- Removing sends `SignOut`; afterwards the device holds no notes and no
  keys, and the screen reads as on a fresh install.
- Widget tests cover the offer, the question and the result.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F131`'s `10-description.md` and `30-plan.md`
- `session.rs:153-160`, `connect_screen.dart:317-343`
