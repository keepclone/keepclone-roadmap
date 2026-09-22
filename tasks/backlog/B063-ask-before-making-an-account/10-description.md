# Ask before the connect screen makes a new account

# Abstract

`Create a new account instead` makes an account on the server on one
tap, directly under the join button, and a mis-tap while the keyboard
shifted the layout left an orphan account behind.

# Context

```yaml
mobile/lib/auth/connect_screen.dart:307-332
  BusyButton "Connect this device", then (registration open) a
  TextButton "Create a new account instead" -> _createAccount, which
  sends CreateAccount at once
frontend/lib/auth/presentation/login_screen.dart:124-139,280-281
  the old client: the same one-tap create, then the kit dialog
```

A person joining an existing account types the API key and the
recovery code; the keyboard opens and the form shifts, and a tap meant
for `Connect this device` lands on `Create a new account instead`. The
server now holds a new, empty account nobody will use, and the device
is on it (`F111`'s device checks, Galaxy S23). Nothing in the app can
delete an account (`F102` is v4).

The old client behaved the same, so this is not a lost feature; it is
a hazard the new screen's layout makes easy to hit, and it leaves
something behind on the server that the person cannot remove.

# Goal

Making an account takes a deliberate second step, and a tap meant for
joining cannot make one.

# Acceptance Criteria

- `Create a new account instead` asks first — a dialog saying a new,
  empty account will be made on this server — or is moved away from the
  join button so a shifted layout cannot put it under the join tap;
  preparation picks one.
- Cancelling sends nothing.
- A widget test: one tap on the create control sends no `CreateAccount`.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F111`'s device checks — an orphan account made by a mis-tap
- `mobile/lib/auth/connect_screen.dart:307-332`
- `frontend/lib/auth/presentation/login_screen.dart:124-139`
