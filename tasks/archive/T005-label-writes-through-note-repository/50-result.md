# Commit

```text
refactor(frontend): purge a label through the note funnel

Purging a label strips its id from every note carrying it, and that write
went around the note domain: the labels repository stamped `updatedAt` on
the note rows itself and the labels service marked each of them dirty. It
was the last write in the client that skipped the funnel, and it had
already drifted from it — the funnel queues a note only when a row actually
changed, while the labels path queued once per `note_labels` row it found.
`note_labels` carries no foreign key, deliberately, so one of those rows can
name a note that no longer exists, and the account was then promised a
record with nothing to assemble.

The labels repository now only deletes its own rows and reports the notes
they named; the labels service hands each one to `NoteService.touch`. Every
rule about a note write is decided once, in the note domain — including
B004's, which is why a label purge cannot postpone a trashed note's purge.

A purge also becomes one transaction. Its two halves each opened one of
their own, which is enough for either alone and left the operation with no
boundary: a process ending between them left the label reading as gone and
every note still carrying an id that resolved only to a marker.

Implements T005. ADR-0022.
```

# Summary

`LabelService` takes `NoteService` and reaches notes through it. Nothing in
the labels domain writes a `notes` row or marks a note record dirty any
more; `markDirty(RecordKind.labels)`, which is the labels domain's own
record, stays where it was.

The defect this closes is narrow and was invisible in the normal case: the
labels path queued one note per `note_labels` row it deleted, rather than
per note that actually changed. `NoteService.touch` goes through
`NoteRepository.update`, which reports whether a row was there to change, so
a row naming a note that no longer exists now queues nothing.

A purge is also now **one** transaction rather than two. It was raised as a
follow-up and taken here on the user's decision; the second entry below says
what it was and where it came from.

**335 passed / 8 skipped**, against 332 / 8 before — the same 332, plus the
three added here. `fvm flutter analyze` is clean. No wire change, no schema
change, and the payloads a purge pushes are byte-for-byte what they were.

# Changes

**`frontend/lib/notes/data/label_repository.dart`**

`stripFromNotes` deletes the `note_labels` rows and returns the notes those
rows named. The per-note `notes` update is gone. Its doc comment says what
the returned set now means: notes to offer the funnel, not notes already
updated — and warns that one of them may not exist.

**`frontend/lib/notes/domain/label_service.dart`**

Takes `NoteService` as `notes:`. `_stripFromNotes` calls `_notes.touch(id)`
in place of `_gateway.markDirty(RecordKind.note, subject: id)`. The
surrounding `_transactor.run` stays: `touch` opens its own transaction,
which nests inside it, so a purge is not N transactions.

`purge` now wraps both of its writes — the `purged` marker and the stripping
— in one `_transactor.run`, which the two nest inside. **This was not
introduced by any refactor.** `purge` has been two statements since
`9ec428b`, the commit that made labels records, and there were no
transactions in this file at all then. What split it was `f62202e`, "keep an
edit that outlives its process": it put a transaction on each helper,
because what it was fixing was the pairing of a write with its queue
promise. That boundary is correct for every other caller, since each makes
one such call. `purge` is the only one that makes two, and was left
straddling.

The `index()` read stays outside, matching `trash`, `restore` and
`NoteService.togglePinned`.

**`frontend/lib/notes/notes_module.dart`**

`labelService` is built in the constructor body rather than the initializer
list, because it now needs `noteService` and a Dart initializer cannot read
`this`. It is `late final`, like `_unbind` beside it. The comment there says
why the order is what it is and that the dependency runs one way.

**`frontend/test/support/test_services.dart`**

Passes `notes` into `LabelService`, keeping the harness identical to the
app's wiring.

# Tests

**`frontend/test/notes/label_service_test.dart`** — three cases, beside the
three purge tests already there.

- **`purging queues nothing for a note that is not there`** — the defect.
  Written first and watched fail. A `note_labels` row naming a note with no
  `notes` row, then a purge; nothing may be promised for that note.

  It asserts on `scheduled_snapshots`, not on the outbox, and that is
  load-bearing: a flush of a missing note assembles nothing, writes no
  outbox row and deletes the promise, so an outbox read after the flush is
  identical either way. The first version of this test did exactly that and
  passed against the unfixed code. The test therefore builds its own
  `SnapshotQueue` with a day-long debounce, so the promise is still there to
  read.

- **`purging a label leaves a trashed note as due as it was`** — B004's rule
  reaching a purge. Green before and after by construction, and that is the
  point: it is a route test, not a defect test. It would fail if the funnel
  ever started touching `trashedAt` on an ordinary write.

- **`a purge that cannot finish leaves the label carried`** — the transaction
  boundary, and it needs no fake. `note_labels` has no foreign key and
  nothing normalises what goes into it, so it can name a note whose id is not
  shaped like a record id, which `B005`'s `requireRecordIdShape` refuses from
  inside `markDirty` — a real failure, reachable, in the middle of a purge.
  Against the two-transaction version it failed with `Expected: is a
  ActiveLabel / Actual: Instance of 'PurgedLabel'`: the marker committed
  while the stripping rolled back.

That the *nesting* works is `test/core/transactor_test.dart`'s *a nested run
joins the transaction already open*, and `NoteService.addLabel` has relied on
it in production since `T016`.

# Documentation

**`frontend/doc/architecture.md`**, service layer — a paragraph on the one
cross-service dependency in the client: which way it runs, why a purge goes
through `NoteService.touch`, and what open-coding it cost. The two comments
in the code that named `T005` as unfinished business are gone, replaced by
what the code now guarantees.

**`frontend/doc/architecture.md`**, "a few things that bit us" — a bullet on
the transaction boundary, because the general shape outlives this bug: a
transaction around each helper is not a transaction around the operation, it
reads as covered, and the boundary belongs where the invariant is.

**`doc/roadmap/milestones/v1-make-it-usable/description.md`** — the task
table still carried this task's pre-`T016` title.

No ADR changes. ADR-0022 says a *repository* is not reached from outside its
feature; `LabelService` and `NoteService` are two services of the same
module, and one calling the other through its public API is what that
decision describes rather than an exception to it.

# Follow-up

- **No second instance of the split, checked rather than assumed.** Every
  `Transactor.run` in `lib/` was enumerated and every caller that makes two
  transaction-opening calls in a row read. `purge` was the only one.
  `LabelService.applyRemote` looks like a second — `writeAll`, then a `merge`
  per duplicate name, each opening its own — but it is only ever reached
  through `RecordGateway.receive`, which wraps a whole apply in one
  transaction, so it nests. `AuthService` does not take a `Transactor` at
  all: it owns the session and the keyring, not a table.
- **`LabelRepository.stripFromNotes` reads before it deletes** to learn which
  notes it touched. Drift has `writeReturning`/`goAndReturn`, which would
  make it one statement. Untouched here: it is unrelated to the funnel and
  the read is indexed by label.
