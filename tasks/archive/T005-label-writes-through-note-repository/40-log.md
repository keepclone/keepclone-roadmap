# Execution Log

## 2026-08-11 — re-prepared against the code `T016` shipped

**Actor:** preparation agent (`task-prepare.md`).
**Action:** rewrote the description, prompt and plan against `lib/` as it
stands after `T016`; retitled the task; no source touched.
**Reasoning:** the task named `LabelRepository` and `NoteRepository`, and
after `T016` the funnel is `NoteService.touch` and the side door is split
across `LabelRepository` and `LabelService`. Every line number in Evidence
was stale.

### What changed in the task

- **Title**: `Route LabelRepository's note writes through NoteRepository` →
  `Route the labels domain's note writes through NoteService`. The directory
  slug is left alone, per `schema.yml`'s immutability rule.
- **The fix got smaller and more definite.** `NoteService.touch` already
  exists and is already public — `T016` made it so for `addLabel` and
  `removeLabel` — so this task is three pieces of wiring plus one test, not
  a design.
- **The side door is now in two places**, not one: the `notes` row write in
  `LabelRepository.stripFromNotes` and the `scheduleNote` in
  `LabelService._stripFromNotes`. Both are named.

### The finding that made the acceptance criteria sharper

The defect is that the labels path queues per `note_labels` row rather than
per note that changed. **That is only observable when a `note_labels` row
names a note with no `notes` row**, and `note_labels_table.dart` states as a
decision that there is no foreign key — so the state is constructible in a
test. Without that, the criterion "queues exactly the notes that changed"
would be met by a test that passes against the unfixed code, which is why
the prompt now says to write it first and watch it fail.

### Risks worth keeping

`_stripFromNotes`'s surrounding `_transactor.run` must stay, or a purge that
is one transaction today becomes N. And the per-note `DateTime.now()` must
not be "tidied" into one timestamp for the batch: the note funnel decides
that for every other write.

### Score

`ai_confidence` 3 → 4. The 3 was because the definition named the funnel
`T016` was going to introduce; that funnel now exists and is cited by line.
Held below 5 because the acceptance criteria were rewritten in this pass and
the missing-note case is argued from the schema rather than from a test that
exists yet.

### Next planned step

Execution, once `B004` and `T016` are both done.

## 2026-08-11 — execution started

**Actor:** execution agent (`task-execute.md`).
**Action:** verified both dependencies (`B004` and `T016` are `done`), read the
four files the plan names, set `status: ready → in-progress`.
**Reasoning:** the plan's premises had to be re-checked against `lib/` before
touching it, because the task was last prepared before `T015` landed.

### One naming drift the plan does not mention

The prompt and plan say `SnapshotQueue.scheduleNote`. That name is gone:
`T015`'s `RecordGateway` replaced it, and the labels path now calls
`_gateway.markDirty(RecordKind.note, subject: noteId)`
(`label_service.dart:231`). Same call, same defect, one layer up — so the
task is unchanged in substance and the plan needs no rewrite, only this note
so the next reader is not looking for a method that does not exist.
`markDirty(RecordKind.labels)` is what stays, as the plan says.

### Why the missing-note case is observable through the gateway too

`NoteRecordHandler.addressOf` returns the subject unchanged
(`note_record_handler.dart:33-40`), so a note's outbox `recordId` *is* its
note id and nothing checks that the row exists. Marking a ghost note dirty
therefore succeeds and queues, exactly as the description predicts.

### Next planned step

Write the failing test, watch it fail, then the three pieces of wiring.

## 2026-08-11 — the first failing test did not fail

**Actor:** execution agent (`task-execute.md`).
**Action:** wrote the missing-note test against `record_snapshots` as the plan
describes; it passed against the unfixed code. Rewrote it against
`scheduled_snapshots` and watched it go red.
**Reasoning:** the outbox is the wrong place to look. Queueing a note that
does not exist *does* happen — `markDirty` writes the promise — but the flush
that follows asks `NoteService.snapshot`, gets null for a note with no row,
writes no outbox row and deletes the promise again
(`snapshot_queue.dart:130-155`). So an outbox read after the flush looks
identical either way, and the test proved nothing. This is precisely the
"test that cannot fail" the plan's Risks section warns about, arrived at from
a direction the plan did not anticipate.

`scheduled_snapshots` is where the defect lives: it is the durable promise,
the row `resumeScheduled` would pick up at the next launch. The test builds
its own `SnapshotQueue` with a day-long debounce so the promise is still
there to be read; the shared one in `setUp` debounces to zero, which flushes
inside the test.

