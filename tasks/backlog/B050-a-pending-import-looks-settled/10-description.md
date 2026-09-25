# Stop a pending import from looking like a settled one

# Abstract

`merge_edit` reads only `applied` from the import outcome and never the
`pending` flag, so a local edit whose import is still waiting on a
predecessor leaves `pending_import` stale — and the row then looks
eligible for compaction and for a checkpoint.

# Context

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
core/crates/keepclone-sync/src/apply.rs:313-317
  the remote path does persist it into pending_import
```

The column is not decoration. `store.rs:159-171` keeps a record with
`pending_import = 1` out of compaction, and `seal.rs:306-313` forces
such a record to push a delta rather than a checkpoint — both because a
document holding an unresolved sub-import does not yet hold the state a
checkpoint would claim.

The local-edit path never writes that column from its own outcome, so a
row whose kept document is waiting on a predecessor can be compacted
and can be checkpointed. A checkpoint that claims state the document
has not merged is how a change other devices already hold is lost.

`B136` (2026-09-25) is about the same line from the other side: when the
import applies nothing, the early return also drops the kept copy.
Keeping the copy is safe only when nothing is left pending, which is
the fact this task establishes.

`T024` introduced the kept copy and noted the flag was not carried with
it.

# Goal

A record whose import is waiting is marked as waiting, whichever path
imported it.

# Acceptance Criteria

- `merge_edit` persists `pending_import` from its own outcome, the way
  the remote path does, and the kept copy does not hide it.
- A test produces a local edit whose import comes back pending and
  asserts the row's column, that it is not compacted, and that the next
  push is a delta.
- If a local edit cannot come back pending, that is established and
  written down rather than assumed, and the asymmetry is closed anyway.
- `cd core && cargo test` is clean.

# Evidence

- `T024`'s `50-result.md` Follow-up — `ImportOutcome.pending` kept in
  the decoded copy
- `core/crates/keepclone-sync/src/engine.rs:913-956`, `:146-201`
- `core/crates/keepclone-sync/src/apply.rs:313-317`
- `core/crates/keepclone-sync/src/store.rs:159-171`,
  `core/crates/keepclone-sync/src/seal.rs:306-313`
- `ADR-0040` — what a checkpoint claims
