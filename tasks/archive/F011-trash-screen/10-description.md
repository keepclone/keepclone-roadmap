# Trash screen with restore and delete forever

# Abstract

Deleted notes are invisible until they purge

# Context

The drawer's Trash tile is a disabled placeholder. `F007` wired the
editor's delete, so notes reach the trash and leave the list — but nothing
shows them, restores them, or gets rid of them early, and
`NoteRepository.watchTrash()` has no reader.

Deleting forever is not only a screen: today a purge has exactly one
trigger, a client observing the retention window elapsed
(`ADR-0013`). A user asking for a note to go now is a second one.

# Goal

A Trash screen of its own, pushed from the drawer over `watchTrash()`: the
trashed notes, a banner saying how long the trash keeps them, restore,
delete forever, and empty trash. Deleting forever purges now rather than at
the end of the window, and that second trigger is recorded as a revision to
`ADR-0013`.

# Acceptance Criteria

- The drawer's Trash tile opens a Trash screen listing the trashed notes.
- A banner reads how long notes are kept, taking the number from the
  account's trash window setting rather than hard-coding seven days. It can
  be dismissed, and staying dismissed is this device's preference, not the
  account's.
- The app bar's overflow offers **Empty trash**, behind one confirmation.
- Restoring a note puts it back in the notes list.
- Deleting a note forever purges it: `DELETE /sync/records/{id}` goes out on
  the next flush, and every other device drops the note on its next pull.
  Taken offline, the purge is owed rather than lost.
- A note opened from the trash opens read-only, with its bottom bar disabled
  except the more button, which offers restore and delete forever.
- Tapping the title or the body of a trashed note says `Notes in Trash
  cannot be edited.` with a Restore action.
- `ADR-0013` records that a purge now has two triggers.

**No per-note countdown.** An earlier draft of this task asked for "how
long each has left" on every note. Keep does not do that — it states the
rule once, in a banner — and a per-note stamp would need a "time left"
formatter and a per-note deadline nobody reads. The banner replaced it.

# Evidence

- `app_drawer.dart:92-97` — the disabled Trash tile
- `note_repository.dart:44-50` — `watchTrash()`, with no reader
- `note_record_handler.dart:137` — `purgeable()`, the only purge trigger
- `sync_engine.dart:863-870` — `_purgeFinishedRecords`
- ADR-0013
