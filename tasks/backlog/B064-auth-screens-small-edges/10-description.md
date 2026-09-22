# Smooth four small edges on the connect and account screens

# Abstract

Enter in the new-passphrase field closes the keyboard, the rename hint
says `Pixel 8` on any phone, `Could not reach that server` stays after
the address is edited, and the plain-http caution wears a green open
padlock that reads as safe.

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

# Goal

Each of the four reads and behaves as a person expects.

# Acceptance Criteria

- Enter in the new-passphrase field moves to the repeat field.
- The rename hint names nothing a phone might not be — the device's own
  model, or a neutral example.
- Editing the address clears the sentence the last test left.
- The caution's icon and colour read as a warning, shown to the
  maintainer rendered before it is chosen.
- A widget test for the first and third.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F111`'s device checks on the Galaxy S23 (Android 16, SwiftKey)
- `mobile/lib/auth/passphrase_screen.dart:255-260`,
  `devices_screen.dart:288`, `connect_screen.dart:70-75`, `:364`