### Two smaller corrections

- **Record ids must look like v4 UUIDs.** `B005` shipped
  `requireRecordIdShape`, so `'gone'` as a note id throws out of `markDirty`
  before any assertion runs. Both new tests use real-shaped ids, as top-level
  consts, matching `test/sync/` and `test/notes/note_document_test.dart`.
- **`NotesModule` cannot build both services in its initializer list**, since
  a Dart initializer cannot read `this` and `LabelService` now needs
  `noteService`. `labelService` becomes `late final`, built in the
  constructor body next to the bindings that already work that way.

### The `trashedAt` test is green either way, deliberately

`purging a label leaves a trashed note as due as it was` passes before and
after. It is not a defect test: it is the acceptance criterion "`B004`'s rule
demonstrably applies to a label purge" written down, and what it guards is
the *route* — that a purge goes through the funnel, where trash state is
`trash`/`restore`'s and nothing else touches it. It would fail if a later
change made the funnel stamp `trashedAt` on an ordinary write.

### One thing left as it was, on purpose

`purge` is still **two** transactions: `_write` for the marker, then
`_stripFromNotes` for the deletions and every `touch`. The acceptance
criterion reads "one transaction … as they do today", and today is two, so
the second half is what was honoured — the change adds no transaction and
removes none. Making the whole purge atomic is a real improvement and a real
scope increase; it is written up as a follow-up in `50-result.md` rather than
taken here.

### Next planned step

`50-result.md`, then `status: review`.

## 2026-08-11 — execution finished

**Actor:** execution agent (`task-execute.md`).
**Action:** wrote `50-result.md`, ticked the plan's checklist and recorded
what the plan had to be corrected on, set `status: in-progress → review`.
**Reasoning:** every acceptance criterion is met, `fvm flutter analyze` is
clean and `fvm flutter test` is 334 passed / 8 skipped — the 8 are the
integration tests, which skip themselves with "no backend at
http://localhost:8080".

Also corrected the v1 milestone's task table, which still carried this
task's pre-`T016` title (`Route LabelRepository's note writes through
NoteRepository`). Nothing else outside this task directory was touched.

### For the reviewer

Two things are deliberate rather than overlooked, both argued above: the
missing-note test asserts on `scheduled_snapshots` rather than the outbox,
and `purge` is still two transactions. The second is a follow-up in
`50-result.md`, not a defect introduced here.

## 2026-08-11 — the purge became one transaction after all

**Actor:** execution agent (`task-execute.md`), at the user's instruction.
**Action:** wrapped `purge`'s two writes in `_transactor.run`, after a test
that fails against the split. Reopened from `review`; back to `review` now.
**Reasoning:** the follow-up above was raised and the user took the decision
— fix it here, since it looked like refactoring damage.

### It is not refactoring damage, and the history says something better

`purge` has called `_write` then `_stripFromNotes` as two statements since
`9ec428b` (2026-08-01), the commit that first made labels records. There
were no transactions at all then, so there was nothing to split. What
introduced the *split* was `f62202e` (2026-08-08, "keep an edit that
outlives its process"): it added a transaction to each of the two helpers,
because what it was fixing was the pairing of a write with its queue
promise. That boundary is right for every other caller — each makes one such
call — and `purge` is the only one that makes two, so it was the only
operation left straddling two transactions. The boundary landed on the
helper, and nobody asked which caller needed it on the operation.

So the user's read was right in substance: it arrived with a fix, not with
the feature. Written up in `frontend/doc/architecture.md`'s "things that bit
us" as the general shape — a transaction around each helper is not a
transaction around the operation.

### The test

`a purge that cannot finish leaves the label carried`, and it needs no fake.
`note_labels` has no foreign key and nothing normalises what goes into it,
so it can name a note whose id is not shaped like a record id — which `B005`'s
`requireRecordIdShape` refuses from inside `markDirty`. That is a real,
reachable failure in the middle of a purge.

Against the split it failed exactly as predicted: `Expected: is a
ActiveLabel / Actual: Instance of 'PurgedLabel'` — the marker committed while
the stripping rolled back, which is the half-state the wrap exists to stop.

### Scope kept

The `index()` read stays outside the transaction, matching `trash`,
`restore` and `NoteService.togglePinned`. Only the two writes moved inside.
`fvm flutter analyze` clean; `fvm flutter test` 335 passed / 8 skipped.

### Next planned step

Review.
