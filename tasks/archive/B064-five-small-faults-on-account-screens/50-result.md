# B064 result

## Commit

`24ee6e8e` on `fix/B064-five-small-faults-on-account-screens`, cut
from `b3bf7035`:

```
fix(auth): let Enter move on, and keep the keyboard shut after Cancel
```

Body: the five faults and their causes; footer `Closes B064`.

## Steps the lead's brief took over

- Status changes: the lead ran `roady task start B064`; this execution
  ran no `roady task` command and committed nothing in the store. The
  lead commits this file and `40-log.md` and runs `roady task review`.
- Commit: made on the task branch with the lead's permission, rather
  than proposed.
- Escalation: goes to the lead as a signal in the report.

## Summary

Five faults in `mobile/lib/auth`, each confirmed on `b3bf7035` before
the change (`40-log.md`), each fixed by one parameter or one line:

| # | fault | fix |
|---|---|---|
| 1 | Enter in a secret field with a field after it closed the keyboard | `SecretField` takes `focusNode` and `nextField`; with `nextField` the key reads "next" and Enter focuses that field |
| 2 | rename hint "Pixel 8" on every row | "Enter device name" (V3) |
| 3 | an address edit left the sentence under the form | `_addressChanged` also clears `_said` (V4) |
| 4 | the http caution's open padlock in a green `tertiary` | `Icons.no_encryption_outlined` in `colorScheme.error` (V5, default C; no pick came back) |
| 5 | Cancel on a question gave the focus back to the field | `primaryFocus?.unfocus()` before "Create a new account?" (V6) and "Remove the passphrase?" (V7) |

Where to look: `secret_field.dart` (the `_moveOn` path) and the two
unfocus lines.

## Acceptance Criteria

Every new fault test was run with the `lib` diff reverted and the
tests kept; all eight failed there, and pass on the branch.

- **Enter moves to the next field, keyboard open; Enter in the last
  does what it did.**
  `passphrase_screen_test`: "Enter moves from field to field and saves
  from the last" (Current → New → Repeat, focus and
  `testTextInput.isVisible` checked; Enter in Repeat sends one
  `SetPassphrase`). `connect_screen_test`: "Enter in the API key moves
  on to the recovery code" (Enter in Recovery code sends one `Enrol`).
  Base: `Expected: true / Actual: <false>` on the focus check. With
  Flutter's plain "next" (no `onEditingComplete`) both also fail: the
  eye takes the focus (`40-log.md`).
- **The rename hint names nothing a device might not be.**
  `devices_screen_test`: "an emptied name on This device / on Pixel 8
  asks for one in plain words". Base: `Found 0 widgets with text
  "Enter device name"`, both rows.
- **Editing the address clears the sentence.**
  `connect_screen_test`: "editing the address takes away what the old
  one answered". Base: still `Found 1 widget with text containing Could
  not reach that`. Boundary guard: "keeps its key through an edit of
  the address" (edit, test again, "Join the account just created" sends
  a second `Enrol` and no second `CreateAccount`); passes on base and
  branch, as a guard should.
- **The caution reads as a warning, shown rendered before it is
  chosen.** `connect_screen_test`: "it wears a struck padlock in the
  error colour" (fails on base: no such icon). The rendering of A-E is
  the lead's, under `artifacts-42c76bb/`; C shipped as the default.
- **After Cancel the keyboard stays shut and the controls stay where
  drawn.** `connect_screen_test`: "Cancel leaves the keyboard shut and
  every control in place" (phone-sized view, Recovery code focused
  first; no field focused, `isVisible` false, positions equal).
  `passphrase_screen_test`: "Cancel on removing it leaves the keyboard
  shut". Base: `Expected: false / Actual: <true>`. B063's create
  tests (yes sends one `CreateAccount`) stay green.
- **A widget test for Enter, the cleared sentence and each Cancel:**
  the tests above.
- **analyze and test clean:** below.

## Changes

- `mobile/lib/auth/widgets/secret_field.dart`: `focusNode` and
  `nextField`; the keyboard action pinned to "next" or "done"; Enter
  either focuses `nextField` or submits. Doc says which.
- `mobile/lib/auth/passphrase_screen.dart`: focus nodes for New and
  Repeat, Current → New → Repeat; unfocus before "Remove the
  passphrase?".
- `mobile/lib/auth/connect_screen.dart`: a node for Recovery code, API
  key → it; `_addressChanged` clears `_said`; the caution's icon and
  colour; unfocus in `_askForANewAccount`.
- `mobile/lib/auth/devices_screen.dart`: the rename hint.
- `mobile/test/auth/connect_screen_test.dart`,
  `passphrase_screen_test.dart`, `devices_screen_test.dart`: the tests
  above.
- `mobile/doc/architecture/auth.md`: see Documentation.

## Tests

| check | result |
|---|---|
| `cd mobile && fvm dart format .` | 0 changed |
| `cd mobile && fvm flutter analyze` | No issues found |
| `cd mobile && fvm flutter test` | All tests passed (+2030) |
| `cairn arch check` | no findings |

No device walk; that is the lead's call. `golden_path_check.py` taps
"Create a new account instead" by its label, which did not change.

## Documentation

`mobile/doc/architecture/auth.md`:

- new trap "Flutter's "next" on a secret field lands on its own eye",
  bound to `secret_field.dart`.
- new trap "A dialog gives the focus back to the field that had it",
  bound to `connect_screen.dart` and `passphrase_screen.dart`; says
  why it is at the call site and not in `confirmStep`.
- "Making an account asks first": Cancel leaves the keyboard shut.
- "The cleartext caution": the icon and why not `tertiary`.

Left alone: `confirm_step.dart` (Boundary, V6).

## Follow-up

- Noticed: the rename dialog's title "Name this device" is shown on
  every row, and on that screen "This device" means the phone in hand
  (Boundaries, out of this task).

# Noticed
- auth.md, "A dialog gives the focus back": "Android's own dialogs leave the keyboard as it was" reads two ways; only "as it was while the dialog was up" agrees with the fix (reviewer, nit).
- The caution's colour test checks the token (scheme.error) under the test's default theme, not a rendered red (reviewer, note).

Tip after the lead's rebase onto 4a1dca4d: `6ee846ce` (the same change as 24ee6e8e).
