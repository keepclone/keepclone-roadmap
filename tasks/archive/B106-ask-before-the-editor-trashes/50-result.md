# Result: B106

## Commit

```text
fix(editor): ask before the more sheet's delete trashes a note

The editor's Delete trashed the note and left without asking, though
the old client asked (F049) and the list's batch trash already asks
with the account's window. It now asks the list's question, from the
same function, moved into the editor slice so the list reaches it over
the edge it already has. A window that cannot be read asks and sends
nothing; a note trashed elsewhere while it asks is not sent again.

Closes B106
```

## Summary

Default A of the plan: ask first. `_trash` in the editor reads
`TrashWindow`, asks `confirmTrashNotes(count: 1)`, and only on a yes
calls `trashIt()` and pops, as before. `trashIt`/`_leaving`, the F140
lock, Restore and the inline "Delete forever?" dialog are untouched.
The two defaults open to veto are in as planned: the dialog lives in
`editor/widgets/`, and a note trashed elsewhere while the question is
up keeps the editor open and locked with nothing sent.

## Changes

```yaml
mobile/lib/notes/editor/widgets/confirm_trash.dart:
  moved from list/widgets/, words and signature unchanged
mobile/lib/notes/editor/note_editor_screen.dart:
  _trash asks first; imports core_notes.dart (trashWindow) and the
  moved dialog
mobile/lib/notes/list/notes_list_screen.dart:  the import only
mobile/doc/slices/list/meta.yml:
  the editor edge's third via and a sentence of why
mobile/doc/architecture/editor.md:
  "The more sheet's Delete asks first" — what it asks, the three
  edge cases, and why this does not follow Keep
mobile/test/notes/editor/note_editor_screen_test.dart:
  the _Note fake answers TrashWindow (14 by default) and can refuse it;
  seven tests in "the more sheet's Delete asks first"
```

## Tests

- Seven new widget tests: asks with the core's window (30), Delete
  sends one `Trash` and leaves, Cancel and a tap outside send nothing
  and stay, a refused window asks and sends nothing and says the
  list's sentence, a note trashed elsewhere while asking sends nothing
  and stays locked, a trashed note's sheet still offers Restore and
  Delete forever without this question. The first six failed on the
  unchanged screen for the reasons they name (log); the last is a
  regression guard and passed before, as the plan said it might.
- The list's batch-trash tests are unchanged and green.
- Gate: format no change, analyze clean, `fvm flutter test` all
  green, `cairn arch check` the baseline's 10 core notices only, the
  old path gone, `confirmTrashNotes(` three hits.
- Not run on a device here (no emulator); walked on 2026-09-24, see
  Device check. Device steps, on a build with this change:
  1. Set the trash window in Settings to something other than 7. Open
     a note, More → Delete: "Delete note?" names that number.
  2. Cancel: the editor stays; back, and the note is still in the
     list. Again, tapping outside the dialog: the same.
  3. More → Delete → Delete: the editor closes and the note is in
     Trash.
  4. Open that note in Trash: More offers Restore and Delete forever,
     and neither asks "Delete note?".
  5. Select one note in the list, Delete: the same question, word for
     word.

## Documentation

`mobile/doc/architecture/editor.md` gained the section above; the
list's slice edge says why the question lives in the editor. The
list's own pages name no path of the dialog and were left alone.

## Follow-up

- No Undo after the editor trashes (the old client offered one) —
  already named out of scope in the task; not filed here.

## Device check

```yaml
date:    2026-09-24
by:      the lead's agent
build:   a debug build of main at e6a87a6, APK sha256
         1db3685b2b597c9f6f9ea8ba6c74050a45f133bfbd6bae0cb724d5acd3171cc8
device:  emulator-5554
frames:  {keepclone}/screenshots/checks-e6a87a6
```

- **Step 1: PASS.** More → Delete asks "Delete note?" with the window
  read: 7, then 30 after changing Settings.
  Frames: `B106-asks-first.png`, `B106-asks-with-30-days.png`.
- **Step 2: PASS.** Cancel and a tap outside both keep the editor
  open. Frame: `B106-outside-tap-stays.png`.
- **Step 3: PASS.** Delete closes the editor and the note goes to
  Trash. Frame: `B106-delete-leaves.png`.
- **Step 4: PASS.** A trashed note's More offers Restore and Delete
  forever, with no "Delete note?". Frame: `B106-trashed-more-sheet.png`.
- **Step 5: PASS.** A selection's Delete in the list asks the same
  words. Frame: `B106-list-same-question.png`.

The trash window was set back to 7 days afterwards.
