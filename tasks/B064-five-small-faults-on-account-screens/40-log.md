# Log

- 2026-10-09 lead: prepared; the one signal is a look choice (V5, the http caution's icon and colour), not an RFC: the five candidates are rendered at 42c76bb0 under artifacts-42c76bb/ (A is today's, B to E the candidates; C, the struck padlock in the error colour, is the plan's default) for the maintainer to pick from the picture; the default ships if no pick comes. Lands after T063 and B058 (shared hunks in connect_screen.dart, passphrase_screen.dart, secret_field.dart, devices_screen.dart). Readied.

## Execution, 2026-10-09 (executor under the lead, base b3bf7035)

Assumptions from the plan, checked against b3bf7035:

- `SecretField` used only by `connect_screen.dart` and
  `passphrase_screen.dart`: held (grep over `lib`; one test,
  `secret_field_test.dart`).
- `_said` is the only sentence under the connect form and
  `_addressChanged` the address field's only `onChanged`: held
  (`connect_screen.dart:298`, `:317-325`).
- `'Pixel 8'` in `lib` is only the rename hint: held
  (`devices_screen.dart:298`); in `devices_screen_test.dart` and
  `largest_font_sideways_test.dart` it is a fixture's device name.
- No test finds the caution by `Icons.lock_open_outlined`: held.
- `T063` landed: held. `confirmStep` is `lib/shared/confirm_step.dart`,
  and `_remove` asks through it (`passphrase_screen.dart:126-145`).
- `B058` landed: held. Labels are "Recovery code", "Current
  passphrase" and "Repeat passphrase" (the plan's "Repeat the new
  passphrase" is gone).

Lines moved since 3d04d23a, all five faults still present:

- 1: the passphrase fields are at `passphrase_screen.dart:246-266`;
  "New passphrase" (254-259) has no `onSubmitted`; `SecretField`
  sets no `textInputAction` (`secret_field.dart:44-68`). The API key
  field is `connect_screen.dart:340-345`.
- 2: the hint is `devices_screen.dart:298`, `'Pixel 8'`.
- 3: `_addressChanged` is `connect_screen.dart:87-92`; clears `_server`
  and `_keysAreMissing`, not `_said`.
- 4: the caution's icon is `connect_screen.dart:445`,
  `lock_open_outlined` in `tertiary`.
- 5: `_askForANewAccount` is `connect_screen.dart:169-185`, nothing
  drops the focus before `confirmStep`; same in `_remove`.

What a reader could not get from the diff:

- V2 decided by a test. With `TextInputAction.next` and no
  `onEditingComplete`, Enter in "API key" and in "Current passphrase"
  left the next field unfocused (both Enter tests fail). A scratch test
  (`B064-scratch_test.dart`, deleted) printed the primary focus after
  "next": a `Focus` inside an `IconButton`, the field's own eye, and
  the keyboard hidden. So `SecretField` names the field Enter moves to
  (`nextField`) and requests its focus in `onEditingComplete`; the
  trap for it is in `auth.md`.
- The plan's caution about `FocusScope.of(context).unfocus()` read
  right in `focus_manager.dart:927-940`: unfocusing the focused node
  clears the route scope's history. `primaryFocus?.unfocus()` is what
  the screens call; the Cancel tests fail on the base and pass.
- The first draft of the guard test "keeps its key through an edit of
  the address" re-typed the same address, which calls no `onChanged`;
  it now types a different address first.
- Every new fault test was run against the base `lib` (the diff
  reverted, tests kept): all eight fail there, the guard passes there.

- 2026-10-09 lead: executor tip 24ee6e8e over b3bf7035; rebased onto ce56ee9c (main after T033, core only) with no conflict, tip 63186c66; reviewed at 63186c66. The http caution shipped as the plan's default C; the maintainer picks from the frames under artifacts-42c76bb/ at the accept or later (a one-token change). No RFC.

- 2026-10-09 lead, review round 1: exit accept, 0 blocking, 2 non-blocking findings (in the result under Noticed), no RFC; the reviewer ran every probe but a device walk. The http caution is candidate C; the maintainer may pick another from the frames, a one-token change.

- 2026-10-09 lead: rebased onto 4a1dca4d (main after B059) with no conflict; tip 6ee846ce. After the rebase: dart format 0 changed, flutter analyze clean, flutter test +2034 all passed, cairn arch check no findings. Accepted.
