# Analysis

The smallest remaining task in `E07`, and the last of the funnel work:
`T004` put every remote apply behind a domain, `T016` put a service in front
of every write, and this is the one write left that goes around both.

It must follow `B004`, so the `trashedAt` stamp exists to inherit rather than
being something this task has to remember later. `T016` is the other
dependency and is what makes the change three lines of wiring: the funnel it
routes to is already public and already tested.

The risk is not the change but the test. The defect — queueing per
`note_labels` row rather than per note that changed — is invisible while
every row names a note that exists, which is the normal case. A test written
after the fix would pass against the current code too.

# Implementation Strategy

1. The failing test first, in `test/notes/label_service_test.dart` beside
   the three purge tests already there. A `note_labels` row for a
   non-existent note, a purge, and an outbox with nothing for it. Watch it
   fail.
2. `LabelRepository.stripFromNotes` loses its `notes` update and keeps
   returning the touched ids.
3. `LabelService` takes `NoteService`, calls `touch` per id inside the
   existing `_transactor.run`, and drops `scheduleNote`.
4. `NotesModule` passes `noteService` into `LabelService`.
5. Confirm `B004`'s stamp reaches a purge.

# Files to Modify

- `frontend/lib/notes/data/label_repository.dart` — `stripFromNotes` stops
  writing `notes`.
- `frontend/lib/notes/domain/label_service.dart` — takes `NoteService`,
  `_stripFromNotes` calls `touch`, `scheduleNote` goes.
- `frontend/lib/notes/notes_module.dart` — construction order and the new
  argument.
- `frontend/test/notes/label_service_test.dart` — the new case.
- `frontend/test/support/test_services.dart` — only if the constructor
  change reaches it; it builds `NoteService` before `LabelService` already.

# Task Checklist

- [x] A test that fails against today's code: a purge queues nothing for a
      `note_labels` row whose note does not exist.
- [x] `LabelRepository.stripFromNotes` writes no `notes` row.
- [x] `LabelService` holds `NoteService` and calls `touch`; no note record is
      marked dirty anywhere in the labels domain.
- [x] The purge is one transaction — and now genuinely is. It was two, from
      before this task; see `40-log.md`.
- [x] `B004`'s `trashedAt` stamp reaches a label purge.
- [x] `fvm flutter analyze` clean, `fvm flutter test` green.

# What the plan had to be corrected on

- **`scheduleNote` is not what the labels domain calls any more.** `T015`
  replaced `SnapshotQueue.scheduleNote` with
  `RecordGateway.markDirty(RecordKind.note, subject: …)`. Same call, same
  defect; the plan's step 3 applies unchanged to the new name.
- **The outbox cannot see the defect.** The plan assumed a queued ghost note
  shows up in `record_snapshots`. It does not: the flush asks the assembler,
  `NoteService.snapshot` returns null for a note with no row, and the queue
  then writes no outbox row and deletes the promise. What the defect *is
  observable in* is `scheduled_snapshots` — the durable promise `markDirty`
  writes — so the test reads that, and needs a debounce long enough that no
  flush tidies it away first. The first version of the test passed against
  the unfixed code, which is exactly the failure the Risks section names.
- **`NotesModule` cannot build both services in its initializer list.** A
  Dart initializer cannot read `this`, so `labelService` becomes `late final`
  and is built in the constructor body, matching `_unbind` beside it.

# Risks

- **A test that cannot fail.** The whole value of the task is the
  `if (changed)` guard, and it only shows on a row whose note is missing.
  Write the test before the fix and watch it go red, or the acceptance
  criterion is met on paper only.
- **Losing the single transaction.** `_stripFromNotes` currently wraps the
  repository call and the queueing together. `NoteService.touch` opens its
  own transaction, which nests — but only if the outer `_transactor.run`
  stays. Remove it and a purge becomes N transactions.
- **`updatedAt` moves from one clock read to N.** Today
  `stripFromNotes` stamps each note inside its own loop; afterwards each
  `touch` does. Both are `DateTime.now()` per note, so nothing changes — but
  do not "tidy" it into one timestamp for the batch, because the note funnel
  is what decides that for every other write too.
- **Scope pull towards `T015`.** The labels handler that `T015` introduces
  will want to own addressing; this task is only about the note write and
  must not start moving records.
