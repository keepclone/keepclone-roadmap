# Plan: F148 — "Note moved to trash" with Undo after the editor trashes

## Analysis

```yaml
editor, at 66398c69:
  note_editor_screen.dart _trash (799-823):
    unreadable -> the lock's sentence; trashWindow fails -> "The trash
    could not be read. Try again."; !mounted || gone -> return;
    confirmTrashNotes(count: 1); !going || !_editable -> return
      (_editable is false once trashed elsewhere or finishing: B132)
    await _editor.trashIt(); if (mounted && !_closingGone) pop()
  open_note_editor.dart trashIt (1609) -> _leaving: _left = true,
    _closeSession (CloseNote once), then _asked(Trash). _asked
    swallows CoreRefused, so trashIt answers nothing either way; any
    other throw escapes _trash uncaught (B153's, not this task's)
  the pattern already in the editor for "say it after the pop":
    _closeOnceGone (259-271) takes ScaffoldMessenger.of(context)
    before anything moves, pops, then sayItWasDeletedForever(messenger)
    (widgets/say_why_disabled.dart:81)
messenger: one, MaterialApp's; the list, the sync screen and the
  editor all reach the same ScaffoldMessengerState
list, untouched here:
  _trashSelection (609-640), _offerUndo (642), _say (455-462,
  persist: false - F118's review: "The Undo notice never went away")
  words for a batch of one: "1 note moved to trash" (the old client's
  list said the same; its editor said "Note moved to trash")
sync screen: row_card.dart:67 pushes the editor too, with push<void>
core: Trash of a trashed note -> Done; Restore -> Done, or NoSuchNote
  for a note the device no longer holds (application-api.md 212-215).
  Nothing missing
golden path, mobile/tool/golden_path_check.py:
  step_delete (905-952): open the note, More, Delete, "Delete note?",
  Delete, wait for the editor gone and the title off the list
  run_golden_path (1194-1219): ... step_delete, step_trash,
  check_trashed, step_sync, check_sync (delivered version moved)
```

Traps read (`cairn context` on every file named below): "A session is
closed by leaving, and by nothing else" (trashIt closes before Trash;
Undo must not reopen or reuse the session); "A note gone from the
account closes the editor" (B119: `_trash` stops short of its pop once
`_closingGone`, and that close has said its own sentence); "A note in
the trash is locked by the read that says so" (a trash made elsewhere
while it asks sends nothing); "A read no second read cures ... locks
the editor" (B142: Delete on a locked note says the lock). B120's
"Empty note discarded" and B128's queueing are the discard's, a
different way out, and stay as they are.

## Implementation Strategy

**The question stays; the notice follows it.** The old client asked
and then offered Undo, and the maintainer chose to ask in `F049`
because the note leaves every device and a snackbar's Undo is gone in
seconds. `B106` recorded Keep's no-question way as a veto that was not
taken, and the list's batch trash asks as well. Dropping the question
from the editor alone would make the two trashes disagree; dropping it
from both is a decision of its own, not this task.

**The editor says it, over the messenger it took before the pop.**
`_trash` takes `ScaffoldMessenger.of(context)` before its first await
that can outlive the route, trashes, pops, and then says "Note moved
to trash" with Undo over what is underneath: the list, or the sync
screen when "Open note" pushed it. The Undo is built from
`widget.core` and `widget.noteId` read into locals, never from the
screen's state, which is disposed by the time it is pressed — as the
copy review's `_sayCopyTrashed` is built.

**Only a trash this call took and a pop this call made is followed by
the notice.** `trashIt` answers whether the core took the `Trash`
(false on a refusal); the notice follows a taken trash whose pop
`_trash` itself made. A gone close that popped first has said "This
note was deleted forever." and nothing is added to it.

**Undo is a `Restore` on the note id, and its outcome is said:**

```yaml
Done:                    nothing more; the note is back where it was
NoSuchNote:              sayItWasDeletedForever(messenger, actLost: false)
any other refusal:       "That note could not be restored. Try again."
no answer (a throw):     the editor's _coreIsGone sentence, not a new copy
```

**Dismissal**: `removeCurrentSnackBar` before showing, `persist: false`
so an action does not keep it up, and the action's press hides it —
the list's `_say` rules, in the editor's own words.

Rejected on the way:

```yaml
A_editor_answers_its_outcome (the description's earlier default):
  the list's push reads a result and calls _offerUndo. It needs push<T>
  in _pushAndDrainOnReturn and a second reader in row_card.dart, and a
  batch of one would say "1 note moved to trash" rather than the old
  client's and Keep's words. The editor already says what follows its
  own close over the messenger (_closeOnceGone); this is the same shape
Keep's way, no question: reverses F049's choice and B106's kept veto,
  and splits the editor from the list's batch trash
Undo through the editor session (OpenNoteEditor.restore): the session
  is closed and the state disposed; a restore needs neither
```

## Files to Modify

