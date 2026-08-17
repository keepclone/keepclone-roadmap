# Execution Log

## 2026-08-13 — agent — context read, plan refined

Checked both dependencies before starting: `B004` (trashedAt and retention)
and `F003` (editor bottom action bar) are both `done`.

Read the deletion path end to end rather than trusting the task's evidence
lines. Everything below the UI exists and is tested: `NoteService.trash`
and `restore` stamp the row and queue an ordinary snapshot,
`trashedPastWindow` runs the window, `SyncEngine._purgeFinishedRecords`
issues `DELETE /sync/records/{id}` and forgets the record locally, and
`NoteRepository.watchNotes` already excludes trashed notes. So "remove the
note from the list" needs nothing in the list layer — the drift stream does
it.

Two things the plan did not say, now written into `30-plan.md`:

**The call does not belong in the bar.** `EditorBottomBar` takes facts and
callbacks on purpose so it can be driven without a database behind it, and
trashing needs a service, a route to pop and a messenger. It gains an
`onDelete` callback; `NoteEditorScreen` owns the act.

**Delete has to obey read-only.** Trashing queues the same snapshot a pin
does, so on a note this device may not write it would put a row behind the
gate and make read-only a lie
(`doc/adr/0024-unapplicable-records-are-quarantined.md`). Until now
`readOnly` disabled the labels entry alone, since every other entry was a
placeholder that wrote nothing. Delete is the first one that writes, so
which entries write becomes a property of `NoteAction` rather than a name
the sheet keeps a list of.

Next: implement, then the widget tests, then the live-backend test.

## 2026-08-13 — agent — implemented; widget tests green

Wired as planned: `NoteAction.writes`, `EditorBottomBar.onDelete`, and
`NoteEditorScreen._trashNote` doing the trash, the pop and the notice.

`_trashNote` reads the navigator and the messenger *before* awaiting the
write, because both are found through a context whose route is about to be
popped. The messenger is the app's root one, so the notice outlives the pop
and lands over the list.

**Failed attempt, worth recording.** The first version of the screen tests
asserted the list through `watchTrash().first` and
`watchNotes(...).first`. Those are drift streams, and awaiting one inside a
widget test hangs under `FakeAsync` — the query's cleanup timer only fires
when the fake clock is elapsed by a `pump`. Nine tests failed, including
ones this task never touched, because the pending guarded call took the
rest of the file down with it. `note_service_test.dart` gets away with the
same lines because it is a plain VM test.

Rewritten to drive the real boundary instead: the group opens the note from
`NotesListScreen` the way the app does, and asserts on the card leaving and
on `NoteSnapshot.trashedAt`. Better than what it replaced — half of what
delete does is leave the note out of the list, and now that half is
actually under test.

`fvm flutter analyze` clean. `fvm flutter test`: 762 passed, 10 skipped —
the skips are `test/integration/live_backend_sync_test.dart`, which skips
itself with no server up.

Next: bring up `backend/docker compose` and run the live-backend file.

## 2026-08-13 — agent — the whole path verified against a real server

Brought the backend up with `docker compose up --build -d` and ran
`test/integration/live_backend_sync_test.dart` against `localhost:8080`:
**10 tests, all passed, none skipped** — so the new one really ran rather
than skipping itself.

The new test, `a trashed note is purged once its window has run out`, is
the first time trashing, retention and `DELETE /sync/records/{id}` have run
together outside unit tests. Device D trashes with a window of -2 seconds,
which makes the purge due immediately; its next flush pushes the trashed
snapshot *and* purges in the same pass, the account is left holding only a
tombstone for that id, and device B's flush drops the note.

The -2 seconds rather than zero is not arbitrary and is already why the
neighbouring test picks it: `trashed_at` is stored to the second, so a note
trashed in the same second as the check is not yet *strictly* older than a
window of none.

Task done: status → `review`.
