# Execution Log

## 2026-08-12 — agent — read the ground

Read `00-meta.yml`, `10-description.md`, `20-prompt.md`, `30-plan.md`,
ADR-0027, ADR-0028, ADR-0024, ADR-0030, both architecture docs, and the
code on both sides: `sync_engine.dart`, `sync_repository.dart`,
`snapshot_queue.dart`, `record_gateway.dart`, `record_handler.dart`,
`record_payload.dart`, `sync_transport.dart`, the four record handlers,
`note_service.dart`, `note_repository.dart`, `note_snapshot.dart`, and
backend `SyncService.kt`, `SnapshotsRepository.kt`, `dto/SyncDtos.kt`.

Dependencies verified: T004 and T015 are `done`. F043 (the outbox gate seam)
is not built, so the check goes inline in the push path as the prompt
allows.

### Three decisions the ADR left to the task

**1. Where head tracking lives.** The prompt said to extend
`trackServerVersion` and its table "rather than inventing a sibling".
Extending `pending_snapshot_purges` was tried on paper and rejected: it has
a row per *superseded* version and exists only for the two kinds with no
history requirement, while a head is one row per record for every kind.
Merging them needs a `kind` column, a filter in `purgeableSeqs`, and a
pruning rule to stop note heads accumulating one row per version forever.
A `record_heads` table is smaller in every direction. Recorded in
`frontend/doc/architecture.md` beside the table it is not.

**2. Where the parent is stamped.** Assembly is deferred, so the payload
becomes JSON inside `SnapshotQueue.flush`. `RecordAssembler` now returns the
map rather than an encoded string, and the queue adds `parent_change_id`
before encoding — causality is sync's bookkeeping and no domain's business.
The value is also mirrored onto the outbox row, for the reason `kind` is: the
gate asks a question about the row, and re-opening a note-sized payload to
read one field is waste.

**3. What a chain does.** This is the one the ADR did not cover, and it
would have been a live bug.

### The chain

ADR-0027 §2: a queued row is a fork iff its parent is neither an own queued
change id nor the record's head. A device that edited offline leaves a chain
of rows for one record — row2 follows row1, row3 follows row2 — so **only
row1 is a fork by that rule**. Rows 2 and 3 are linear and would be released.
They would then push the local branch onto the account's record, which is
precisely the blind overwrite this task exists to remove.

Three options considered:

- *Drop only the forked row.* Broken as above.
- *Re-address the branch to the copy* (what ADR-0030 §4 said). Broken
  differently: those payloads carry the note's own title and no
  `forkedFrom`, so the copy's newest synced version would reach siblings as
  an unmarked note while this device's tables held a marked one. Rewriting
  them to fix that is the content rewrite the paragraph claimed to avoid.
- **Resolve per record.** The whole branch leaves the outbox together and
  the domain is handed its *newest* payload — the text the user actually
  last had. Intermediate versions are dropped: never delivered, so nobody's
  history, and ADR-0027 §4 already starts the copy's history at the fork.

Chosen the third. Recorded as a revision on ADR-0027 (it refines §2's rule)
and as a correction to ADR-0030 §4 (its mechanism was wrong, and this is
what found it).

### Other things worth writing down

- **`resolveFork` is abstract on `RecordHandler`**, no default, for the
  reason `fetchedWhen` is: a fork costs each kind something different, and a
  kind added later that inherited somebody else's answer would lose content
  on a path nobody looks at.
- **The resolution and the drop are one transaction.** A process ending
  between them either loses a branch nothing took over, or leaves a copy
  behind *and* pushes the branch.
- **The inbound anomaly only fires for a version that moves the head
  forward.** Without that test, bootstrap trips it every time: `records:fetch`
  applies the newest version, the cursor scan then delivers the same version
  again, and its parent is by definition not the head it just became.
- **Record ids are v4 UUIDs and the funnel enforces it.** The existing engine
  tests insert outbox rows directly with ids like `note-1`; the new ones
  drive `NoteService`, so they needed real UUIDs.

**Next:** implement, then tests on both sides.

## 2026-08-12 — agent — built and verified

Backend: `client_change_id` on both read paths, through a shared row mapper
and a shared DTO mapper so the two answers cannot drift apart. Two API tests
and one smoke-test check.

Frontend: `record_heads`, `parent_change_id` on the outbox row and in the
envelope, `ForkOutcome`, `RecordHandler.resolveFork` with four
implementations, `SyncEngine._released` and its helpers, `NoteService.keepBoth`
with `ForkOrigin` on the note row and in the payload, and a non-modal
notice on the notes list with an "Open copy" action.

Six new engine tests: the D1/D2 scenario end to end, the copy's shape as a
root with `forkedFrom`, chained offline edits not forking, a label set
rebuilt rather than pushed, settings proceeding, and the inbound anomaly
being applied *and* reported.

- `fvm flutter analyze` — clean.
- `fvm flutter test` — 352 passed, 8 skipped (the live-backend integration
  tests skip themselves with no server on :8080).
- `./gradlew test` — BUILD SUCCESSFUL.

**Status:** `ready` → `in-progress` → `review`.
