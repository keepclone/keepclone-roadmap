# Plan: B128 — say "Empty note discarded" at once

## Open to veto

| # | Chosen | Rejected | Why |
| --- | --- | --- | --- |
| V1 | The discard replaces the message on screen: `removeCurrentSnackBar()` then `showSnackBar(...)` on the messenger `_leave` already takes | `hideCurrentSnackBar()` (animates the old one out first) | `removeCurrentSnackBar` is what every other sentence in the editor and the list uses; one rule for all of them |
| V2 | A pick that leaves a new note empty, back pressed during it: the pick's refusal is said, and the discard replaces it at once | Keep the order queued (pick sentence for its 4 s, then the discard), by clearing the screen when back is pressed and queueing the discard | The Delete path already lets "Note moved to trash" replace the pick's sentence (`editor.md`, "Back waits for the pick the person made"); `B154`'s plan foresaw this order. The rejected shape would also clear any message on every back, discard or not. Cost: the person may not read "3 pictures are too large to attach." before it is replaced |
| V3 | Fold in `_openLabels`' failed-read sentence, which waits the same way, as `_say(unread)` | Leave it, or file it | Same file, same defect, a one-line fix with its own test (the fold-in rule). Without it the abstract's "every other message replaces" stays false |
| V4 | Inline the cascade in `_leave`; no new helper | A public `sayEmptyNoteDiscarded(messenger)` in `say_why_disabled.dart` | One call site; that file is for why an act did not happen, and a discard is not that |
| V5 | The new list test goes in `notes_list_new_note_test.dart`, group `a label the core will not put on`; the label-read test beside "a read that fails opens nothing and says so" in `note_editor_screen_test.dart` | A new test file | Both groups already set up the refusal each test needs |

## Analysis

```yaml
mobile, at 7a590648:
  lib/notes/editor/note_editor_screen.dart:
    _leave (267-290): takes messenger, navigator and route before it
      awaits (B154: a second back pops at once, and the discard is
      still said over whatever is underneath). On a discard it calls
      messenger.showSnackBar alone (276-280): the app's messenger
      queues it behind the snackbar already up
    _openLabels (593-618): a label read that fails answers a sentence,
      shown with ScaffoldMessenger.of(context).showSnackBar alone
      (611-613): queued the same way
    _say (574-579): checks mounted, removeCurrentSnackBar, then shows
  lib/notes/editor/note_pictures.dart:205-208, widgets/
    say_why_disabled.dart: every sentence there removes the current
    one first
  lib/notes/list/notes_list_screen.dart:
    _writeANewNote (388-416) -> _labelTheNewNote (421-429) says a
      refused AddLabel through _say before pushing the editor; that
      snackbar is current while the editor is open
```

The sequence today (SD):

```text
list            messenger              editor
 |-- say refusal -->| current: refusal
 |-- push ------------------------------>|
 |                  |<-- back: discard --| queued behind refusal
 |<-- pop ------------------------------ |
 |  (up to 4 s later) shows the discard
```

Tests that see the queue today:

```yaml
test/notes/editor/note_pictures_test.dart:
  1137-1153 "a new note with no words whose three pictures were all
    refused is discarded, and says so": asserts the pick's sentence,
    pumps 5 s, then asserts the discard
  1155-1180 "... back pressed twice mid-pick and every picture refused:
    the pick and the discard are both said": the same order
```

Both go red with the fix (V2). Every other "Empty note discarded"
assertion has nothing else on screen.

## Implementation Strategy

One rule: a sentence replaces the one on screen. `_leave` keeps its
captured messenger (B154's reason stands: the screen may be gone by
the time the discard is known) and cascades
`..removeCurrentSnackBar()` before `..showSnackBar(...)`.
`_openLabels` says its failed read through `_say`, which already checks
`mounted` and removes the current one; the `mounted` check before it
stays.

