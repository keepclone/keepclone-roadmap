# Test two paths for downloaded changes that wait on missing history

# Abstract

Two paths added in `B143` have no test, so a change to the code could
break them unnoticed. One is a downloaded change that applies only in
part and waits for the rest, which happens on a device that already
holds the note; the other is a note split by a conflict, or an account
record rebuilt, dropping its waiting changes with its others, where a
rebuild that kept one would later make the device rewrite that record's
history for nothing. The docs say how both behave, and one sentence of
them is wrong about the rebuild.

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

## Found at 80e25787

```yaml
partly_applied:
  on_a_device_holding_the_note: reachable from this core's own writes.
    A writer types an edit on history holding another device's change
    Z, and before the edit is sealed pulls a third device's change C,
    written without Z; its export base does not move past an import
    while an edit is unsealed (apply.rs advance_versions), so its
    delta carries the edit and C. A device holding the note from
    before Z, reading that delta below the checkpoint that pruned Z,
    takes C and keeps the edit waiting; the checkpoint releases it.
  on_a_blank_document: not reachable from this core. A change applies
    on a blank document only if it depends on nothing, and a delta
    holding the note's first change is exported from an empty base,
    so it carries everything after it too. A hand-made row reaches it:
    the fake server's inject stores a row as another client would (two
    tests already inject a delta whose predecessor was never pushed).
  blank_document_doc: document.md says what a checkpoint does after a
    row applied in part on a blank document "is not pinned: no test
    builds such a row"
drop_on_fork: already driven. notes.rs
  a_forked_note_fetches_again_a_delta_its_checkpoint_does_not_hold
  forks the laptop's note while the tablet's surviving delta waits on
  it. The drop is not visible through the sync contract: without it,
  the refetch brings the same row, its import into the reset note
  applies, and the leftover is imported again as a no-op and leaves.
drop_on_rebuild: visible. No refetch follows a rebuild; a leftover
  row waits until a row of the record applies, then is let go as
  written before the cut and marks the record owing a cut it does not
  owe; with none, it keeps the record from being checkpointed for good
doc_wrong: sync.md's waiting-row trap says "A fork or a rebuild drops
  the record's waiting rows ..., and the refetch brings them again";
  a rebuild has no refetch: the dropped row is its writer's to replay
  after its own rebuild (ADR-0040 r13)
```

Decided (defaults open to veto in `30-plan.md`): the partly applied
row comes from devices on a note a device holds, and from `inject` on
a blank document; the fork's drop is pinned by its end state and its
mutation is answered in the result, not by a test; the rebuild's drop
carries the mutation.

# Goal

Both paths `B143` documented are pinned by tests that fail if the
behaviour the docs describe regresses.

# Acceptance Criteria

- A test drives a pulled row whose import applies in part, on a
  device that holds its note and on one that held nothing of it: the
  note holds what applied, the rest waits, and once a later row of
  the record carries the missing history the rest applies and nothing
  of the note waits.
- A test forks a note while a row of it waits, and one rebuilds an
  account record while a row of it waits: afterwards nothing of the
  record waits, and the forked note is whole once refetched.
- Each test fails under the mutation aimed at it (the waiting part not
  kept; `forget_rows_of` leaving `sync_waiting` alone), or the result
  says why the contract cannot show it; the log says which.
- `sync.md`'s waiting-row trap and `document.md`'s import yaml and
  blank-document sentence say what the tests show.
- `cd core && cargo test` is clean.

# Evidence

- `B143`'s `50-result.md`: Tests ("Untested: ..."), Follow-up
- `core/doc/architecture/document.md` (the import yaml; the
  blank-document paragraph)
- `core/doc/architecture/sync.md`, "A row waiting on its history is
  kept beside the document, never in it"
- `core/crates/keepclone-sync/src/apply.rs`, `store.rs`
