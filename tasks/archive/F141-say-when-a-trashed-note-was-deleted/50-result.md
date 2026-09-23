# Result — F141

## Commit

`340f469` on `review/F141` (on eeb7e5d, after F135 and F142), after
review and a rebase from fb439ec on 76ed6dd; the executor's
was 1e52721 on `feat/F141-edited-or-deleted-heading-in-the-more-sheet`.

```text
feat(editor): say in the more sheet when the note was edited, or deleted

The old client headed its actions sheet "Edited X ago", and a trashed
note's "Deleted X ago"; mobile's more sheet said neither, though the
note carries both stamps. The sheet now heads its branch with the one
it has something to say about, in the sync screen's words: the
relative-time function moves out of sync_words into a file of its own,
which the editor reaches as a second port on its existing sync edge.
A note never edited has no heading rather than "just now".

The stamps are read from the core when the sheet opens: a keystroke
re-reads nothing, so the note last drawn would date a note just typed
into by its previous edit.

Closes F141
```

## Summary

- The more sheet's first line is "Edited <relative time>" on a live
  note (`Note.updatedAt`) or "Deleted <relative time>" on a trashed one
  (`Note.trashedAt`), titleMedium as the old sheet; at most one, none
  while the branch's stamp is null (never edited, or not read yet).
- Worked out when the sheet opens, against an optional clock on
  `NoteEditorScreen` (`now`, as `SyncRunning`'s); not redrawn while up.
- The stamps are read from the core as the sheet opens
  (`OpenNoteEditor.readAgain`), not off the last note drawn, which a
  keystroke does not refresh (review fix; `40-log.md`).
- `relativeTime` and `_plural` moved unchanged to
  `mobile/lib/sync/relative_time.dart`; the sync sentences are the same.

## Changes

- `mobile/lib/sync/relative_time.dart`: the one relative-time function.
- `mobile/lib/sync/sync_words.dart`: imports it; nothing else changed.
- `mobile/lib/notes/editor/widgets/editor_bottom_bar.dart`: takes
  `readStamps` (the two stamps, seconds, read as More is tapped) and
  `now`; `_heading` picks the stamp by `trashed`; `_SheetHeading` draws
  it.
- `mobile/lib/notes/editor/note_editor_screen.dart`: the optional
  clock; `_readStamps` over `OpenNoteEditor.readAgain`, falling back on
  the last drawn note when the core refuses.
- `mobile/lib/notes/editor/open_note_editor.dart`: `readAgain`, a read
  that draws nothing.
- `mobile/doc/slices/editor/meta.yml`: `relative_time.dart` added to the
  `sync` edge's `via`, with its reason.

## Tests

- `test/sync/relative_time_test.dart`: 59 s and a future instant "just
  now"; 60 s, 59 min, 60 min, 24 h, 2 days, singular at one.
- `test/notes/editor/note_editor_screen_test.dart`, group "the more sheet
  says when the note last moved": deleted 2 days ago (trashed 2 d 1 h);
  edited 3 hours ago with no "Deleted" (3 h 5 min); a trashed note says
  no "Edited"; a never-edited note has no heading; a note trashed
  elsewhere while open says "Deleted"; a note typed into since it
  opened was edited just now (review). Clock at 2031, far from real now.
- `note_fixture.dart`: `updatedAt` on `noteSaying` / `noteOfLines`.
- Each seen red — four by absence, the rest by mutation; the table is in
  `40-log.md`.
- Gate: `fvm dart format .` 0 changed; `fvm flutter analyze` no issues;
  `fvm flutter test` all passed; `cairn arch check` no errors (the 10
  standing core notices); `grep -rn "String relativeTime" mobile/lib`
  one line, `relative_time.dart`.

## Documentation

- `mobile/doc/architecture/editor.md`: new section "The more sheet says
  when the note last moved".
- `mobile/doc/slices/editor/editor.md`: the second port on `sync`.
- `mobile/doc/slices/sync/sync.md`: `relative_time.dart` in the layout.
- Left alone: `sync_words_test.dart` (passes unchanged), the cards and
  the trash view (V6).

## Follow-up

- With F135, `editor` and `sync` reach each other. `cairn arch check`
  permits it and the schema has no acyclicity rule; whether the registry
  wants one is the lead's call, not this task's.
- T042 (convert the core's i64 stamps once) now has a second reader:
  the bar's `seconds * 1000`.
