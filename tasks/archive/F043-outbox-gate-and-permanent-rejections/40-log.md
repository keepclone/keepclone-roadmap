# Execution Log

## 2026-08-12 — agent — context read, one decision put to the user

Read `10-description.md`, `20-prompt.md`, `30-plan.md`, ADR-0028, ADR-0012's
"What a push guarantees", ADR-0024 §2/§5/§9, ADR-0026's rung table,
ADR-0027 §2, ADR-0029 §4, and both sides of the code the plan names.
Dependencies `B010` and `B003` are `done`, so the gate has both of the
checks it is meant to absorb.

**Found:** ADR-0028 names three reasons and says the catch never widens,
but ADR-0026's read-only rung also freezes a record's outbox ("show it; its
outbox is frozen"), and `F042` built that as a fourth cause inside
`SyncEngine._frozenRecords`. At the gate every withheld row carries a
reason, so that cause needed one.

**Decision (user):** add a fourth reason `needs-a-newer-writer` and record
a revision on ADR-0028 naming it, rather than folding it into
`frozen-by-inbound-hold` (whose release rule is the opposite one) or
leaving the ladder rung a silent filter.

**Next:** the server half first — validation into `SyncService.push`,
grouping by `recordId`, the `rejected` list — because it is additive and
lands green on its own.

## 2026-08-12 — agent — server half

Validation moved into `SyncService` (`SnapshotDto.fault()`), constants left
in `SyncDtos.kt` where their reasoning is, `@Valid` dropped from the push
endpoint with a KDoc saying why it is the one endpoint without it.

**Deviation from the plan, deliberately.** The plan's risk note asked for
"first-appearance order of groups and order within each". That reorders a
batch that interleaves records — `[A1, B1, A2]` would become `A1, A2, B1` —
and ADR-0012 states flatly that snapshots receive sequences *in the order
the request lists them*. So the batch is walked **once, in request order**,
and snapshots of refused records are stepped over. Same rejection
semantics, no reordering at all, and one fewer thing for the ADR to be
approximately true about. The order test interleaves a second record
between two versions of one record, which is the case that would catch it.

`rejected` names **every** snapshot of a refused record, not only the
faulty one: the client has to hold the whole chain, and a snapshot that is
fine on its own says so with `record_group_refused` and no `field`.

Backend suite green. `SyncApiTest` gained six cases; the two that asserted
400 now assert 200 with the refusal named. `smoke_test.py` gained a partial
rejection section, and its oversize check follows the new shape.

## 2026-08-12 — agent — client half

The gate is `SyncEngine._gate`, between pull and push. It reads the whole
outbox and answers per record; `_passGate` writes the reason and, for
`conflict` only, hands the branch to the domain — the hold is written
*before* the resolution and outside its transaction, so a resolution that
throws leaves a row that says why it stayed.

Two decisions worth naming:

- **`classifySyncFailure` is its own file**, asked by both the engine (hold
  or not) and the scheduler (report as what). The engine catching
  `ApiException` directly would have put the HTTP layer in the domain and
  duplicated the axis.
- **A permanent refusal that names no row holds the batch.** Against the
  server this task ships, that cannot happen; against an older one it is
  the only containment left, and it costs nothing unrecoverable because the
  content is in the domain tables.

**No migration**, matching `AppDatabase`'s "one version, deliberately" and
how `B003` added its table.

**Three existing tests failed and were right to.** Two fake servers
answered pushes with an empty `seq_by_client_change_id`, and the client now
deletes only what the ack names — so the fakes were teaching the tests a
contract the backend does not have, and they now echo a sequence per
snapshot. The third asserted `queuedSnapshots()` was non-empty for a note
frozen under a live editor; that row is now *held*, so the assertion says
so by name. `fvm flutter analyze` clean, 426 tests green, 8 skipped (they
need a live backend).