The two pick tests change to say what is now true: the discard is on
screen without waiting out the pick's sentence. Whether the pick's
sentence can still be seen for a frame before it is replaced is for the
executor to find; the test asserts what is seen, and its name stops
saying "both are said" if both are not on screen.

## Files to Modify

```yaml
mobile/lib/notes/editor/note_editor_screen.dart:
  _leave: the discard removes the current snackbar first; the doc
    comment says it replaces what is on screen
  _openLabels: the failed read goes through _say
mobile/test/notes/list/notes_list_new_note_test.dart: one test
mobile/test/notes/editor/note_editor_screen_test.dart: one test
mobile/test/notes/editor/note_pictures_test.dart: the two pick tests
  above, re-asserted and renamed where their name is no longer true
mobile/doc/architecture/editor.md:
  "A second back during that wait pops at once" (near 623-633): the
    discard replaces what is on screen
  "Back waits for the pick the person made", the bullet near 698-702:
    "followed by" becomes the discard replacing the pick's sentence,
    as the Delete bullet below it already says for the trash notice
```

## Task Checklist

1. Check the assumptions under Definition of done.
2. Write the list test; see it fail at the base.
3. Change `_leave`; see it pass.
4. Write the editor label-read test; see it fail; change `_openLabels`;
   see it pass.
5. Re-assert the two pick tests; see them fail at the base form of
   their new assertion, pass with the change.
6. Fix the two passages in `editor.md`. No history narration.
7. Run the product checks.

Claims the tests must prove:

- A refusal from labelling a note made in a label's view is on screen;
  back with nothing written shows "Empty note discarded" and no longer
  shows the refusal, with no time waited between.
- In the editor, with another sentence up, a failed label read shows
  its sentence and not the other one, with no time waited.
- A pick refused whole, back pressed during it: once the pick answers,
  "Empty note discarded" is on screen without waiting out the pick's
  sentence; the note is trashed once, and `CloseNote` sent once.

## Boundaries

- Do not touch `_run`, `_archiveSelection`, `_sendEach`, the label
  sheet host in `notes_list_screen.dart`, `trash_actions.dart`,
  `act_on_selection.dart`, `label_sheet_actions.dart` or
  `open_label_sheet.dart`: `T061` rewrites them. In `_openLabels` change
  only the failed-read branch (611-613); `T061` removes its
  `run: _sendEach` argument (605).
- Do not touch `notes_list_screen.dart` at all: its `_say` already
  replaces, and `B127` and `T061` are editing it.
- `_leave` keeps taking its messenger, navigator and route before it
  waits, and keeps popping only while its route is current (B154). Do
  not switch it to `_say`: `_say` returns once the screen is unmounted,
  and a second back unmounts it before the discard is known.
- Do not change when a note is discarded (`OpenNoteEditor.leave`,
  B120/B121), nor what any sentence says.
- No other screen's snackbar calls (auth, sync, settings, log): they
  are outside this editor and list, and outside the abstract.

## Definition of done

Product checks:

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

Assumptions about the tree, to check before the first edit:

- In `mobile/lib/notes/`, `showSnackBar` without a
  `removeCurrentSnackBar` before it occurs only in `_leave` and
  `_openLabels` of `note_editor_screen.dart`.
- The list's `_labelTheNewNote` still says its refusal before the
  editor is pushed, through `_say`.
- Only the two pick tests named above assert a sentence and then the
  discard in order.
- `T061` has not yet removed `run: _sendEach` from `_openLabels`; if it
  has, the failed-read branch is the same and the edit is unchanged.

## Risks

- `T061` lands first: `_openLabels` loses one argument line a few lines
  above this edit. Git merges the two hunks; a conflict, if any, is
  those lines only.
- A test of another file that saw the queue by chance (a sentence up,
  then a discard) goes red. It is then a test of the old order: fix it
  to the new one, and name it in the result.
- The pick's sentence is replaced within milliseconds on a phone, so a
  person who backs out of an empty note during a refused pick may not
  read why the pictures did not go on (V2).
