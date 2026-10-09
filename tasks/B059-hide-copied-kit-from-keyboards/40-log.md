# Log

- 2026-10-09 lead: prepared with no signal; B058 lands first (shared recovery_kit_dialog.dart). The handset check in the Definition of done needs the S23, not available today: it goes in the result for the maintainer, the task does not wait in review for it. Finding to file (--milestone none): revealing a typed secret in secret_field.dart offers a Copy that puts it on the clipboard unmarked.

## Execution

Assumptions, checked at b3bf7035 (main, after T063 and B058):

- `Clipboard.setData` in `lib/auth/` only at `recovery_kit_dialog.dart:132`:
  held, same line. Outside the slice, `say_why_disabled.dart:213` only.
- no `MethodChannel` under `lib/`, no `configureFlutterEngine` in
  `MainActivity.kt`: held.
- no `mobile/android/app/src/test/`: held (`debug main profile` only).
- kit copy tests only in `test/auth/account_screen_test.dart`: held.
- B058 landed: it made the dialog `AlertDialog(scrollable: true)` and
  left the `SelectableText` inline in `build()`, now at :211-216
  (plan: :209-214). The change went onto it there. Test line numbers
  moved too (`_clipboardOf` at :351, not :346).
- plan's lead finding (secret_field.dart's reveal gives an unmarked
  Copy) is already filed as B219; cairn context names it on
  `sensitive_clipboard.dart`. Nothing filed again.

Choices inside the plan:

- The shortcut override is a `ContextAction` that finds the
  `EditableTextState` from the invoking context (the field's focus
  node), so it copies the selection the field holds at that moment
  rather than one tracked in the dialog's state.
- A cut intent (`CopySelectionTextIntent.cut`) copies nothing, as
  Flutter's own action does for a read-only field.
- The toolbar copy collapses the selection after copying, as Flutter's
  Copy does on Android, so what the person sees is unchanged.
- Process-text items (`_textProcessingActionButtonItems`, e.g.
  Translate) are left as Flutter builds them, per the Boundary.

The handset check was not run (no device, by the brief). auth.md says
so plainly in the trap section; the maintainer's result replaces that
line.

- 2026-10-09 lead: executor tip aecfdfa0 over b3bf7035; rebased onto ce56ee9c (main after T033, core only) with no conflict, tip a9c48240; reviewed at a9c48240. The executor reported a possible later signal (if SwiftKey ignores the mark, whether to keep the copy button is the maintainer's); the handset check is in the result for the maintainer; no RFC now.

- 2026-10-09 lead, review round 1: exit accept, 0 blocking, 4 non-blocking findings and 4 notes on the handset steps (in the result under Noticed), no RFC; the reviewer ran every probe but the handset check. The handset check and the auth.md line that records it are the maintainer's, in the result.

- 2026-10-09 lead: rebased onto 26e11664 (main after T034, a core test only) with no conflict; tip 4a1dca4d. After the rebase: dart format 0 changed, flutter analyze clean, flutter test +2025 all passed, cairn arch check no findings. Accepted.
