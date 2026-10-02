# Lead from the sync screen to the copy of a note deleted elsewhere

# Abstract

When a note is deleted for good on another device while it is open here,
the editor closes, says so, and the notes list's banner leads to the
copy of what the person had written. If the note was opened from the
sync screen, the editor closes onto the sync screen, which has no such
banner: the person reads that the note was deleted and sees no way to
their copy. It is rare: the note must be held back or owe a picture, be
opened from the sync screen, and be deleted elsewhere while open.

# Context

Found during `B119`'s execution, 2026-09-25 (its result's
"set_aside_card_editor_closes_onto_the_sync_screen"). Low: reaching it
needs a note set aside or owing a picture, opened from the sync
screen, and purged on another device while it is open.

## Where the editor is opened from, at f39b230

```yaml
mobile/lib/sync/widgets/row_card.dart:44-73 OpenNoteButton: pushes
  NoteEditorScreen over the sync screen, handing it the presence
  because "a route pushed from the sync screen is not under
  SyncRunning"
mobile/lib/sync/widgets/set_aside_card.dart:234-242: the set-aside
  card's action is OpenNoteButton
mobile/lib/sync/widgets/pictures_owed_section.dart:40: B107's
  owed-pictures cards hand the same button on
```

## What B119 does

`B119` (in review) closes the editor's route and every route above
it, says "This note was deleted forever." over what is underneath,
and relies on the list's `SyncBanners` (raised by `SyncRunning` on
`NoticeRaised`, `DeletedElsewhere`) to lead to the copy's review. The
editor learns no copy id and reaches nothing of `sync`
(`mobile/doc/slices/editor/editor.md`). The sync screen has no banner
for the notice, so from there the copy is reached only by going back
to the list — which nothing says.

## Open questions

- (a) the sync screen draws the same copy banner the list does;
  (b) an editor opened from the sync screen closes to the list;
  (c) the sentence says where the copy is. (a) keeps the editor
  ignorant of sync, which `B119` wanted.
- Whether the purged note's card on the sync screen also disappears
  at once, or the person can open it again and meet the same close.

# Goal

A person whose note is purged while they are in it, having opened it
from the sync screen, is led to the kept copy as they would be from
the list.

# Acceptance Criteria

- With `B119` landed, a widget test pushes the editor from the sync
  screen's "Open note", purges the note with a `DeletedElsewhere`
  notice raised, and asserts the chosen way to the copy is on screen.
- The editor still reaches nothing of `sync`.
- The mobile gate is clean.

# Evidence

- Source: `B119`'s execution, 2026-09-25 (its `50-result.md`,
  Findings to file).
- `mobile/lib/sync/widgets/row_card.dart:44-73` (at f39b230)
- `mobile/lib/sync/widgets/set_aside_card.dart:234-242`
- `mobile/lib/sync/widgets/pictures_owed_section.dart:40`
- `B119`'s `10-description.md`, "Settled in preparation": the list's
  banner leads to the copy
- `ADR-0013` r4: the copy of an owed edit, and the person is told
