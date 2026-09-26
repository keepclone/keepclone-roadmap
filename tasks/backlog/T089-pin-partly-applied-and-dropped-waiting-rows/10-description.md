# Pin a row applied in part, and the fork's drop of waiting rows

# Abstract

`B143` landed two paths that no test drives. One is a pulled row whose
import applies in part and waits in part (`ImportOutcome { applied:
true, pending: true }`): it is stored with what applied, residue and
all, and kept waiting beside it. The other is a fork or a rebuild
dropping a record's waiting rows with its other rows. Both are
documented as behaving a certain way; neither is pinned.

# Context

Found in `B143`'s execution and review, 2026-09-26 ("Untested" in its
Tests section, and its Follow-up).

```yaml
partly_applied:
  where: core/crates/keepclone-sync/src/apply.rs (open_and_import's
    Read::Waiting { applied }, the tail of import)
  claim: a row applied in part on a blank document is stored with its
    residue, and the rest waits in sync_waiting until a row of the
    record applies (core/doc/architecture/document.md, the import yaml
    and the blank-document paragraph: "nothing pins that case")
  why_untested: no fixture produces an import that both applies and
    waits; the surviving-delta reproductions apply nothing, then all
drop_on_fork_or_rebuild:
  where: core/crates/keepclone-sync/src/store.rs forget_record,
    forget_rows_of (both take sync_waiting)
  claim: a fork or a rebuild drops the record's waiting rows with its
    other rows, and the refetch brings them again
    (core/doc/architecture/sync.md, the waiting-row trap)
  if_regressed: harmless in effect; a leftover waiting row would be
    imported again after the refetch and settle as a no-op. It would
    still hold the note's checkpoint and compaction until then
```

## Open question

- Can a batch that partly applies and partly waits come from a
  well-formed log? A delta whose ops span a change this device holds
  and one it does not is the candidate. If the sync layer cannot meet
  it, a document-level test in `keepclone-document` (the shape the
  import answers) and a sync-level test that forces the outcome
  through a test seam are the fallback; if neither is honest, the
  argument goes beside `import` instead.

# Goal

Both paths `B143` documented are pinned by tests that fail if the
behaviour the docs describe regresses.

# Acceptance Criteria

- A test drives a pulled row whose import applies in part: its record
  row holds what applied, the row is in `sync_waiting`, and once the
  record's next row applies the waiting part applies and leaves the
  table. Or, if no fixture can produce it, the result says why and a
  document-level test pins the import's answer.
- A test forks a record (and one rebuilds it) while it has a waiting
  row: the waiting row is gone afterwards, and the refetch leaves the
  note whole.
- Each test fails under the mutation aimed at it (the waiting part not
  kept; `forget_rows_of` leaving `sync_waiting` alone), and the log
  says so.
- `cd core && cargo test` is clean.

# Evidence

- `B143`'s `50-result.md`: Tests ("Untested: ..."), Follow-up
- `core/doc/architecture/document.md` (the import yaml; the
  blank-document paragraph)
- `core/doc/architecture/sync.md`, "A row waiting on its history is
  kept beside the document, never in it"
- `core/crates/keepclone-sync/src/apply.rs`, `store.rs`
