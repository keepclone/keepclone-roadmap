# Let a device the server dropped discard what it still holds

# Abstract

After the server refuses a device's token, its keyring and notes stay
on the device by design. The connect screen offers only to join again,
and no screen reaches the `SignOut` the core already accepts in
`NoAccount`. A person cannot remove a dropped account's data without
joining another account.

# Context

```yaml
core/crates/keepclone-core/src/application/session.rs:
  :391-400 the drop removes the token entry alone; keyring and bound
           database stay (F131's plan)
  :152-160 out_of_phase lets SignOut through in every phase
core/crates/keepclone-core/src/enrolment.rs:184-189 sign_out: both
  secret entries removed, every table emptied
mobile/lib/auth/connect_screen.dart: join or create an account; no
  sign-out. opening_screen.dart:75 has one, for Enrolled only.
```

Joining the same account again picks the data up. Joining another
account clears it. Neither helps someone who is done with that
account on this device. Google Keep removes an account's notes from
the device when the account is removed from the device.

**v4, not v2.** The old client kept the data after a revocation on
purpose (`frontend/lib/auth/domain/auth_service.dart:372-384`,
`signOutAfterRevocation`). Its login screen offered no way to discard
it, and its sign-out lived on the Account screen, which needs a
session. So v2's baseline does not include this. It is a new surface
on the account UX.

Depends on F131: the offer belongs only on a device that holds a
dropped account, and F131's `NoAccount { cause }` is what says so.

# Goal

A device the server dropped can remove that account's keys and notes
from itself without joining any account.

# Acceptance Criteria

- The connect screen, under F131's cause, offers to remove what the
  device holds. It asks for confirmation that names the loss and then
  sends `SignOut`.
- After it, a restart settles to `NoAccount` with no cause.
- Open, settled at preparation: whether the confirmation counts the
  work that never reached the server (the Account screen's warning
  does). If it does, the core needs a read that answers in `NoAccount`.
- Widget tests: the offer shows only under the cause and sends the
  command. The mobile gate, and the core's if it changes, are clean.

# Evidence

- F131's `30-plan.md` (the drop, V5); the paths above
