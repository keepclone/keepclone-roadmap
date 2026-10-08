# T089 — result

Branch `test/T089-test-partly-applied-waiting-changes`, tip
`57f87009f85a24b54a620ddc456dbb7df2b6be5e`, cut from `f9a6ec26`.

## Under a lead

The lead took over these steps of the skill: `roady task start` and
`roady task review` (neither was run here), and the commit (two commits
on the task branch, below). The store is left uncommitted.

## Commit

```text
3c9c446f test(sync): pin a downloaded change that applies only in part,
         and the waiting rows a fork or a rebuild drops   (Closes T089)
57f87009 doc(sync): say a rebuild's dropped waiting rows are their
         writer's to replay                               (Part of T089)
```

## Summary

Tests and docs only; no product code changed. A downloaded row of which
part applies and the rest waits is now driven four ways: on a note the
device holds, in one pass, across a page boundary, and across a process
end; and on a blank document from a hand-made row. A rebuild of an
account record while a row of it waits is driven, and the fork test
gains the claim that nothing of the note waits after the refetch. The
docs say what the tests show; `sync.md` no longer claims a rebuild is
followed by a refetch.

## Acceptance Criteria

```yaml
AC1_partial_apply_on_held_and_blank:
  evidence:
    - notes.rs a_row_applied_in_part_shows_what_applied_until_the_rest_can_apply
      (P1): the note holds list, milk, jam, tea and not more, bread,
      eggs after the partial row; whole and equal on every device after
      the checkpoint
    - a_row_applied_in_part_is_whole_once_its_checkpoint_carries_the_rest
      (P2): whole, equal on phone, tablet, laptop; an edit then seals a
      checkpoint
    - a_row_applied_in_part_before_the_process_ended_is_whole_after_it
      (P3): same, with the process ending after the partial row
    - a_row_applied_in_part_on_a_blank_document_waits_for_its_checkpoint
      (P4): the note is listed holding "list" only; an edit then is
      sealed as a delta (nothing checkpointed while the rest waits); the
      injected checkpoint releases " jam"; an edit then seals a
      checkpoint
  can_fail: M1 turns all four red (T089-m1.txt); M2 turns P1 red
    (T089-m2.txt)
AC2_fork_and_rebuild_drop:
  evidence:
    - notes.rs a_forked_note_fetches_again_a_delta_its_checkpoint_does_not_hold
      (F1): its assertions kept; an edit after the fork and refetch now
      seals a checkpoint. A probe (reverted) showed 1 waiting row dropped
      by the fork
    - account_records.rs a_rebuild_drops_a_row_waiting_beside_the_record_it_rebuilds
      (R1): after the rebuild the laptop's edit is sealed as a checkpoint;
      after the tablet replays, the laptop holds Home, Trips, Garden and
      Work purged, with nothing queued, held or quarantined
  can_fail: M3 turns R1 red (T089-m3.txt)
AC3_mutations:
  M1 (keep_waiting skipped when part applied): P1, P2, P3, P4 red
  M2 (import_waiting not called after a partial apply): P1 red
  M3 (forget_rows_of leaves sync_waiting): R1 red; F1 stays green.
    Why the contract cannot show it for the fork: the refetch brings
    the same row, which applies into the reset note, and the leftover is
    imported again as a no-op and leaves (probe under M3: "waiting 4 ->
    applied", then the checkpoint applies). V4 predicted this.
AC4_docs:
  sync.md: the trap's fork/rebuild sentence now says a fork's dropped
    rows come back with the refetch and a rebuild's are their writer's
    to replay; both test names cited
  document.md: the import table gains "a delta of which only part has
    its predecessors here: applied true, pending true"; the
    blank-document paragraph names P4 and says a whole-history
    checkpoint imports and releases the rest
AC5_cargo_test: see Tests
```

## Changes

```yaml
core/crates/keepclone-sync/tests/notes.rs: the fixture
  a_row_that_applies_in_part (Writers), P1-P4, and two lines added to
  F1; the module doc names the new topic
core/crates/keepclone-sync/tests/account_records.rs: R1
core/doc/architecture/sync.md: the waiting-row trap's fork/rebuild
  sentence (nothing else of the trap; B147 edits it after this)
core/doc/architecture/document.md: the import yaml, the blank-document
  sentence
```

## Tests

```yaml
cargo_fmt_check: clean (T089-fmt.txt)
cargo_clippy_all_targets: clean (T089-clippy.txt)
cargo_test_no_fail_fast: green at the tip; 93 test binaries, 1544
  passed, 0 failed, 55 ignored (the live and held tests). The load-
  sensitive a_tick_costs_the_same_late_in_a_session passed in this run
  (T089-test.txt)
new_tests_twenty_runs: 20 of 20 green for both binaries, the four
  partial-apply tests, F1 and R1 (T089-twenty.txt)
```

Output files are in the lead session's scratchpad, prefixed `T089-`.

## Documentation

Updated as in AC4. Left alone: the rest of the waiting-row trap (B147
edits it next), `sync.md`'s storage table and picture-delete sections
(B206), and the doc comments in `apply.rs`.

## Findings

None to file. No product fault found.

## Noticed

- The plan's Analysis line "a waiting row re-imported into a rebuilt
  account record answers BehindCheckpoint -> WrittenBeforeCut -> LetGo
  and store::mark_cut_due" does not hold for the shape R1 builds: Loro
  1.16 imports a change whose dependencies the shallow root trimmed. It
  only matters if a rebuild ever kept a waiting row, which it does not.
- A cut checkpoint (a note older than the horizon) arriving after a
  partial apply on a blank document is not pinned. Only a hand-made row
  reaches it.

## Follow-up

None.
