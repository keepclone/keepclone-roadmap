# Plan: B139

## Open to veto

| Question | Default | Why | Alternative |
| --- | --- | --- | --- |
| Who stops the sheets | The lock closes every popup route (sheet, dialog, menu) above the editor, then says its sentence | One place fixes both sheets and the hidden sentence; it is the gone close's shape (`_closeOnceGone`), already in the screen | Each sheet checks the lock: the label sheet's `run` refuses, the colour sheet's `onChosen` says the sentence. More code, and the sentence would still be under the sheet |
| The picture viewer | Stays up | A page, not a popup; a locked note's pictures are still opened to be looked at (editor.md), and the viewer drops Remove on a locked note by itself | Close it too, as the gone close does |
| A question open at the lock ("Delete note?", "Delete forever?", the checklist's hide question) | Closed with the rest, answered as Cancel | A question about a note that just locked is the same kind of thing as a sheet over it | Leave dialogs up and close only sheets |

## Analysis

- `_followTheLock` (`note_editor_screen.dart:286-304`) unfocuses,
  closes the strip and says the sentence once. It touches no route.
- `_closeOnceGone` (`:261-284`) is the pattern: take the navigator and
  the route, check `route.isActive`, `popUntil` back to the route.
- The colour sheet's pick is already not sent (`_changed` reads the
  lock); the label sheet writes over `widget.core` and is not stopped.
- Every caller of a popup already handles a pop it did not make:
  `confirmTrashNotes` and `askAboutCheckedItems` answer null or false,
  `_confirmDeleteForever` reads `going ?? false`, `openLabelSheet`
  answers null and `_reaskForTheToken` asks nothing on a locked note.

## Implementation Strategy

When the lock is said for the first time (the branch of
`_followTheLock` that calls `_sayItCannotBeRead`), first pop every
route above this editor's route **while the top one is a
`PopupRoute`**, and only while this route is active and not current;
then say the sentence. Stopping at the first route that is not a popup
keeps the picture viewer and never reaches below the editor.

Rejected: popping to the editor's route unconditionally (closes the
viewer); a flag per sheet (two mechanisms for one rule).

## Files to Modify

- `mobile/lib/notes/editor/note_editor_screen.dart` — `_followTheLock`
  and its doc comment.
- `mobile/lib/notes/editor/open_note_editor.dart` — only the comment
  on `_changed` that says a sheet left open over the lock still sends;
  the guard itself stays.
- `mobile/test/notes/editor/note_editor_screen_test.dart` — the colour
  test at `:296` becomes the new claim; new tests below.
- `mobile/doc/architecture/editor.md` — the lock's section, the
  paragraph from "A tap on the note or a greyed control says it again"
  to "and does not."

## Task Checklist

1. Check the assumptions below against the tree.
2. Write the tests; see each red at the base.
3. Change `_followTheLock`.
4. Rewrite the colour test at `:296` and the doc paragraph.
5. Run the product checks.

Claims the tests must prove (widget tests over the file's `_Note`
fake, whose reads are refused as the real core refuses them):

- Label sheet open, the lock lands (a read refused `Internal`): the
  sheet is gone, the lock's sentence is on screen, and no `AddLabel`
  or `RemoveLabel` is sent after the lock.
- Colour sheet open, the lock lands: the sheet is gone and the lock's
  sentence is visible; no `SetColour` is sent.
- The same with `NoAccount`: the sheet is gone and the signed-out
  sentence is said.
- Picture viewer open, the lock lands: the viewer is still up.
- A lock that lands with nothing open over the editor pops nothing
  (the editor stays, the screen beneath is untouched).

## Boundaries

- Do not touch `_closeOnceGone`, `_leave`, `_trash`,
  `_confirmDeleteForever` or `leave()`: B141 and B153 change the ways
  out.
- Keep `_changed`'s `if (unreadable)` guard: a tap in flight, and
  B159's sheet that opens after the lock, still rely on it.
- Do not change `openLabelSheet`, the label sheet, the colour sheet or
  the list's files (`B096` is the list's).
- No core or message change. No new dependency.
- Shared files: `note_editor_screen.dart` and `editor.md` with B153
  (other functions and paragraphs). No landing order is needed; this
  task can land before or after B141 and B153.

## Definition of done

Product checks, from `doc/toolbox.md`:

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

No device step: the lock cannot be brought about on a phone on demand,
and the widget tests drive the real screen.

Assumptions about the tree at 688e613c:

- `_followTheLock` is the only place the lock is first said.
- Every sheet and dialog the editor opens is a `PopupRoute`
  (`showModalBottomSheet`, `showDialog`, `PopupMenuButton`); the
  picture viewer is a `MaterialPageRoute`.
- No test other than `:296` pins a sheet staying up over the lock.

## Risks

- A label sheet opened in the moment between its own read
  (`LabelsCarried`) and a lock landing opens after the pop and stays.
  That window is one round trip; it is not handled here. A test that
  shows it is not asked for.
- A popup route above the editor that is not the editor's (none today)
  would be closed too.
