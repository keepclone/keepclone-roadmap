# Keep one stray tap on the connect screen from making a new account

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

## Seen again, 2026-09-27, and why it is version 1's

The device batch at dcb097b (emulator) made a second orphan account on
the shared stack. This time the tap was not meant for a button at all:

```yaml
what_moved: the keyboard opened and the fields moved up; "Create a new
  account instead" took the place where the recovery-code field had
  been, and a tap meant for that field made the account
api_key_field: filled - the person was plainly joining, and one tap
  still made a new account with no question
why_it_moves: build() puts the form in Center > SingleChildScrollView
  (connect_screen.dart:231-234); the keyboard shrinks the viewport and
  Center re-centres the whole column, so every control shifts under a
  finger that is already on its way
old_client: the same Center > SingleChildScrollView and the same
  one-tap _createAccount (login_screen.dart:207-208, 124-139)
```

Twice in two batches, on two devices, and the second on the ordinary
path of joining an existing account: tapping into the next field. A
first-run step every person takes can make an account they did not
want and cannot remove, and leaves the device on it. That is a hazard
on an ordinary phone, so this moves from v2.1 to v2.0. `D023`'s triage
kept it out of version 1 as "a mis-tap at setup; once"; the second
account, from a tap into a field rather than near a button, is what
that verdict did not have.

The two shapes are not exclusive, and the maintainer took both. A layout that does not re-centre
when the keyboard opens (the column anchored to the top) stops the
shift that made both taps land; a confirmation stops any other stray
tap. Google Keep has no in-app account creation to compare with.

# Goal

Making an account takes a deliberate second step, and a tap meant for
joining cannot make one.

# Acceptance Criteria

Both shapes, the maintainer's choice (2026-09-27):

- The connect screen's column no longer moves when the keyboard opens:
  every control of the join form is where it was drawn before, and a
  control the keyboard covers is covered, not shifted.
- `Create a new account instead` asks first — one question saying a
  new, empty account will be made on this server and joined — and only
  its affirmative sends `CreateAccount`; Cancel, and dismissing the
  question, send nothing and keep every field.
- A tap into the recovery-code field after the keyboard opened from the
  API key field focuses that field and sends nothing.
- Widget tests: one tap on the create control sends no `CreateAccount`;
  confirming sends exactly one; opening the keyboard moves no control.
- Everything the screen offers today stays: registration closed offers
  no create control, a refused join after a create keeps the minted key
  and offers `Join the account just created`, and the kit offer follows
  a new account.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F111`'s device checks — an orphan account made by a mis-tap
- The device batch at dcb097b (a debug build of main, emulator-5554,
  2026-09-27): a second orphan account. With the keyboard open the
  fields moved up, and "Create a new account instead" took the place
  where the recovery-code field was; a tap there created an empty
  account with no question, although the API key field was filled. No
  frame of the tap was taken
- Preparation's frames, before and after an anchored column, in
  `{keepclone}/screenshots/B063-ff4cfbc`: with the
  keyboard open, the create control lands on y 1440-1503, inside the
  band the recovery field had just been drawn in (1368-1596)
- `mobile/lib/auth/connect_screen.dart:231-234` (the centred column),
  `298-344` (the join form; the create control at 337-343), at dcb097b
- `frontend/lib/auth/presentation/login_screen.dart:124-139, 207-208,
  277-282`
