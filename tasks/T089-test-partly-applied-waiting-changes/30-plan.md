# T089 — plan

Prepared 2026-10-07 against `main` at 80e25787, under a lead; the
maintainer was away. A test task: no product code changes unless a
test finds a fault (Risks says what then).

## Open to veto

| # | Default taken | Why | The alternative |
|---|---|---|---|
| V1 | **The partly applied row on a note the device holds comes from devices, not `inject`**: a writer whose unsealed edit and a third device's imported change go out as one delta, read by a stale device below the checkpoint that pruned the edit's history (`10-description.md`, "on_a_device_holding_the_note"). If the fixture cannot be built in the fake server, `inject` with a row of the same shape is the fallback, and the log says why. | It is reachable from this core, so the test should show the core producing it, as `B143`'s surviving-delta tests do. | `inject` first: shorter, but pins a shape without showing the core makes it. |
| V2 | **On a blank document, `inject`**: a row holding a change that depends on nothing and one that depends on a change the log brings later. | Only a hand-made row reaches it (`10-description.md`). `document.md` names this case as not pinned, so it earns a test even so. | Leave it to the document crate: the stored row's round trip is the sync layer's, which a document test does not reach. |
| V3 | **The releasing row on a blank document is a checkpoint**, so the test answers `document.md`'s open sentence (does the residue park a checkpoint?). | That sentence is the one gap the docs name. | A delta carrying the missing change: easier to release, answers nothing open. |
| V4 | **The fork's drop**: the claim "after the fork and its refetch nothing of the note waits" is added to `notes.rs` `a_forked_note_fetches_again_a_delta_its_checkpoint_does_not_hold` (or a sibling built on its fixture). The `forget_rows_of` mutation is answered in the result: the refetch brings the same row and the leftover is imported again as a no-op. | That test already forks while a row waits; a second fixture would repeat it. The leftover is not visible through the contract, and a test reading `sync_waiting` would test internals. | A store-level test reading the table. |
| V5 | **The rebuild's drop carries the mutation**: an account record (settings) with a waiting row when a cut arrives that this device rebuilds on. Claims: nothing of it waits after, and this device pushes no cut of its own it does not owe. | No refetch follows a rebuild, so a leftover is visible: it is let go later as written before the cut and marks a cut owed, or keeps the record from being checkpointed. | Labels instead of settings: either is an account record; settings has the nearest fixtures (`account_records.rs`, "a_key_whose_delta_survives_the_settings_checkpoint…"). |
| V6 | **Fold-in, docs**: `sync.md`'s waiting-row trap says a rebuild's dropped rows are their writer's to replay (no refetch); `document.md`'s import yaml gains the partly applied answer (`applied true, pending true`; the stored row keeps what applied) and its blank-document sentence says what V3's test shows. | Keep docs true; the first sentence is wrong today. | File a doc task. |

## Analysis

```yaml
apply.rs import (531-556): pending && !applied -> Waiting{applied:false},
  nothing stored; otherwise the record is stored with what applied,
  and pending -> Waiting{applied:true}
apply.rs apply_pulled (165-170): Waiting{applied} -> keep_waiting; when
  applied, import_waiting at once (a row before it may wait on it)
apply.rs import_waiting (210-240): sweeps until a pass applies nothing
apply.rs advance_versions (563-576): an unsealed edit (due_at) keeps
  exported_version where it is, so the next delta carries the import
fork.rs behind_horizon (79): forget_rows_of, refetch_due = true
rebuild.rs on_cut (41): forget_rows_of, no refetch
store.rs forget_rows_of (528-540): outbox, quarantine, waiting
apply.rs open_and_import: a waiting row re-imported into a rebuilt
  account record answers BehindCheckpoint -> WrittenBeforeCut -> LetGo
  and store::mark_cut_due
tests to build on: notes.rs a_note_on_the_phone / race_a_checkpoint /
  holds_whole / seals_a_checkpoint_of (an edit under AlwaysCheckpoint
  sealing a checkpoint is how a test sees that nothing waits);
  a_device_holding_the_note_keeps_a_surviving_delta_it_read_before_the_checkpoint
  (a stale device inside the horizon); account_records.rs surviving
  settings deltas; support sealed_row, inject, stored_note_as
```

