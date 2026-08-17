# Result

## Commit

```
refactor(frontend): apply a remote note through the note funnel
```

## Summary

A note record arriving from another device is now applied by
`NoteRepository.applyRemote(noteId, snapshot)`, the same class every local
edit goes through, and `SyncRepository` dispatches to it exactly as it
already dispatched labels, devices and settings to theirs. The knowledge of
what a note *is* — its columns, its label set, its document — lives in one
file again. Adding a field to a note used to mean editing two files that do
not import each other; it now means editing one.

Nothing about the wire, the schema or the sync loop changed. The behaviour
is identical: the same rows are written, in the same transaction, and the
outbox is still not touched.

## Changes

**`notes/data/note_repository.dart`**

- `applyRemote(String noteId, NoteSnapshot snapshot)` — the whole-note
  overwrite, moved verbatim in effect from `SyncRepository._applyNote` and
  documented for what it is: the one write in this class that deliberately
  does not queue, because a device that queued what it received would push
  it straight back and never settle.
- The body split into `_replaceLabels` and `_replaceDocument`, so the two
  rules that were buried in it now sit on the code they govern — labels are
  replaced wholesale rather than diffed, and a snapshot with no document
  leaves the local row alone (a note nobody opened is not a note whose
  content was emptied).
- The class comment names `applyRemote` as the single exception to "every
  method here queues", so the funnel claim stays true instead of quietly
  acquiring a hole.

**`sync/data/sync_repository.dart`**

- Takes a `NoteRepository` and delegates; `_applyNote` is gone, and with it
  the last drift statement in `sync/` that knows a note's columns.
- `dart:convert` dropped — the sync layer no longer encodes a document.
- The class comment said applying "writes materialized rows" here. It now
  says each kind is handed to the repository that owns it, and that what
  those methods have in common is that none re-enters `SnapshotQueue`.

**Composition** — `main.dart` and four test fixtures
(`test/support/test_harness.dart`, `test/app_test.dart`,
`test/sync/sync_engine_test.dart`, `test/sync/sync_module_test.dart`,
`test/integration/live_backend_sync_test.dart`) pass the repository they
already had.

### Deliberately not moved

Two things in `SyncRepository` still name note tables, and both were left:

- **`_forget`** — the tombstone and purge path. Its note-row deletes are
  inseparable from the queue-row delete beside them: a push still waiting
  to go out for a deleted note resurrects it on arrival. A
  `NoteRepository.forget` that could not touch `sync`'s tables would be a
  half-delete waiting to be misused, and the defect this task exists to fix
  does not apply to it — deleting whole rows needs no knowledge of which
  columns a note has.
- **`notesPastTrashRetention`** — a read, and `B004` rewrites it onto
  `trashedAt`.

## Tests

`fvm flutter analyze`: no issues. `fvm flutter test`: **290 passed, 8
skipped** — the skips are `test/integration/live_backend_sync_test.dart`,
which self-skips with no backend at `localhost:8080`.

New, in `test/notes/note_repository_test.dart`:

- **a remote note applies without queueing anything** — the criterion the
  task asks for, asserted against both `record_snapshots` and
  `scheduled_snapshots`, since the queue buffers into the second before it
  writes the first.
- **a remote note overwrites the local one wholesale** — a locally edited,
  locally labelled note takes the remote title and the remote label set,
  which is what proves labels are replaced rather than merged.
- **a remote note carries its document with it.**

The existing sync tests are unchanged and still pass; they were the
contract for this move and they exercise it end to end through
`SyncEngine.flush`.

## Documentation

`frontend/doc/architecture.md` — the intake paragraph said applying a
pulled record goes through `SyncRepository` "not the repositories", which
was already only half true and is now false. It describes the funnel: the
kind is read off the payload and handed to the feature that owns it, so a
record lands through the same code the UI writes through. The remainder
that `ADR-0023` still asks for — the registry, and the labels rule inside
`_applySettings` — is named as unbuilt.

`doc/adr/0024-unapplicable-records-are-quarantined.md` — cites
`_applyNote` as its example of an already-transactional apply; renamed to
`NoteRepository.applyRemote`. The claim is unchanged.

`doc/adr/0023-records-route-to-their-domain.md` — a revision records that
every kind now reaches its own domain's repository, and that the decision
stays **unbuilt** because the inversion it asks for has not happened: the
dispatch is still a `switch` in `SyncRepository`, id adoption still occurs
on the way past it, and the labels/settings divergence rule is still in
`_applySettings`.

## Follow-up

- **`ADR-0023` is still unbuilt, and `T015` carries the rest.** This task
  removed the half of "what is wrong today" that was about applies; the
  registry, handler-owned id adoption and moving the labels republish rule
  out of settings are `T015`'s, which already names this task as its
  precursor. Its evidence line numbers were updated to the moved code.
- **`_forget` and `notesPastTrashRetention`**, as above. `B004` will meet
  the second one.
- **`T005`** gets smaller: `LabelRepository._stripFromNotes` is now the
  only remaining side door around the note funnel.
