# Execution Prompt

Read `10-description.md`, `doc/adr/0028-outbox-gate.md` and ADR-0012's
"What a push guarantees" first; this prompt assumes all three.

## Backend

1. Move snapshot validation out of `List<@Valid SnapshotDto>` in
   `SyncDtos.kt` and into `SyncService.push`: validate each snapshot
   explicitly (record-id pattern, content ceiling), keeping the constants
   and their reasoning where they are.
2. Group `request.snapshots` by `recordId`, preserving first-appearance
   order and the order within each group. A group with any invalid
   snapshot is skipped whole; every other group is appended exactly as
   today.
3. `PushResponse` gains `rejected: [{clientChangeId, field, reason}]`.
   Status stays 200 — part of the request succeeded. `seqByClientChangeId`,
   `firstSeq` and `lastSeq` describe stored groups only.
4. Tests (the demanded ones first):
   - a batch of several records, one record's snapshots invalid → that
     record absent from the log and named in `rejected`, all others
     stored, a sibling's pull sees exactly the stored ones;
   - a rejected group keeps out even its snapshots that would validate
     alone;
   - a multi-snapshot batch gets sequences in request order;
   - a replay mixing stored and previously-rejected groups still
     allocates nothing new.

## Frontend

5. Outbox `status`: `queued` | `held(reason)` with reasons `conflict`,
   `rejectedPermanently`, `frozenByInboundHold`. `queuedSnapshots()`
   returns `queued` only. Folding `scheduled_snapshots` in as a third
   status is optional, per the ADR.
6. A gate step between pull and push: B010's fork check moves here, plus
   the inbound-hold check against B003's ledger.
7. Push result handling: hold the rows named in `rejected`;
   `forgetDelivered` takes only acknowledged rows.
8. `SyncScheduler._classify` gains the permanent axis; 426 maps to the
   update-required outcome (F044) and blames no row.
9. Supersede rule: when a newer row for the same record acks, delete that
   record's held rows. Retry re-assembles from the domain tables. Report
   detail: record id, kind, reason, error type — never the payload
   (ADR-0024 §9).
10. `resumeScheduled` catches per row, logs, continues.
11. Expose held depth and reasons as a read path for F001.

**Vocabulary.** Say "domain tables" for the client's own tables: a
snapshot is assembled *from* them, and there is no local change log — the
head of `## Sync` in `frontend/doc/architecture.md` states it, and `D010`
swept the outbox files this task edits. Step 9's "re-assembles from the
domain tables" is already the phrasing to match; keep "materialize" for
the inbound direction only.

Name tests after behavior. Run `fvm flutter analyze`, `fvm flutter test`,
and the backend suite.