```text
SD  the partly applied row (V1)

 laptop U       tablet B             phone P (checkpoints)   stale R
 push C (on S)  type X on S+Z (unsealed)                     holds S
                pull C: export base stays
                seal D = X + C, push D
                                     checkpoint, pulled through
                                     Z and C: both pruned; D survives
                                                    pull: D -> C applies,
                                                      X waits (needs Z)
                                                    checkpoint -> X applies
```

## Implementation Strategy

Tests first, each against the behaviour `B143` documented; then the
doc lines. No product code is expected to change.

## Files to Modify

```yaml
core/crates/keepclone-sync/tests/notes.rs:           V1, V2/V3, V4
core/crates/keepclone-sync/tests/account_records.rs: V5
core/doc/architecture/sync.md:                       V6 (the trap)
core/doc/architecture/document.md:                   V6 (the import yaml,
  the blank-document sentence)
```

## Task Checklist

1. Check the assumptions below; a broken one is a log line.
2. The claims, one test each:
   - **P1** — on a note the device holds, a pulled row applies in
     part: the note shows what applied, and the device does not
     checkpoint the note while the rest waits.
   - **P2** — once the checkpoint that carries the missing history
     applies, the rest of the row applies, the note is whole and equal
     on every device, and nothing waits (an edit then seals a
     checkpoint).
   - **P3** — the same row read across a page boundary and a process
     end (the stored row, not the in-memory document, keeps what
     applied; `a_surviving_delta_read_before_the_process_ended_waits_for_the_next`
     is the shape).
   - **P4** — on a blank document (V2, V3): a row applied in part is
     listed as a note holding what applied, and the checkpoint after
     it applies and releases the rest — or the test pins what happens
     instead, and Risks applies.
   - **F1** — V4's claim.
   - **R1** — V5's claims.
3. Mutations, each run and reverted, the log saying which test went
   red: the waiting part not kept (`keep_waiting` skipped when
   `applied`); `import_waiting` not called after a partial apply;
   `forget_rows_of` leaving `sync_waiting` alone (R1 red; F1 stays
   green, V4).
4. V6's doc lines.

## Boundaries

- **Test and docs only.** `apply.rs`, `store.rs`, `fork.rs`,
  `rebuild.rs` and the document crate are not changed; a fault found
  goes by Risks.
- **No change to an existing test's claim**; V4 adds an assertion to
  one test and keeps what it asserts.
- **No wire, backend, message or shell change.**
- **B147** (lands after this) adds a step at the drained pull and
  edits the same trap in `sync.md`: this task edits only the trap's
  fork/rebuild sentence and adds nothing about stuck rows. B147's
  plan relies on these tests.
- **B146** is not touched. **B187/B183** do not touch the sync crate.
  **B206** edits `sync.md`'s storage table and picture-delete
  sections and doc comments in `apply.rs`: this task edits neither.
- `frontend/` is not touched.

## Definition of done

Product checks:

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
```

Assumptions about the tree:

- `forget_rows_of`'s callers are `fork.rs` `behind_horizon` and
  `rebuild.rs` `on_cut` only.
- `a_forked_note_fetches_again_a_delta_its_checkpoint_does_not_hold`
  has the tablet's delta waiting on the laptop when the checkpoint
  forks it (check by reading its fixture, or with a probe).
- The keepclone-sync test support has `inject`, `sealed_row`,
  `stored_note_as`, `set_page_size`, `answer_only_the_next_pulls`.

## Risks

- **P4 may show the checkpoint parked or refused** after a partial
  apply on a blank document (the residue `document.md` describes, or a
  `BehindCut` that forks a fresh device's note). Only a hand-made row
  reaches that state, so it is filed with `--milestone none`, its
  test pins what happens, and `document.md`'s sentence says it; it is
  not fixed here.
- **P1/P2's fixture may not reproduce** in the fake server (the
  writer's unsealed edit must survive one pass that pulls). Then V1's
  fallback, and the log says what stopped it.
- A test that passes without the waiting state ever arising proves
  nothing: each partial-apply test first shows the note holding only
  what applied, before the releasing row.
