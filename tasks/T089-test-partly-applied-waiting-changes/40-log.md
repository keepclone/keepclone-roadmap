# T089 — log

Executed under a lead on branch `test/T089-test-partly-applied-waiting-changes`,
cut from `f9a6ec26` (main's hash, given by the lead). Tip `57f87009`.

## Lead's decisions

- V1 to V6 of the plan's veto table stand as written.
- Test and docs only. A fault the tests find in `apply.rs`, `store.rs`,
  `fork.rs`, `rebuild.rs` or the document crate is pinned in the test and
  written up as a finding to file, not fixed here.
- `a_tick_costs_the_same_late_in_a_session` may go red under load (T088);
  run it alone before reporting it.
- The lead took over `roady task start`/`review` and the commit.

## Assumptions

```yaml
forget_rows_of_callers: held. fork.rs behind_horizon (79) and
  rebuild.rs on_cut (41) only (grep of src/).
fork_test_has_a_waiting_row: held. A probe in forget_rows_of (reverted)
  counted 1 waiting row dropped in
  a_forked_note_fetches_again_a_delta_its_checkpoint_does_not_hold.
support_helpers: held. inject, sealed_row, stored_note_as,
  set_page_size, answer_only_the_next_pulls are all in tests/support.
b206: blob_delete_waits replaced blob_deletes.waits_on; nothing this
  task touches. apply.rs line numbers moved; the structure the plan's
  Analysis describes held.
```

## Plan corrections

- **P1's "does not checkpoint the note while the rest waits" cannot be
  shown on a device holding the note.** The row that releases the rest
  is a checkpoint already in the log, after the partial row. A pass
  that pushes has to pull first, so it reads that checkpoint before it
  seals anything. The claim is pinned in P4 instead: there the releasing
  checkpoint is injected later, so the device seals its edit while the
  rest still waits, and it seals a delta.
- **P1's fixture has a second surviving delta (` tea`)** that waits on
  the part of the tablet's row that applies. Without it, the mutation
  "import_waiting not called after a partial apply" turns no test red,
  since the end state is the same either way. With it, P1 sees ` tea`
  after the partial row and before the checkpoint.
- **The tablet and the laptop send from exit flushes, which do not
  pull.** A settle pulls first, and the row would then carry what it
  pulled (the export base does not move while an edit is unsealed).
- **R1's predicted effect did not happen.** The plan's Analysis says a
  leftover waiting row re-imported into a rebuilt account record answers
  BehindCheckpoint, is let go, and marks a cut owed. A probe under the
  M3 mutation showed it *applies* instead: Loro 1.16 accepts a change
  whose dependencies were trimmed by the shallow root
  (`import_deps_before_shallow_root` resolves them to the root). So a
  later delta of the record makes the leftover leave quietly, and "the
  device pushes no cut it does not owe" passes with or without the
  mutation. R1 was reworked to the effect that is visible: until a row
  of the record applies, the leftover keeps the record from being
  checkpointed. The test's claim is now "after the rebuild, the device's
  next edit of the record is sealed as the checkpoint its policy asks
  for", plus the end state once the writer replays.

## Mutations

Each one was applied to `src/`, run, and reverted with `git checkout`.

```yaml
M1_waiting_part_not_kept: apply_pulled skips keep_waiting when applied.
  red: all four partial-apply tests (P1, P2, P3 lose " bread"; P4 seals
  a checkpoint while the rest waits). Output T089-m1.txt.
M2_no_import_waiting_after_a_partial_apply: red: P1 only (" tea" not
  in the note after the partial row). Output T089-m2.txt.
M3_forget_rows_of_keeps_sync_waiting: red: R1 (the edit after the
  rebuild is sealed as a delta). F1 green, as V4 said: the refetch
  brings the same row, and the leftover is imported again and leaves.
  Output T089-m3.txt.
```

## Dead end

R1's first version asserted that the laptop pushes nothing after a
later delta of the record applies. It stayed green under M3 (see the
plan correction above). Replaced.
