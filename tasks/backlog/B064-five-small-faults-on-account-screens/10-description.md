# Fix five small faults on the connect and account screens

# Abstract

Five small faults, each seen on a device: Enter in the new-passphrase
field closes the keyboard instead of moving to the repeat field, the
rename hint says "Pixel 8" on any phone, and "Could not reach that
server" stays after the address is edited. The caution shown for a plain
`http://` server wears a green open padlock, which reads as safe.
Cancelling the "Create a new account?" question brings the keyboard back
up over the create button.

# Context

Four nits from `F111`'s device checks, all in `mobile/lib/auth`, small
enough for one pass:

```yaml
passphrase screen:
  Enter in "New passphrase" closes the keyboard instead of moving to
  "Repeat the new passphrase"; the field has no onSubmitted and no
  next action (passphrase_screen.dart:255-260)
devices screen, rename dialog:
  the hint reads "Pixel 8" on a Samsung (devices_screen.dart:288)
connect screen, after a failed test:
  "Could not reach that server" stays while the address is edited;
  _addressChanged clears the server and the missing-keys flag and not
  the sentence (connect_screen.dart:70-75)
connect screen, plain http:// caution:
  Icons.lock_open_outlined in the tertiary colour, which renders green
  and reads as safe (connect_screen.dart:364)
```

## Widened, 2026-09-27: the fifth, after `B063`

Found in `B063`'s execution, 2026-09-27 (its `50-result.md`,
Follow-up 1, device step 4 on emulator-5554). `B063` puts a question
in front of `Create a new account instead`:

```yaml
connect screen, Cancel on "Create a new account?":
  the dialog hands focus back to the field that had it (the recovery
  field in step 4), so the keyboard opens again and covers the create
  control; nothing moves and nothing is sent, but a second try needs
  the keyboard closed first. Material's default focus restoration
```

The obvious fix is to take focus off the fields before the question
opens (or not restore it on Cancel); which one is for preparation.
It needs `B063`'s question to exist, hence the dependency.

# Goal

Each of the five reads and behaves as a person expects.

# Acceptance Criteria

- Enter in the new-passphrase field moves to the repeat field.
- The rename hint names nothing a phone might not be — the device's own
  model, or a neutral example.
- Editing the address clears the sentence the last test left.
- The caution's icon and colour read as a warning, shown to the
  maintainer rendered before it is chosen.
- After Cancel on the create question the keyboard stays shut and the
  create control is where it was drawn.
- A widget test for the first, third and fifth.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F111`'s device checks on the Galaxy S23 (Android 16, SwiftKey)
- `mobile/lib/auth/passphrase_screen.dart:255-260`,
  `devices_screen.dart:288`, `connect_screen.dart:70-75`, `:364`
- `B063`'s `50-result.md`, Follow-up 1, and its step 4 frame
  `step-4-after-cancel.png`, 2026-09-27
