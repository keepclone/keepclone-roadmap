# Log: B154

## Assumptions, checked at b01bcaf4

- `_leave` is the only place "Empty note discarded" is said: held. A
  grep over `mobile/lib` finds the sentence once,
  `note_editor_screen.dart:231`, inside `_leave`.
- `account_screen.dart:215` is the only `popUntil` over every route:
  held. The other two `popUntil` calls in `mobile/lib` are the editor's
  own (`note_editor_screen.dart:280`, up to its own route; `:322`, the
  popups above it). No `pushAndRemoveUntil`, `pushReplacement` or
  `removeRoute` exists in `mobile/lib`.
- `NoteEditorScreen` is pushed only from `notes_list_screen.dart` and
  `sync/widgets/row_card.dart`: held (`notes_list_screen.dart:352, 394`,
  `row_card.dart:67`).
- The veto row's other two facts: `AccountScreen` is built only at
  `main.dart:219`, the list drawer's `_theAccount`; the editor pushes
  only the picture viewer (`note_pictures.dart:85`) and opens dialogs
  and sheets, none of which pushes the account screen. Held.
- Plan line numbers moved since 688e613c (B139, B159 landed): `leave()`
  is `open_note_editor.dart:444-466`, `_leave` is
  `note_editor_screen.dart:218-234`, `PopScope` at `:545`. The shape is
  as the plan reads it.

## Test fake

The plan asks for a fake that refuses a `Note` read once `CloseNote`
was sent. The screen test's `_Note` did not; it now tracks whether a
session holds the note, as the pictures test's `_Note` does, and
answers `NoteNotOpen` to a read no session holds. `_Gate` hands a held
read to the inner fake at send time and holds only the reply, so the
held read is still answered as an open session's.

## Plan corrected: pop while the route is current, not while mounted

The plan said "pop only if still mounted, as today". The red run showed
that is not enough. A popped route stays mounted through its exit
animation (about 300 ms). When the first leave's read answers inside
that window — the common case on a device, where the read takes
milliseconds — the base was still mounted, said the sentence and called
`Navigator.pop()` a second time, which popped the screen beneath (the
list) too. The red tests showed `didPop` counted 2. So `_leave` now
takes the route before it waits and pops only while `route.isCurrent`,
the same check `F148` gave `_trash`. Still `_leave` only; `leave()`
untouched. The description's case (the answer after the exit animation
ends) is the other test and failed at base on the missing sentence.

The more sheet's Restore pops its sheet before calling `_leave`, so the
editor's route is current again by the time `_leave` takes it.

## Plan claim adjusted

"A note with words, two backs: nothing is said, nothing trashed." A
note whose fields hold words takes no read, so its leave has no window
a test can hold open with `_Gate`. The test instead uses a new note
whose fields are empty while the core holds a word: its leave reads,
the read is held, and the second back lands in that window. That is
the case where a fix that said the sentence on any answer would show.
