# B096 plan

## Open to veto

| Question | Default | Why | Alternative |
| --- | --- | --- | --- |
| Where the list's sentence goes | Close the colour sheet, then say it on the list as every run does | No change to what the list says or holds; the refused notes stay selected for a retry; the shape `B139` gave the editor's lock; settles `B057`'s colour edge | A line inside the sheet, as the label sheet does: keeps the comparison open, but the sheet must learn each answer, and the next swatch would act on the narrowed selection (`B057`'s edge stays) |
| What closes on the list | The colour sheet only | A run answers after the tap; by then the person may have opened something else | Every popup over the list (the editor's lock shape): could close a label sheet opened since |
| Editor: a note trashed elsewhere under an open sheet | Folded in: the trash flip closes the popups over the editor, as the lock does | Same sheet, same hidden sentence, same code path beside `B139`'s; the later taps are refused in silence | Keep this task list-only and file the editor case with `--milestone none` |
| A sentence when the sheet closes on a clean run | None; a clean run keeps the sheet open | Keep's sheet applies live and stays open | - |

## Analysis

```yaml
list (mobile/lib/notes/list/notes_list_screen.dart, at eeff67e3):
  552-561 _colourSelection: onChosen -> unawaited(_run(selection ids,
          setColour, done: 'coloured'))
  497-521 _run: pause, actOnEach, resume; on throw _say(_coreIsGone) and
          null; on a refusal _selection.holdOnly(refused) and _say(...)
  478-484 _say: ScaffoldMessenger.of(list context) - the list's
          Scaffold, below the modal sheet's route
editor (mobile/lib/notes/editor/note_editor_screen.dart):
  271-283 _followTheTrash: unfocus, close the strip, sayItWasMovedToTrash
  317-330 _followTheLock -> _closePopupsOverTheLock (339-348): popUntil
          the editor's route or the first non-popup (the viewer stays)
  825-831 _openColours
editor session (open_note_editor.dart 2205-2219 _changed): checks only
  `unreadable`; a trashed note's SetColour goes to the core, is refused
  NoteInTrash, and the read it leads to changes nothing
shared sheet (mobile/lib/notes/colour/note_colour_sheet.dart): reports
  each tap, never closes itself
```

The real core refuses `SetColour` on a trashed note with `NoteInTrash`
(`core/.../application.rs` `writes_into_the_note`) and on a note it no
longer holds with `NoSuchNote`; `AccountFull` never comes from a local
write. The fakes must refuse the same way.

## Implementation Strategy

1. List: a colour run that is not clean (`null`, or `!isClean`) closes
   the colour sheet it came from, then `_run`'s own sentence and
   `holdOnly` stand as they are. How the list reaches that sheet's route
   (a callback the sheet is handed, its route kept from the open, or
   the sheet's own pop) is the executor's; the editor's call keeps its
   behaviour.
2. Editor: `_followTheTrash` closes the popups over the editor before it
   says its sentence, through the same routine the lock uses (rename it
   if its name says "lock" only). The lock's own behaviour does not
   change.
3. Docs: `notes-list.md` ("The colour sheet and the label sheet are
   modal bottom sheets", ~556), `editor.md` (the trash flip, ~795, and
   the lock's popup paragraph, ~1030, if the routine is shared), the
   sheet's doc comment (`note_colour_sheet.dart:8`), and
   `doc/slices/colour/colour.md:16` if it states "stays open" without
   the exception.

Rejected: a `ScaffoldMessenger` inside the sheet (two places a list
sentence can land, and the list's undo snackbars would need choosing
between them).

## Files to Modify

```yaml
mobile/lib/notes/list/notes_list_screen.dart:   close the sheet on a refused run
mobile/lib/notes/colour/note_colour_sheet.dart: only if the close needs the sheet's help
mobile/lib/notes/editor/note_editor_screen.dart: the trash flip closes popups
mobile/test/notes/list/notes_list_selection_test.dart: the list's tests (its _Keep refuses as the core does)
mobile/test/notes/editor/note_editor_screen_test.dart: the editor's test (_trashElsewhere exists)
mobile/doc/architecture/notes-list.md, mobile/doc/architecture/editor.md
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Red tests, each claim able to fail on today's code:
   - list: a swatch refused for one of two selected notes leaves the
     sheet closed, "1 note could not be coloured. Try again." where a
     tap reaches it (`hitTestable`, as `B139`'s tests do), one note
     still selected;
   - list: a core that throws on the colour run closes the sheet and
     its sentence is where a tap reaches it;
   - list: the existing "each tap writes to every selected note and it
     stays open" still passes;
   - editor: with the colour sheet open, a trash from elsewhere leaves
     no swatch in the tree (`skipOffstage: false`), the trash sentence
     where a tap reaches it, and no `SetColour` sent after it;
   - editor: a trash flip with nothing over the editor closes nothing
     (the editor stays up).
3. The two changes, then the docs.
4. Definition of done.

## Boundaries

- Do not change `_run`'s sentences, its `holdOnly`, or `_runForTheSheet`
  (the label sheet's run).
- Do not change the lock (`_followTheLock`) or the gone close
  (`_closeOnceGone`) beyond sharing the popup routine; `B139`'s tests
  must pass unchanged.
- The picture viewer (a page) stays open on a trash flip, as on a lock.
- No core or message change: every refusal used already exists.
- `B057` is not executed here; its other two edges stay its own.
- Shared with other v2.1 work: `notes_list_screen.dart` and
  `notes_list_selection_test.dart` with `B057` (land `B096` first; its
  preparer drops or re-checks the colour edge), `note_editor_screen.dart`
  with `B207` (no milestone) and `B208` (no milestone).

## Definition of done

Product checks (`doc/toolbox.md`), from `mobile/`:

```bash
fvm dart format .
fvm flutter analyze
fvm flutter test
cairn arch check      # from the repository root
```

No device step is required: the widget tests drive the real screens
over fakes. The refusal needs a second device and a race, so it is not
a manual check either.

Assumptions about the tree at `eeff67e3`:

- `showNoteColourSheet` is called from exactly two places:
  `notes_list_screen.dart:552` and `note_editor_screen.dart:826`.
- `_followTheTrash` is the only listener that says the trash flip, and
  it closes no route today.
- `_Keep` in `notes_list_selection_test.dart` refuses a write with
  `refusing` / `refusingWith` and throws with `gone`.

## Risks

- A run that answers after the person closed the sheet and opened
  another popup: the close must not take that one. A test with the
  sheet already dismissed when the refusal lands shows it.
- Two quick swatches both refused: the sheet must be closed once, not
  the list's route popped by a second close.
- The sheet's closing animation: assert after `pumpAndSettle`.
