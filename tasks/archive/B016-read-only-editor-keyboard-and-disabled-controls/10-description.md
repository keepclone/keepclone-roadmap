# Keep the keyboard down on a read-only note, and answer its disabled controls

# Abstract

A read-only note raises the keyboard when its body is tapped, and its
disabled controls say nothing at all

# Context

The editor opens read-only for two reasons, and resolves both into one flag:
the note is in the trash, or sync froze the record so this device may not
write it (`note_editor_screen.dart:169-174`,
[ADR-0024](../../../adr/0024-unapplicable-records-are-quarantined.md)). The
screen's own docstring says what that is supposed to mean — every writing
path refuses at once, and the note *says so* rather than silently swallowing
the edit. Two halves of that promise are not kept.

## The keyboard comes up on a note nothing can be typed into

Tapping the body of a trashed note raises the soft keyboard. Nothing can be
typed into it, so it covers half the note and then has to be dismissed by
hand. The title is already right: it is a `TextField(readOnly: true)`
(`note_editor_screen.dart:630-639`), and Flutter never opens the IME for one.

This is not the screen asking for it. `RaiseKeyboardOnTap` is switched off
on a read-only note (`:206-207`) and `AppFlowyEditor` is built with
`editable: false` (`:217`), which is exactly right — a read-only note is
still meant to be selectable and copyable, and it is selection that drags
the keyboard in behind it:

1. A tap on a non-editable editor still resolves to a selection, because
   that is what makes the note copyable.
2. `KeyboardServiceWidgetState._onSelectionChanged`
   (`keyboard_service_widget.dart:201-231`, appflowy_editor 6.2.0) runs on
   any non-null selection and calls `_attachTextInputService`. It never
   consults `editorState.editable`.
3. The attach reaches `TextInputConnection.show()`, and the keyboard opens.

It was already noticed once, and worked around instead of fixed: the widget
test at `note_editor_screen_test.dart:1101-1114` asserts on
`RaiseKeyboardOnTap.enabled` rather than on IME visibility, and says in a
comment that visibility "is not a clean signal here" for precisely this
reason. That comment is the bug, written down and left.

Whatever fixes it has to keep the note selectable and copyable
(`note_editor_screen.dart:215-217`). The package's one documented knob,
`disableKeyboardService` (`editor.dart:210, 323`), also removes the
`commandShortcutEvents` that carry copy and select-all — which is the copy
path on desktop. There is a second lead in
`selectionExtraInfoDoNotAttachTextService` (`editor_state.dart:31`), which
`_onSelectionChanged` honours at its first line; whether the app can set it
on the selections the editor raises for itself is for `30-plan.md` to
establish.

## The disabled controls answer nothing

In the trash, pin and archive go grey in the app bar (`_PinAndArchive`,
`note_editor_screen.dart:515-547`) and add, colour and formatting go grey in
the bottom strip (`editor_bottom_bar.dart:121-127`). Tapping any of them
does nothing whatsoever — no notice, no explanation. The note answers a tap
in its body and stays silent for exactly the taps that were most deliberate:
the user reaching for the control they want.

The reason is where the notice is mounted. `_TapNotice`
(`note_editor_screen.dart:561-600`) wraps the `Padding` around the editor in
the `Scaffold`'s `body` and nothing else, so the app bar and the bottom
strip — the two places the disabled controls live — are outside it. Its
comment explains at length why it is a `Listener` rather than a
`GestureDetector`; it does not cover the chrome at either end of the note.

The more button is the one control that stays live in the trash, and must:
it is the way out, offering restore and delete forever
(`editor_bottom_bar.dart:88-93`). Nothing here changes that.

# Goal

A note the editor opens read-only never raises the keyboard, and a note in
the trash gives the same answer wherever the user taps — body or disabled
control.

The keyboard half applies to both read-only states; the notice stays
trash-only. A frozen record already says why once, in the attention strip
above the note (`_AttentionStrip`, `note_editor_screen.dart:688-726`), and
unlike the trash it offers nothing the user could do about it — there is no
`Restore` for "wait for sync", so a snackbar would repeat the strip and end
in a dead end. (Decided with the user, 2026-08-15.)

# Acceptance Criteria

- Tapping the body of a trashed note raises no soft keyboard.
- The same holds for a note frozen by sync.
- A read-only note stays selectable and copyable, on every target — a fix
  that buys the keyboard behaviour by removing the copy path is not one.
- On a trashed note, tapping pin, archive, add, colour or formatting shows
  `Notes in Trash cannot be edited.` with its `Restore` action, the same
  notice a tap in the body shows.
- Restoring from that notice leaves the user on the screen, which is what
  restoring from the body's notice already does
  (`note_editor_screen.dart:366-390`).
- Repeated taps replace the notice rather than queue behind it, as now.
- Those controls stay visibly disabled. This gives them an answer, not a
  function.
- The more button stays enabled on a trashed note and still opens restore
  and delete forever.
- On a live note, none of these controls shows a notice, and the keyboard
  behaves exactly as it does today.
- On a frozen note, no notice is shown from the body or from any control,
  and the attention strip is unchanged.
- Covered by widget tests: each disabled control on a trashed note raises
  the notice, a live note's raises none, and a frozen note's raises none.

# Evidence

- User report, 2026-08-15: the keyboard opens on a tap in a trashed note's
  body while the title behaves, and the disabled icon buttons should give
  the same answer the body gives
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:169-235`
  — where `readOnly` is resolved, and what it is passed to
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:561-600`
  — `_TapNotice`, wrapping the body alone
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:515-547`
  and `widgets/editor_bottom_bar.dart:113-141` — the controls outside it
- `frontend/test/notes/note_editor_screen_test.dart:1101-1114` — the test
  whose comment records the IME attaching on a read-only selection change
- `frontend/doc/architecture/editor-screen.md:144-149` — the same defect,
  written down as an accepted consequence of `B013`
- `appflowy_editor` 6.2.0 at the pinned version in the pub cache:
  `keyboard_service_widget.dart:201-231`, `editor.dart:210, 323`,
  `editor_state.dart:31`

# Notes

`B013` reached the same corner from the other side and left an acceptance
criterion reading "a note that opens read-only raises no keyboard, as now" —
which was not true then either. Its `40-log.md` and the test comment above
are the place to start.

Preparation settled the route and read the package to reject three others;
`30-plan.md` §1 carries both. The frozen note's silence was checked against
[ADR-0024](../../../adr/0024-unapplicable-records-are-quarantined.md)
§"What the user sees", which asks that a frozen record open read-only and
say whose version it is — the attention strip, unchanged by this task.

`B013`'s note applies here too: the mobile selection path is not reachable
from `fvm flutter test`, because `SelectionServiceWidget` picks its service
through `universal_platform`, so the keyboard half rests on what the widget
tests can assert plus a check on a device.
