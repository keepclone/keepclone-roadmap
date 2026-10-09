# Log: D031

## Preparation, 2026-10-10

- Read at 9436ff80. The task's line numbers (from 0607bb0f and
  845a04b4) had drifted; `10-description.md` now cites main.
- `editor.md` already says a locked note stays selectable for the read
  and write locks (943, 1011); only the trash section is silent. The
  differences page links the page with no anchor.
- Prepared under a lead: seven defaults are open to veto at the top of
  `30-plan.md`. The criterion on the test now names a person's gesture
  and the checklist row, since the three fields are built in three
  files.

## Execution, 2026-10-10

Under a lead: branch `doc/D031-trashed-note-text-stays-selectable`,
cut from 9436ff80 as the lead's brief says, not from `main`'s tip. The
lead runs the status commands and commits the store.

Assumptions, checked at 9436ff80:

- No file under `mobile/lib/` sets `enableInteractiveSelection`: held
  (grep over `mobile/lib/` finds none).
- The three field files are the only text fields a trashed note shows:
  held. The other `TextField`s under `mobile/lib/` are in the label
  sheet, the label rows and the auth screens.
- No existing test selects text on a locked note: held. The one Copy in
  `note_editor_screen_test.dart` is the "could not be placed"
  snackbar's, on a live note.
- `editor.md`'s trash section at 755-816, silent on selection: held.

- The test went into a file of its own,
  `note_editor_trash_selection_test.dart`, with a small fake core like
  `note_editor_copy_notice_test.dart`'s, rather than into the
  2400-line screen test, whose `_Note` fake has no checklist.
- The long press is aimed at a character inside a word through the
  field's `RenderEditable`, not at the field's centre: the body field
  is wider than its text, and a press past the text's end would pick
  whatever word Flutter takes nearest.
- Mutation: `enableInteractiveSelection: !readOnly` on each field.
  With all three mutated, all three tests fail at `tap(find.text
  ('Copy'))` (no toolbar). With one field mutated at a time, only that
  field's test fails, so each pins its own file. The typing half was
  checked too: the body's `readOnly: false` fails the body test at
  `hasAnyClients` (`Expected: false, Actual: <true>`). Every mutation
  reverted; `git status` shows only the new test under `mobile/`.
- `differences-from-keep.md`: the heading's "frozen" became "locked"
  as well as the body's, since the plan's fold-in is about the word and
  no file links the old heading's anchor (grep). ADR-0024 still says
  "a frozen note" for a quarantined one; it is a record and out of
  this task's lines, left alone.
- Gate clean (format, analyze, 2138 tests, `cairn arch check`).
  Committed as 9ad8bd1b, the branch tip.
