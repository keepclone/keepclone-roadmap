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
enough for one pass. Lines at `3d04d23a`:

```yaml
passphrase screen:
  Enter in "New passphrase" closes the keyboard instead of moving to
  "Repeat the new passphrase"; the field has no onSubmitted and no
  next action (passphrase_screen.dart:262-267; SecretField sets no
  keyboard action, so every one-line secret field ends on "done")
devices screen, rename dialog:
  the hint reads "Pixel 8" on a Samsung (devices_screen.dart:274)
connect screen, after a failed test:
  "Could not reach that server" stays while the address is edited;
  _addressChanged clears the server and the missing-keys flag and not
  the sentence (connect_screen.dart:86-92)
connect screen, plain http:// caution:
  Icons.lock_open_outlined in the tertiary colour, which renders green
  in the amber-seeded scheme and reads as safe (connect_screen.dart:443)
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
  the keyboard closed first. Flutter's route gives its focus back on
  pop
```

## Decided in preparation, 2026-10-09 (open to veto, `30-plan.md`)

- All five are still in the tree; none was fixed by a later task.
- Enter moves on in every secret field that has a field after it: the
  passphrase screen's three, and the connect screen's API key to the
  recovery code (fold-in, same cause).
- The rename dialog renames any row, and the server keeps no model,
  so the hint is a neutral instruction in Keep's style: "Enter device
  name".
- Any edit of the address clears the sentence under the form.
- The caution's default is a struck-through padlock in the scheme's
  error colour, shown to the maintainer rendered with four others.
- The focused field gives up its focus before the create question,
  at the call site; the same before "Remove the passphrase?"
  (fold-in, same fault). The shared question is not changed.

# Goal

Each of the five reads and behaves as a person expects.

# Acceptance Criteria

- Enter in a secret field with a field after it moves the focus to
  that field with the keyboard open: on the passphrase screen Current
  → New → Repeat, on the connect screen API key → Recovery code. Enter
  in the last field does what it did.
- The rename hint names nothing a device might not be.
- Editing the address clears the sentence under the form.
- The caution's icon and colour read as a warning, shown to the
  maintainer rendered before it is chosen.
- After Cancel on "Create a new account?" and on "Remove the
  passphrase?" the keyboard stays shut and the controls are where they
  were drawn.
- A widget test for Enter, the cleared sentence and each Cancel.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F111`'s device checks on the Galaxy S23 (Android 16, SwiftKey)
- `mobile/lib/auth/passphrase_screen.dart:262-267`,
  `devices_screen.dart:274`, `connect_screen.dart:86-92`, `:443`,
  `widgets/secret_field.dart:40-63`, at `3d04d23a`
- `B063`'s `50-result.md`, Follow-up 1, and its step 4 frame
  `step-4-after-cancel.png`, 2026-09-27