```yaml
mobile/lib/notes/editor/note_editor_screen.dart:
  _trash takes the messenger first, reads trashIt's answer, says the
  notice after its own pop; one private function beside it builds the
  notice and runs the Undo from the core and the id (the doc comment
  on _trash says what follows the trash and why)
mobile/lib/notes/editor/open_note_editor.dart:
  trashIt answers whether the core took the Trash; deleteForever and
  _asked's other callers keep their shapes
mobile/test/notes/editor/note_editor_screen_test.dart:
  the tests below; _Note learns a note deleted forever (Restore and
  Trash refused NoSuchNote), as the core refuses them
mobile/doc/architecture/editor.md:
  "The more sheet's Delete asks first": the notice and its Undo, and
  why the question stays now that an Undo follows (the sentence "nothing
  offers an Undo once the editor has left" stops being true)
mobile/lib/notes/editor/widgets/confirm_trash.dart:
  only if its doc comment ("Where the list offers an undo") no longer
  reads true - it becomes "where an undo is offered"
mobile/tool/golden_path_check.py:
  TRASH_NOTICE and UNDO constants; step_delete checks the notice and
  Undo, presses Undo, sees the note back on the list, and the note is
  deleted again with the notice seen; the module docstring's walk
  order names the undo
doc/toolbox.md:
  the golden path row's "trash it" names the undo, one clause
```

## Task Checklist

1. Baseline: run the done gate's commands and note what is red before
   the first edit.
2. Tests first, on `_pumpPushed` (the editor pushed over a host
   Scaffold), seen red where the notice is claimed:
   - Delete, then Delete: the host shows "Note moved to trash" with
     Undo, and the editor is gone.
   - Undo sends exactly one `Restore` naming the note, after the
     `Trash`, and the notice goes.
   - Undo on a note deleted forever meanwhile says "This note was
     deleted forever."; a refusal of another kind and a core that does
     not answer each say their sentence.
   - Cancel, a tap outside, a window that cannot be read, and a note
     trashed elsewhere while it asks show no notice (the B106 tests
     gain the claim).
   - A `Trash` the core refuses shows no notice.
   - The notice replaces a snackbar already up, and is gone after ten
     seconds with nothing pressed (as F118's "the Undo notice goes by
     itself").
3. `trashIt` answers whether the trash was taken.
4. `_trash`: messenger first, the notice after its own pop, the Undo
   from the core and the id.
5. `editor.md` and, if it no longer reads true, `confirm_trash.dart`'s
   comment.
6. Golden path: the delete step as in Files to Modify; run it against a
   stack of one's own on the emulator (`backend/README.md`).
7. Done gate; `40-log.md`, `50-result.md` with the emulator step below
   for the next APK batch.

Emulator step for the next APK batch:

```yaml
- open a note, More, Delete, Delete: the list shows "Note moved to
  trash" with Undo; press Undo: the note is back on the list, not in
  Trash, and the notice is gone
- the same, press nothing: the notice goes by itself within seconds
- sync screen, "Open note" on a set-aside card, More, Delete, Delete:
  the notice shows over the sync screen
- a second device deletes the note forever from its trash and syncs;
  press Undo on the first: "This note was deleted forever."
```

## Boundaries

```yaml
mobile/lib/notes/list/**: untouched - _trashSelection, _offerUndo,
  _say, _pushAndDrainOnReturn and the batch's words ("1 note moved to
  trash") stay F118's
mobile/lib/notes/list/trash_actions.dart and the trash screen's strip
  (F120): untouched
confirmTrashNotes: the question and its words unchanged; it is still
  asked first
the editor's undo stack and B113/B101: untouched; the snackbar's Undo
  is a Restore and never an editor Undo
_closeOnceGone, _leave, "Empty note discarded" (B120/B128/B154),
  _confirmDeleteForever and the trashed note's sheet: unchanged
a Trash or CloseNote that throws: B153's; this task adds no catch for
  it and no notice follows it
B140 (Delete before the first read): unchanged
mobile/lib/sync/**: untouched - the notice reaches the sync screen
  through the messenger, not through row_card
core/: no change; Restore and Trash answer what is needed
```

## Definition of done

```sh
cd mobile && fvm dart format --output=none --set-exit-if-changed .
cd mobile && fvm flutter analyze                    # no issues
cd mobile && fvm flutter test                       # all green
cd mobile && fvm flutter test test/notes/editor/note_editor_screen_test.dart
grep -n "Note moved to trash" mobile/lib/notes/editor/note_editor_screen.dart
                                                    # one line
grep -rn "Note moved to trash" mobile/lib/notes/list/   # nothing
grep -n "TRASH_NOTICE" mobile/tool/golden_path_check.py # constant + use
cairn arch check                                    # no error
# against a stack of one's own, emulator attached:
cd mobile && python3 tool/golden_path_check.py --server-url http://10.0.2.2:<port>
                                                    # passes, the
                                                    # undo step included
```

## Risks

```yaml
the snackbar times out before the golden path presses Undo:
  a uiautomator dump takes seconds and the notice about four; shows as
  a flaky "no Undo" failure. The Undo is tapped from the tree that saw
  the notice, not after a second wait
the list says something on return and replaces the notice:
  _pushAndDrainOnReturn says only when the route threw; a labels read
  owed on return says only on failure. A test on the real list cannot
  be written until T083 gives the list's fake a Note arm; the emulator
  step covers it
the note is trashed elsewhere between the question and the send:
  Trash answers Done, the notice shows, and Undo restores a note the
  other device trashed - the same as Keep offering Undo on its own
  trash; accepted
a sign-out pops every route while the Trash is out:
  the pop is not _trash's, so no notice lands on the connect screen
```
