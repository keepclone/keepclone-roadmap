# Lead from the sync screen to the copy of a note deleted elsewhere

# Abstract

When a note is deleted for good on another device while it is open here,
the editor closes, says so, and the notes list's banner leads to the
copy of what the person had written. If the note was opened from the
sync screen, the editor closes onto the sync screen, which has no such
banner: the person reads that the note was deleted and sees no way to
their copy. It is rare: the note must hold a picture not uploaded yet
or one refused as too large, be opened from the sync screen, and be
deleted elsewhere while open.

# Context

Found during `B119`'s execution, 2026-09-25 (its result's
"set_aside_card_editor_closes_onto_the_sync_screen"). Low: reaching it
needs a note holding a picture not uploaded yet or one refused as too
large, opened from the sync screen, written in, and purged on another
device while it is open.

## Where the editor is opened from, at e0c09c62

```yaml
mobile/lib/sync/widgets/row_card.dart:44-74 OpenNoteButton: pushes
  NoteEditorScreen over the sync screen with Navigator.push, handing
  it the presence because "a route pushed from the sync screen is not
  under SyncRunning"
mobile/lib/sync/widgets/set_aside_card.dart:225-243
  PicturesTooLargeCard: its action is OpenNoteButton (a held row has
  no Open note, only Retry)
mobile/lib/sync/widgets/pictures_owed_section.dart:49: the
  not-uploaded cards hand the same button on
```

## What a person sees today (B119 landed; read, not run)

```text
SD  editor opened from the sync screen, note purged elsewhere
  pass   -> NoteChanged(remote), NoticeRaised(DeletedElsewhere)
  editor -> gone: pops itself and anything above it
            (note_editor_screen.dart:270-284, _closeOnceGone)
  sync screen on top again; the root messenger shows
            "This note was deleted forever."
  sync screen: no banner (sync_screen.dart builds none)
  notes list, one back press away: CopyNoticeBanner, "Review"
            -> CopyReviewScreen. Nothing on the sync screen says so.
```

The editor learns no copy id and reaches nothing of `sync`
(`mobile/doc/slices/editor/editor.md`), as `B119` wanted.

Decided in preparation (2026-10-07, under the v2.1 lead; defaults
open to veto in `30-plan.md`):

- (a) The sync screen draws the copy banner the list draws,
  `CopyNoticeBanner`, at its top, whenever a notice stands - not only
  after this close. Its Review opens the copy review over the sync
  screen. Rejected: (b) closing an editor opened there to the list,
  which needs the editor or the button to learn why it closed and
  takes the person off the screen they were working through; (c) a
  sentence naming the list, which the editor cannot say truthfully
  since it does not know whether a copy was kept.
- The purged note's card leaves the sync screen with the next status:
  both lists are read from notes still on this device
  (`core/crates/keepclone-core/src/application/status.rs:107-114`).
  A tap on the card before then opens an editor that closes the same
  way (`B119`'s "a note gone before its first read"). Nothing to
  build here.
- `F153` owns the rest of the sync screen: the headline, the picture
  lines, Sync now's busy state and the list of notes missing a
  picture. A note opened from `F153`'s list is covered by the same
  banner without more work.
- Keep has no sync screen and no copy notice; nothing here is a Keep
  claim.

# Goal

A person whose note is purged while they are in it, having opened it
from the sync screen, is led to the kept copy as they would be from
the list.

# Acceptance Criteria

- An editor opened from the sync screen's "Open note" and closed by
  a purge with a `DeletedElsewhere` copy kept lands on a sync screen
  that shows the copy banner, and its Review opens the copy review.
- The sync screen shows the copy banner whenever a notice stands,
  and none when none does; Not now there hides it for this run, as
  on the list.
- The editor still reaches nothing of `sync`.
- `mobile/doc/architecture/sync.md` and
  `mobile/doc/slices/sync/sync.md` say the sync screen draws the copy
  banner and runs the review through the host's run.
- The mobile gate is clean: `fvm dart format .`,
  `fvm flutter analyze`, `fvm flutter test`, `cairn arch check`.

# Evidence

- Source: `B119`'s execution, 2026-09-25 (its `50-result.md`,
  Findings to file).
- `mobile/lib/sync/widgets/row_card.dart:44-74` (at e0c09c62)
- `mobile/lib/sync/widgets/set_aside_card.dart:225-243`
- `mobile/lib/sync/widgets/pictures_owed_section.dart:49`
- `mobile/lib/notes/editor/note_editor_screen.dart:270-284`
- `mobile/lib/sync/sync_screen.dart` (no banner)
- `B119`'s `10-description.md`, "Settled in preparation": the list's
  banner leads to the copy
- `ADR-0013` r4: the copy of an owed edit, and the person is told
