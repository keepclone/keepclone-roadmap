# Stop a pending import from looking like a settled one

# Abstract

`merge_edit` reads only `applied` from the import outcome and never the
`pending` flag. Once B143 lands, the column this task was written
against (`sync_records.pending_import`) is gone and a waiting import
lives in B143's `sync_waiting` table, which holds pulled rows only.
What remains: whether a local edit's import can come back pending at
all, and if it can, where its waiting part goes, since nothing B143
builds takes a local edit, and a checkpoint or a compaction must not
claim it.

# Context

**Re-scoped 2026-09-26, after B143's preparation.** B143 (ready)
drops `sync_records.pending_import` in migration 0006 and keeps a
pulled row whose import answers pending in `sync_waiting` (its seq,
record id, change id, kind and sealed envelope) beside the document,
never in it; the row is imported again whenever a row of its record
applies, and the seal's `frozen` and compaction read the waiting table
instead of the column. B143's plan leaves `merge_edit` and the kept
copy alone ("the local path is B050's") and its D2 says this task is
re-scoped after it. So this task waits for B143 and is argued against
its table.

The original finding, which still stands for the local path:

```yaml
core/crates/keepclone-document/src/document.rs:66-76
  ImportOutcome { applied, pending } - two independent booleans
core/crates/keepclone-document/src/loro/document.rs:593-609
  both can be true on a batch that partly applies and partly waits
core/crates/keepclone-sync/src/engine.rs:913-956
  merge_edit: if !document.import(&edit)?.applied { return Ok(false) }
  - .pending is never read
core/crates/keepclone-sync/src/engine.rs:146-201
  KeptDocument holds record_id, stored and document - no pending
```

(Line numbers at the time of filing; B143 moves the remote path's
side.)

Before B143 the column kept a waiting record out of compaction and
forced a delta rather than a checkpoint, and the local path never wrote
it. After B143 the local path has nothing to write into: `sync_waiting`
is keyed by a pulled row's seq, and a local edit has none. So if a
local edit's import can come back pending, its waiting part is held
only in the kept Loro document in memory, the row's export does not
carry it, and a checkpoint sealed from that document claims a state
that lacks it.

Whether that can happen is the open fact. A local edit is exported from
this device's own document, so its predecessors should be present in
the kept copy it is merged into; the cases to rule in or out are a kept
copy older than the row it stands for (B117's invalidation, the fork
reset, a pull between the edit's export and its merge once F151 parks
the pass), and a batch that spans a fork.

`B136` is the same line from the other side: when the import applies
nothing, the early return also drops the kept copy. Keeping the copy is
safe only when nothing is left pending, which is the fact this task
establishes. `T024` introduced the kept copy and noted the flag was not
carried with it.

## Open questions

- Can a local edit's import come back `pending` against the kept copy?
  A test that produces one decides it; failing that, the argument for
  why not, written where `merge_edit` is documented.
- If it can: does a local edit's waiting part go into B143's
  `sync_waiting` (which then needs a key other than seq), into a table
  or column of its own, or is the edit refused and re-derived from the
  stored row? This is a design fork for preparation, with the
  maintainer.

# Goal

A record whose document holds a local edit that has not fully applied
is neither checkpointed nor compacted, or it is established that a
local edit cannot leave one, and `merge_edit` no longer ignores the
flag either way.

# Acceptance Criteria

- Either a test produces a local edit whose import comes back pending
  and asserts that the record is not compacted and its next push is a
  delta (whatever B143's table or its successor holds for it), or the
  reason it cannot happen is established and written down beside
  `merge_edit`, not assumed.
- `merge_edit` reads `pending`: it records the waiting part where the
  remote path does, or treats a pending local import as the error it
  then is (never a silent success).
- `cd core && cargo test` is clean.

# Evidence

- `T024`'s `50-result.md` Follow-up — `ImportOutcome.pending` kept in
  the decoded copy
- `core/crates/keepclone-sync/src/engine.rs:913-956`, `:146-201`
- `B143`'s `30-plan.md`: "Implementation Strategy" (`sync_waiting`),
  "`pending_import` retires", D2 (B050 re-scoped after), Boundaries
  ("`merge_edit` and the kept copy stay as they are")
- `ADR-0040` — what a checkpoint claims
- `B136`, `B117`, `F151`
