# Say in the trashed note's sheet how long ago it was deleted

# Abstract

The old client headed a trashed note's actions sheet with "Deleted X
ago". Mobile's more sheet on a trashed note lists Restore and Delete
forever and says nothing about when the note went to the trash.

# Context

```yaml
frontend/.../note_editor/widgets/note_actions_sheet.dart:
  :73-82    the trashed sheet dates the trash stamp, not the last edit
  :133-137  Text('Deleted ${relativeTime(trashedAt, DateTime.now())}')
mobile/lib/notes/editor/widgets/editor_bottom_bar.dart:
  :143-165  _openMoreSheet: readOnly -> Restore, Delete forever; no line
mobile/lib/sync/sync_words.dart:
  :255-272  relativeTime(int millis, now): "just now", "N days ago"
```

`F139` (ready) gives `Note` `trashed_at: Option<i64>` in **seconds**
and names this use. `F140` derives read-only from the same field and
touches the same sheet, so this lands after it.

Open: `relativeTime` takes millis and lives in the `sync` slice — reuse
it across slices (`mobile/doc/slices/`) or give notes its own? Does the
trash screen's card say it too? The old client said it only in the
sheet, and this task keeps to the sheet unless the answer is yes.

# Goal

The more sheet on a trashed note says how long ago it was deleted, as
the old client's did.

# Acceptance Criteria

- The more sheet on a trashed note is headed "Deleted <relative time>"
  from the open note's `trashedAt`; a live note's sheet is unchanged.
- A widget test over `FakeCoreClient` with a fixed clock, red first: a
  note trashed three days before now shows "Deleted 3 days ago".
- `fvm dart format`, `fvm flutter analyze`, `fvm flutter test` clean.

# Evidence

- The lines above at `8b8dcf1`; `F139`'s first criterion names it
