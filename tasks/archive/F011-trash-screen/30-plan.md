# Analysis

Dependencies `B004` (trashedAt and retention) and `F007` (the editor's
delete) are both `done`, so notes reach the trash and nothing reads it.

## What exists

`NoteRepository.watchTrash()` and `NoteService.watchTrash()`, unread.
`NoteService.restore()`, unread. The purge runs
`SyncEngine._purgeFinishedRecords` → `RecordGateway.purgeableRecords()` →
`NoteRecordHandler.purgeable()` → `NoteRepository.trashedPastWindow()` →
`DELETE /sync/records/{id}` → `_forget`. `LabelsScreen`'s `_DeletedLabels`
is the house precedent for restore / delete-forever with a confirmation.
`DevicePreferences` over `KeyValueEntries` is the precedent for a flag that
describes the installation and not the account.

`AppDatabase.schemaVersion` is deliberately 1 with no migration chain, so a
new table is an entry in `@DriftDatabase(tables:)` and nothing else. It must
be cleared in `clearAccountData()`, being account data.

## Decisions taken with the user

All five were put to the user during preparation and answered. **None of
them is open.**

1. **A dedicated `TrashScreen`**, not a `NotesView`. Once the trash has its
   own app bar, no FAB, its own card actions and its own tap, all it shares
   with `NotesListScreen` is one `GridView` and an empty state.
2. **One banner, not a per-note countdown.** Keep states the rule once.
3. **Empty trash is in scope**, in the app bar's overflow, behind one
   confirmation.
4. **A trashed note opens read-only** in the existing editor, bottom bar
   disabled except the more button, which offers restore and delete forever.
   Tapping the title or body says `Notes in Trash cannot be edited.` with a
   Restore action.
5. **ADR-0013 gets a revision.** Wording below.

## Where trashedAt has to reach

`Note` has no `trashedAt`, so nothing above the repository can tell a
trashed note from a live one. Add the field and map it in
`NoteRepository._toNote`. Preferred over passing a `trashed: true` flag into
`NoteEditorScreen`: the editor already watches the row, so the field keeps
it right when the note is trashed or restored underneath it, and a flag
would be a claim the database could disagree with.

## Delete forever, and why the request is local

The purge already converges: it writes a tombstone, and every device drops
the note on its next pull. That is unchanged here — what "delete forever"
adds is a second reason to run it.

The **request** is device-local, living only between the tap and the next
flush. It is not pushed, because the alternative is a snapshot of a note
whose content says to destroy it, and it buys nothing: a device too offline
to issue the `DELETE` is too offline to push anything.

**A table, not a column on `notes`.** `NoteRepository.replace()` writes the
whole row from a snapshot with `insertOnConflictUpdate`, so a remote version
arriving for a requested note would silently clear a column and lose the
request. A table of its own is immune to that, and it mirrors
`PendingSnapshotPurges` — a ledger of deletes waiting to be asked for. It
belongs to the notes domain, not to sync: *what this domain is finished
with* is exactly what sync must not know
(`doc/adr/0023-records-route-to-their-domain.md`).

Writing a request must also `withdraw` the note's queued rows, or a pending
snapshot could push a version of a note being deleted.

# Implementation Strategy

Bottom up: the purge request, then the domain, then the screen, then the
editor's trash mode, then the docs.

# Files to Modify

**New**

- `notes/data/note_purge_requests_table.dart` — `recordId` as primary key.
- `notes/presentation/trash/trash_screen.dart`, `trash_cubit.dart`,
  `widgets/trash_banner.dart`, `widgets/trashed_note_card.dart`.
- `test/notes/trash_screen_test.dart`.

**Changed**

- `database/app_database.dart` — register the table; clear it in
  `clearAccountData()`.
- `notes/data/note_repository.dart` — write/read/drop purge requests; union
  them into `trashedPastWindow()`; exclude them from `watchTrash()`; map
  `trashedAt` in `_toNote`; drop the request in `forget()`.
- `notes/domain/note.dart` — `trashedAt`.
- `notes/domain/note_service.dart` — `deleteForever(noteId)`,
  `emptyTrash()`; both withdraw queued rows.
- `notes/presentation/notes_list/widgets/app_drawer.dart` — the tile pushes
  `TrashScreen`; add `onShowTrash` or push directly as Settings does.
- `notes/presentation/note_editor/note_editor_screen.dart` — trash mode.
- `notes/presentation/note_editor/widgets/editor_bottom_bar.dart` and
  `widgets/note_actions_sheet.dart` — the trash's own two entries.
- `settings/data/device_preferences.dart` — the dismissed-banner flag.
- `test/notes/note_service_test.dart`, `test/notes/note_editor_screen_test.dart`,
  `test/integration/live_backend_sync_test.dart`.
- `doc/adr/0013-deletion-via-tombstone-and-purge.md`,
  `frontend/doc/architecture.md`.

# The ADR-0013 revision

Settled with the user; write it as a new dated entry under `## Revisions`.

> **A purge got a second trigger (F011).** The trash screen's "delete
> forever" purges now rather than at the end of the window. It is the same
> act — `DELETE /sync/records/{id}`, the same tombstone, and every device
> drops the note on its next pull — so what the user asked for is as shared
> as a purge has always been.
>
> What is device-local is only the request, in the gap between the tap and
> the next flush. It is not pushed: the alternative is a snapshot of a note
> whose content says to destroy it, and it buys nothing, since a device too
> offline to issue the `DELETE` is too offline to push anything.
>
> New, and the reason this is written down: a note can now leave a sibling's
> trash before its timer runs out. The gap between purged and still-listed
> used to be bounded by the window; it is now bounded by when that sibling
> next pulls.

# Task Checklist

- [ ] `NotePurgeRequests` table, registered and cleared with account data.
- [ ] `NoteRepository`: requests written, read into `trashedPastWindow()`,
      excluded from `watchTrash()`, dropped in `forget()`; `trashedAt` on
      `Note` and mapped in `_toNote`.
- [ ] `NoteService.deleteForever` / `emptyTrash`, withdrawing queued rows.
- [ ] `TrashScreen`: app bar with `Empty trash` behind a confirmation, the
      grid, the empty state; drawer tile enabled.
- [ ] The banner, reading `SettingsService.current.trashWindow`, dismissible
      into `DevicePreferences`.
- [ ] Editor trash mode: read-only, bottom bar disabled but for the more
      button, restore / delete forever, the tap snackbar with its Restore
      action, and a pop after either action.
- [ ] Tests: screen, banner and dismissal, empty trash, editor trash mode,
      purge-ahead-of-window, and a live-backend case for delete forever.
- [ ] ADR-0013 revision and `frontend/doc/architecture.md`.
- [ ] `build_runner`, `fvm flutter analyze`, `fvm flutter test`.

# Risks

- **The tap snackbar fights the editor's own gestures.** A read-only
  `AppFlowyEditor` is still selectable, and a translucent `GestureDetector`
  over it competes in the gesture arena. Prefer keeping selection; if it
  cannot be made to work cleanly, absorb the pointer and keep the snackbar —
  the trash is a holding pen, and being told why the note will not take an
  edit is worth more there than selecting its text. Record which way it went
  in `40-log.md`.
- **Empty trash issues one `DELETE` per note.**
  `SyncEngine._purgeFinishedRecords` loops and forgets after each success,
  so a partial failure leaves the rest requested and retried on the next
  flush. Correct as it stands — do not batch it into one call without a
  server change.
- **A requested note is invisible but present.** It is out of
  `watchTrash()`, out of `watchNotes()` (it is still trashed), and its row
  survives until the purge lands. Anything counting notes has to expect that.
