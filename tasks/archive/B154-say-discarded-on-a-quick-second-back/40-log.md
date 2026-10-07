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

Lead, review round 1: exit back, 2 findings (the sign-out row in editor.md gives a reason that does not cover the account screen path, though the conclusion holds for another reason; the pick test holds an attach, not the pick, so it stays green with the held-pick wait removed), no RFC; the reviewer ran three mutations and a probe.

## Review round 1

Rebased onto bed70a1f (B174, B141) with no conflict; amended into the
one commit.

1. The sign-out row. Agreed: the account screen has no `PopScope`, and
   its `popUntil(isFirst)` runs after `await widget.core.signOut()` on
   a navigator taken before the wait (`account_screen.dart:176, 195,
   215`). So back during the sign-out, then opening a note, puts an
   editor under that pop. Read in the core: `serve` hands every command
   but the three that park to `dispatch_now` and awaits it
   (`session.rs:126-130`); `SignOut` is dispatched at `:183` and is not
   in `parks()` (`:659`). So the `TrashWindow` that Delete asks first
   waits behind the sign-out, and no `Trash` is out when the pop comes.
   The row in `editor.md`'s Delete table and the result now give that
   reason.
2. The pick test. Agreed: it held an attach, and `_readHoldsNothing`
   also waits for pictures in flight. It now holds the picker
   (`holdsItsAnswer: true`) and checks no `Trash` before the picker
   answers. With `await _picksAnswered();` removed from `leave()` it is
   red: the second `_pressBack` finds no back button (the first leave
   did not wait, trashed and popped). With `_leave` at bed70a1f it is
   red on "Empty note discarded" (0 found). Green with the change.
Lead, review round 2: exit accept, 0 findings, no RFC. Rebased by the lead onto main 88afcfd0: one conflict in editor.md Delete table (B175 row and the sign-out row), both rows kept: tip 99862a2d; mobile gate re-run by the lead: format 0 changed, analyze clean, fvm flutter test +1826 passed, arch check clean. Reviewer asked to re-check the merged table.
Lead, review round 3: exit accept, 0 findings, no RFC (the merged table checked).
