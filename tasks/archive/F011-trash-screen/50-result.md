# Result

## Commit

```text
feat(notes): give the trash a screen, and a way out of it

The drawer's Trash tile was a disabled placeholder and watchTrash() had
no reader, so a deleted note was simply gone from view. It now opens a
screen of its own: the trashed notes, a banner stating the account's
retention window, restore, delete forever, and empty trash.

Deleting forever is a second trigger for a purge that already existed.
The tap writes a device-local request row and withdraws what the note
still owed the account; NoteService.trashedPastWindow unions those ids
with the ones whose window elapsed, and sync issues the same
DELETE /sync/records/{id} on its next flush without learning which
reason it was. Taken offline, the purge is owed rather than lost.

A trashed note opens in the ordinary editor, read-only, learning that
from Note.trashedAt rather than a flag — so a note restored underneath
an open editor becomes editable on its own.

Revises ADR-0013.
```

## Summary

`F011` in full: the Trash screen, its banner, restore, delete forever and
empty trash; the editor's trash mode; and the second purge trigger the ADR
now records. All five decisions the plan carried were implemented as written.

The one design point the plan left open — whether the tap notice could keep
the editor's selection — went the way it preferred: a `Listener` sits outside
the gesture arena, so the caret, selection and scrolling all still work and
the note still says why it will not take an edit.

## Changes

**New**

- `notes/data/note_purge_requests_table.dart` — a ledger of purges waiting to
  be asked for. A table rather than a column on `notes`, because
  `NoteRepository.replace` writes the whole row from an arriving snapshot and
  would silently clear a column.
- `notes/presentation/trash/` — `trash_screen.dart`, `trash_cubit.dart`,
  `trash_state.dart`, and `widgets/` holding the banner, the card and the two
  confirmations.

**Changed**

- `database/app_database.dart` — registers the table. Nothing was added to
  `clearAccountData`: it already iterates `allTables`.
- `notes/data/note_repository.dart` — writes, reads and drops purge requests;
  excludes requested notes from `watchTrash()` with a subquery, so one watched
  query still covers both tables; maps `trashedAt` in `_toNote`.
- `notes/domain/note.dart` — `trashedAt`.
- `notes/domain/note_service.dart` — `deleteForever`, `emptyTrash`, both
  withdrawing queued rows; `trashedPastWindow` unions the two reasons a note
  may be dropped.
- `notes/presentation/note_editor/` — the screen's trash mode, the bar's
  `TrashActions`, and the sheet's own two entries.
- `notes/presentation/notes_list/widgets/app_drawer.dart` — the tile pushes
  the screen, as Settings does.
- `settings/data/device_preferences.dart`, `core/database/key_value_table.dart`
  — the dismissed-banner flag. Deliberately **not** device-scoped: unlike the
  theme it does not survive signing out, because the banner states the
  account's window and the next account has its own.

## Tests

`fvm flutter analyze` clean. `fvm flutter test`: **808 passed, none
skipped**, 28 of them new (the rest is what `main` brought).

- `test/notes/trash_screen_test.dart` (13) — the drawer route, the empty
  state, a note arriving while the screen is open, the banner's number and
  its dismissal (durable, and queueing nothing for the account), restore,
  delete forever with and without confirming, empty trash behind its
  confirmation and disabled on an empty trash, and the read-only open.
- `test/notes/note_editor_screen_test.dart` (7) — read-only from the row and
  editable again when restored underneath, the bar disabled but for the more
  button, the sheet's two entries and nothing else, both actions popping, the
  tap notice and its Restore, and a live note reporting no tap at all.
- `test/notes/note_service_test.dart` (7) — purgeable ahead of the window,
  out of the trash at once, queued rows withdrawn, empty trash, asking twice,
  expired-and-requested counted once, and the request dropped on `forget`.
- `test/integration/live_backend_sync_test.dart` (1) — a note deleted forever
  on one device is dropped by the other, both on the shipped seven-day window
  so nothing is due by time. **Run against a real backend, not skipped**: all
  11 tests in that file passed against `localhost:8080`.

**That file also carries a one-line fix for a defect the rebase exposed.**
`B011`'s `test/flutter_test_config.dart` initialises the widget-test binding
for every file in the suite, and the binding installs an `HttpOverrides`
answering 400 to everything — so every integration test silently skipped
itself against a healthy backend. `HttpOverrides.global = null` at the top of
that file's `main` restores it, with the reasoning recorded there and in
`frontend/doc/architecture.md`. Details and the probe in `40-log.md`.

## Documentation

- `doc/adr/0013-deletion-via-tombstone-and-purge.md` — a dated revision
  recording the second trigger, in the wording settled with the user, plus its
  new consequence: a note can now leave a sibling's trash before that
  sibling's timer runs out. Header date corrected to the latest revision. No
  other ADR states the window is the only trigger, so none needed editing.
- `frontend/doc/architecture.md` — a new section, "The trash is a screen of
  its own"; the new table in the persistence table; the purge split now
  naming both halves; the delete paragraph pointing at where a note goes; and
  "what's not here" no longer claiming there is no trash screen.
- A "things that bit us" entry: in a widget test, await drift futures, never
  drift streams. Awaiting a stream's first emission deadlocks against the fake
  clock with no timeout and no stack.

## Follow-up

None blocking. Three things a reviewer may want to weigh in on:

- **Single-note delete forever is confirmed**, which the acceptance criteria
  require only for empty trash. Added for Keep parity and for the label
  trash's precedent; one call site each if it should go.
- **The tap notice's Restore leaves the user in the editor**, while the more
  sheet's pops. Argued in `40-log.md`; they are different intents.
- `test/notes/editor_bottom_bar_test.dart` and
  `notes_list_screen.dart` fail `dart format` on `main` and were left
  untouched rather than folded into this diff.

And one finding for `B011`, which is itself in review:

- **`readWatched(tester, stream)` does not work**, and `architecture.md` now
  recommends it. This task was its first caller and it timed out at 30
  seconds; probed down to a bare in-memory database, `runAsync` delivers a
  drift *future* and hangs on a drift *stream*, because the emission waits on
  the fake clock that `runAsync` steps outside of rather than turns. Not
  fixed here — nothing depends on it — but it will hang whoever takes the
  documentation at its word. `40-log.md` has the probes.
