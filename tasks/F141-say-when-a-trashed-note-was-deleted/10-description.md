# Say in the note's more sheet when it was edited, or deleted

# Abstract

The old client headed a note's actions sheet with "Edited X ago", and a
trashed note's with "Deleted X ago". Mobile's more sheet has neither:
it lists its actions and says nothing about when the note last changed
or went to the trash.

# Context

```yaml
frontend/lib/notes/presentation/note_editor/widgets/note_actions_sheet.dart:
  :99-104   the live sheet's first child, titleMedium, above its
            actions: Text('Edited ${relativeTime(lastEditedAt, now)}')
  :71-84    showTrashedNoteActionsSheet: dates the trash stamp, not the
            last edit ("how long the note has been here")
  :132-138  the trashed sheet's first child, the same style:
            Text('Deleted ${relativeTime(trashedAt, now)}')
frontend/lib/core/util/relative_time.dart: one helper for all callers
frontend/.../trash/widgets/trashed_note_card.dart: no date on the card
mobile/lib/notes/editor/widgets/editor_bottom_bar.dart:
  :143-188  _openMoreSheet: live and trashed branches; no heading
mobile/lib/sync/sync_words.dart:
  :255-272  relativeTime(int millis, now): "just now", "N days ago"
mobile/lib/notes/list/trash_view.dart:118-121: the window is stated
            once for the trash, "not a countdown"
```

`Note.updatedAt` already crosses the bridge (Unix seconds, `None`
before the first edit) and nothing in `mobile/lib` reads it. `F139`
gives `Note` `trashed_at: Option<i64>`, also seconds
(`Standing.trashed_at`, ADR-0013). `F140` makes the editor read
*trashed* from the note and keeps the trashed sheet's two entries; it
draws no banner (its V3 is a snackbar at the flip), so the sheet is
where both lines go, as in the old client. This lands after both.

The editor slice may reach only `core`; `relativeTime` is `sync`'s.
The defaults for where it lives, the clock, the refresh, a never-edited
note, the cards and the window are in `30-plan.md` under "Open to veto".

# Goal

The more sheet says when its note was last edited, or, for a trashed
note, how long ago it was deleted, as the old client's did, in the same
words the sync screen uses for time.

# Acceptance Criteria

- A live note's more sheet is headed "Edited <relative time>" from the
  drawn note's `updatedAt`, and has no heading while it is `None`.
- A trashed note's more sheet is headed "Deleted <relative time>" from
  `trashedAt`, above Restore and Delete forever, and says no "Edited".
- Widget tests over `FakeCoreClient` with an injected clock, each red
  first: a note trashed two days and an hour before the clock shows
  "Deleted 2 days ago"; a live note updated three hours before shows
  "Edited 3 hours ago" and no "Deleted"; a trashed note's sheet shows
  no "Edited".
- Unit tests of the relative-time words at each boundary: under a
  minute and in the future "just now", then minutes, hours, days, with
  the singular at 1.
- One relative-time function in `mobile/lib`; `cairn arch check` clean
  with the editor reaching it through a named port.
- `fvm dart format`, `fvm flutter analyze`, `fvm flutter test` clean.

# Evidence

- The lines above at `628429a`; `F139`'s first criterion names the
  trashed line; `F140`'s plan, V3 and V6; `T042` on `updatedAt` unread
