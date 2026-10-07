# Plan: B154 — still say "Empty note discarded" when back is pressed twice quickly

## Open to veto

| Question | Default | Why | Alternative |
| --- | --- | --- | --- |
| The shape of a second back while the first leave is out | It still pops at once, as today; the first leave's "Empty note discarded" is said over a messenger `_leave` takes before it awaits | The pick's sentence already works this way (`editor.md`, "Back waits for the pick": "a second back pops at once … its sentence is said over the list"); a stuck first leave still lets the person out, which `B132` and `B153` rely on | (a) `leave()` hands every caller the first call's future: a stuck picker then holds both backs. (b) Ignore the second back: same hole |
| A sign-out's pop while the editor's Trash is out (F148's case) | Shown unreachable, by reading; one sentence in `editor.md`'s Delete table; no test, no code | The only pop of every route is `account_screen.dart:215`; the account screen is pushed only from the list's drawer (`main.dart:218`); the editor pushes only the picture viewer (`note_pictures.dart:85`); so the editor is never under the account screen | A guard in `_trash` against a route that is no longer active: code for a path nothing reaches |
| Queue or replace the discard sentence | Unchanged (queued after what is up) | `B128` decides it, on the same line | Fold `B128` in here: the lead's call |

## Analysis (at 688e613c)

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  444-470  leave(): `if (_left) return false;` - a second call answers
           "nothing discarded" at once while the first waits on a held
           pick (_picksAnswered) or on _readHoldsNothing's Note read
mobile/lib/notes/editor/note_editor_screen.dart:
  526-532  PopScope(canPop: false): every back calls _leave
  218-234  _leave: discarded = await leave(); `if (!mounted || _closingGone)
           return;` - the first call's true meets an unmounted screen
           and says nothing; the second call's false pops
```

Still real after `B132` (done). No other task fixes it. `B141`
changes what `leave()` decides for a never-drawn note; `B153` makes a
stopped core's ways out answer; `B128` changes how the sentence is
shown. None changes who says it after a second back.

## Implementation strategy

- In `_leave`, take the `ScaffoldMessenger` before awaiting `leave()`.
  When it answers true, say "Empty note discarded" through it whether
  or not the screen is still mounted (not when `_closingGone`). Pop only
  if still mounted, as today.
- `leave()` and its `_left` answer stay unchanged.
- Sign-out case: confirm the three facts in the veto row against the
  tree; write the sentence in `editor.md`'s Delete table next to "back
  pressed while the Trash is out".

## Files to modify

```yaml
mobile/lib/notes/editor/note_editor_screen.dart: _leave only
mobile/test/notes/editor/note_editor_screen_test.dart (or note_pictures_test.dart
  for the pick case): new tests
mobile/doc/architecture/editor.md: "A new note's pictures are read
  before it is closed" (the second back) and the Delete table
```

## Task checklist

1. Red first: an empty new note, the first back's `Note` read held
   (a withholding fake such as `_Gate`), a second back, then release.
2. Change `_leave` as above.
3. The pick case: a pick held, back twice, the pick refused too large
   for every picture; both sentences are said and the note is trashed once.
4. Doc sentences; toolbox rows.

Claims the tests must prove (the fake refuses a `Note` read once
`CloseNote` was sent, `NoteNotOpen`, as the core does; the pictures
test's `_Note` already does):

- two backs while the first leave's read is held: the editor's route
  pops once, `Trash` is sent once, "Empty note discarded" is shown.
  Red at the base.
- the same with a pick held: the pick's sentence and then "Empty note
  discarded" are both shown; one `Trash`, one `CloseNote`.
- a leave that never answers: the second back still pops (existing
  test "a picker that never answers holds the session open…" stays green).
- a note with words, two backs: nothing is said, nothing trashed.

## Boundaries

- Do not change `leave()`, `_left`, `_readHoldsNothing` or `_asked`
  (`B141`, `B153` change them).
- Do not change `showSnackBar` to replace the current snackbar: `B128`.
- Do not change `_trash` or `_sayMovedToTrash`.
- No core or message change; mobile only.
- Shared files: `note_editor_screen.dart` `_leave` is also changed by
  `B153` (a throw from `leave()`/`restore()`); `leave()`'s answer is
  changed by `B141` (true only when the core took the trash), which this
  plan reads and does not touch; `editor.md`'s "A new note's pictures
  are read before it is closed" (`B141` too) and Delete table; the
  editor test file. Rebase on whichever lands first.

## Definition of done

```sh
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

No device step: the window between two backs is a held read, which a
fake holds and a device does not.

Assumptions to check before the first edit:

- `_leave` is the only place "Empty note discarded" is said.
- `account_screen.dart:215` is the only `popUntil` over every route.
- `NoteEditorScreen` is pushed only from `notes_list_screen.dart` and
  `sync/widgets/row_card.dart`.

## Risks

- The sentence lands on whatever screen is up when the read answers,
  as the pick's sentence already does. A person who opened another note
  within that read would see it there; the read is milliseconds.
- If `B128` lands first, the pick case's two sentences replace each
  other instead of queueing; the test then asserts the order seen, not
  both on screen.
- Not in scope, noted: when the server drops the device, the root
  becomes the connect screen while the editor stays pushed above it
  (`editor.md`: `B069`'s); a Trash taken then says its notice over the
  connect screen. It is the editor's own pop, not this task's case.
