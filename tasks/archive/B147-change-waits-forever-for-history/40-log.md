# B147 log

Lead, 2026-10-07: the preparer reported a signal: "the remedy is the maintainer's call: A, set the note aside and stop it syncing (ADR-0024 as written); B, set it aside and keep the note syncing (recommended); C, leave it." Filed as RFC003, which blocks B147. B147 stays at backlog, prepared for B, until it is answered.

- 2026-10-09 lead: RFC003 accepted, option B, as this plan assumes. The engineering review adds one condition for V8: the ADR-0024 revision names both lifted parts of the freeze, the outbox gate and the inbound order, not the outbound one alone. The vision review asks that the revision say why Delete forever stays refused.

## Execution, 2026-10-09 (executor under the lead)

Branch `fix/B147-change-waits-forever-for-history`, cut from 3835d23d
(main's hash, given by the lead; includes B187, T089, T115).

Lead's decisions, logged as the lead's: V1 to V9 stand under RFC003's
option B; the ADR-0024 revision names both lifted parts of the freeze
(the outbox gate and the inbound order) and says why Delete forever stays
refused, last in its Revisions; ADR-0040 is not edited; no message,
binding, wire, backend change or migration; T089's tests are edited only
where a moved row changes what they see, and the log names the assertion.

Assumptions, checked at 3835d23d:

- B187, T089, B206 on main: held. B187's gate is `account/notes.rs:824`.
- `is_quarantined`'s callers are the Analysis's six: held, plus B187's
  gate, as the plan expected. Today: `apply.rs:152`, `seal.rs:393` and
  `:453`, `compact.rs:31`, and through `checked.rs:242` the facade's
  `notes.rs:824`, `:871`, `:907`.
- `retry_quarantine` runs only at step 1 of a sync pass: **broken**.
  `SyncEngine::set_keyring` (`engine.rs:1090`) retries too. No effect on
  the plan: V3's rule holds for every caller of `retry_quarantine`, and a
  keyring change is not a pass, so it cannot flicker the health.
- The core's tests reach the fake server and `inject` through
  `support/two_devices.rs`: held (`FakeServer` is re-exported).
- Line numbers moved since 80e25787: `apply_pulled` 123-178,
  `retry_quarantine` 284-328, `page_answered` 563-594, `frozen` 387-394,
  `gate_hold` 449-462, `records_to_compact` 227-240, `lowest_unapplied`
  395-406, `remedy_of` 331-352.
- The plan's Analysis says today's waiting row freezes no outbox; the
  RFC's lead's note said today's edits stop. The code at 3835d23d agrees
  with the plan: `gate_hold` reads only the quarantine, and
  `a_row_waiting_on_its_history_neither_checkpoints_nor_compacts_its_note`
  pushes the edit as a delta today. So under B the outbound behaviour of
  such a note does not change; what changes is that the row is reported.

What the plan did not foresee, and how it was handled:

- **A producer for the tests.** The core's tests had no way to build a
  delta whose predecessor is missing. The fake server gained
  `lose_row(seq)` (test support only): the writer pushes two rows, the
  log loses the first, as a restore from backup or the purge call does.
  The sync tests use it too, beside the existing `inject` ones.
- **The default checkpoint rule turns a writer's second small row into a
  checkpoint** (the padding floor is 512 bytes, so one small delta
  weighs as much as a small checkpoint). The Delete forever test gives
  the note a long body so the stamps go as deltas; the other core tests
  lose the first row (the checkpoint) and keep one delta.
- **C4 at the core's level.** "A pass raises no `StatusChanged`" cannot
  fail on this design alone: every pass raises two (the schedule moves
  as a pass starts and ends), on a healthy account too. The test reads
  the status after the command and after each answered call and asserts
  the row is held at each reading; the retry-releases mutation turns the
  first reading to 0.
- **T089's P4** (`a_row_applied_in_part_on_a_blank_document_waits_for_its_checkpoint`)
  went red: its row waits after a drained pull, so it is now held as
  missing-history, and the checkpoint injected later releases it at the
  next pass's retry, not in the pull that brings the checkpoint. The
  assertion `" jam" in whole` (line 1095 then) failed: the note read
  `list toast`, a line break, `milk`. Edited: the Act is two passes instead of one, with a comment
  saying why. No other assertion of P4, and no other T089 test, changed.
- `a_row_waiting_on_its_history_neither_checkpoints_nor_compacts_its_note`:
  `assert!(status.quarantined.is_empty())` became "one row, held as
  missing-history", as the plan's Analysis said; its doc says the row is
  held once the pull drains. It is the plan's C3 for the compaction half.
- `a_delete_over_a_row_waiting_below_an_applied_one_is_refused`: no
  assertion changed (the delete names the same seq); its doc now says
  the row is held.
- Docs the plan's Files list missed, made false by the change and fixed:
  `account/notes.rs` `delete_forever`'s doc (one sentence: a row held as
  missing-history counts), `application-api.md`'s Delete forever section,
  `sync.md`'s storage table and step 1 and 4 rows, `sync-loop.md` (step 3,
  the held-row paragraph, the `frozen-by-quarantine` row), `store.rs`'s
  module table.
- ADR-0024 also gains r6, two `alternatives` (options A and C) and
  `binds` on `seal.rs` and `store.rs`, where the narrowed read lives.
- Not edited, left to the lead: ADR-0028 §1's `frozen-by-quarantine`
  line, which ADR-0024's new entry now qualifies.
- Mutation M6 (the refetch exclusion dropped) turned no test red; its
  absence would show a held row for one pass. Named in the result.

Committed on the task branch: a3669c9e (Closes B147), 3156cb15 (the
shell's sentence). Tip 3156cb1500f737cb7ccc5f21c5ed8a695d70aaf4.
`roady task review` not run (the lead's). Friction: the store's
`reports/task-execute-B147.md`.

- 2026-10-09 lead: the executor reported a signal: "ADR-0024's new entry makes an exception to the line in ADR-0028 §1 that says frozen-by-quarantine holds rows of any record quarantined on pull ... I left ADR-0028 alone". Filed as RFC007; it does not block B147 (the work stands either way; the sentence is a doc). Review round 1 started.

## Review round 1, 2026-10-09 (reviewer under the lead)

Tip 3156cb15, base 3835d23d, own worktree. Exit: **back**, one finding.

Gates, run here: `cargo fmt --check` clean; `clippy -D warnings` clean;
`cargo test --no-fail-fast` 96 binaries, 1576 passed, 0 failed, 55
ignored; `fvm dart format .` 221 files, 0 changed; `flutter analyze` no
issues; `flutter test` 1871 passed; `cairn adr check` and `cairn arch
check` no findings; T115's three greps print nothing. The new tests,
and P4, 20 runs each: 20/20 green.

Mutations, each alone, restored after:

| # | Mutation | Red here |
|---|---|---|
| M1 | the drained step's call removed | C1, C2, C3, the compaction test, C4, both C8, C9 (8) |
| M2 | the retry's missing-history arm off (back to waiting) | C4 |
| M3 | `gate_hold` reads `is_quarantined` | C3, the compaction test, the deletes test |
| M4 | `apply_pulled` reads `is_quarantined` | C5, P4, the deletes test |
| M5 | the held-record exclusion dropped | C6 |
| M6 | the refetch exclusion dropped | nothing (full suite, 1576 green) |
| M7 | the Report rung removed | both C8 |
| M8 | the shell's `missingHistory` arm removed | the sentence's test |

**Finding 1 (low): the refetch exclusion is reached by a well-formed
log, and no test pins it.** The result says pinning it needs a
hand-made row. It does not: `a_forked_note_fetches_again_a_delta_its_checkpoint_does_not_hold`'s
own setup, plus `tablet.type_into(&id, " toast"); tablet.settle();`
after `phone.exit()` (rows end `delta, checkpoint, delta`), forks the
laptop and leaves ` toast` waiting at the drain with the fork's refetch
owed. Probe `review_probe_a_fork_in_the_drain_holds_nothing` (notes.rs,
discarded): on the tip, after one `laptop.pass()`, held=0 and the note
is whole; under M6, held=1 (`missing-history`, seq 6, note), the note
whole, and held=0 after a second pass. So without the exclusion an
ordinary fork (a device back after more than 90 days) shows the note
as set aside with "Please report it" for one pass. Asked: that test.

Checked and holding: the drained-pull bound (a delete here forgets its
waiting rows, so B182's refused-delete fetch reaches the exclusion
with none; only a fork's refetch does); V3 in `set_keyring` (same
function, same rule; C6 runs it); `reseal_after_pull` turns a queued
checkpoint into a delta through `kind_for`; boundaries (no wire,
backend, message, binding or migration; `keep_waiting`,
`import_waiting`, `stop_waiting`, `forget_rows_of`, `blobs.rs`,
`retire`, B187's gate and sentences, B183's sweep untouched; ADR-0028
untouched); ADR-0024's entry is last, earlier entries untouched, both
RFC003 conditions met.

P4: its claims (partial apply shows `list`, the edit goes as a delta,
whole once the checkpoint lands, then checkpointed) all still assert;
the second pass is the plan's V3 release. The in-drain release P4 no
longer shows is pinned by the B143 tests (one pass, green). Accepted.

Nits: `sync.md` says the move is "the drained pull's last
transaction"; `finish_pull`'s follows it. P4's name says "waits" where
the row is held between the passes.
- 2026-10-09 lead: review round 1, exit back, 1 finding (low: the "record owes a refetch" exception in rows_missing_history is unpinned; the reviewer's two-line probe on the fork test pins it), no new signal; the reviewer ran every probe but a device. Named for the maintainer at the accept: ADR-0024's last entry, and whether r6 should be typed preference rather than logical (RFC003 called the remedy a product call).

## Review round 1, the executor's answer

- Finding 1: done. New sibling test
  `a_forks_refetch_is_not_set_aside_as_missing_history` (notes.rs),
  built on the fork fixture with the tablet typing ` toast` after the
  phone's checkpoint lands; the existing fork test is untouched. It
  asserts one fork notice, nothing held, and the note whole after one
  pass. Green 20 of 20 (B147-r1-twenty.txt). M6 (the exception dropped)
  turns it alone red, with one row held as `missing-history` at seq 6
  (B147-mutation-m6-refetch-not-excluded-2.txt). The first result's
  Follow-up was wrong to say this needed a hand-made row.
- Nit, `sync.md`: the move is now "a transaction of its own, after the
  re-read is settled and before the drain is recorded"; the trap also
  names the fork case and the new test.
- Nit, P4's name: left as it is (a T089 test), as the lead asked.
- Committed bb682dcc (test, B147 named in the body). Tip
  bb682dcceeb3bb1c285c68188465e555aade871a. No file under mobile/
  changed, so the Flutter gate was not re-run.

## Review round 2, 2026-10-09 (reviewer under the lead)

Tip bb682dcc, own worktree. Exit: **accept**.

- `git diff 3156cb15..bb682dcc`: notes.rs (one test added, the
  existing fork test's lines unchanged) and `sync.md`; nothing under
  mobile/.
- Finding 1 closed: M6 run here (full suite) turns red
  `a_forks_refetch_is_not_set_aside_as_missing_history` alone, one row
  held as `missing-history`, seq 6. Restored. The new test 20 runs:
  20/20 green.
- `sync.md`'s sentence is true against `pass.rs` `page_answered`:
  `settle_the_reread`, then `hold_rows_missing_history` in its own
  transaction, then `finish_pull`, which records the drain. No history
  narration.
- Gates on the tip: `cargo fmt --check` and clippy clean; `cargo test
  --no-fail-fast` 96 binaries, 1577 passed, 0 failed, 55 ignored;
  `cairn adr check`, `cairn arch check` no findings; T115's three greps
  print nothing. Flutter gate not re-run (no mobile/ change; round 1:
  1871 passed).
- 2026-10-09 lead: review round 2, exit accept, 0 findings, no signal; the reviewer ran every probe but a device. Rebased onto 40764c99 (B183); both gates re-run by the lead, see below.
- 2026-10-09 lead: rebased tip 31194dff; core fmt clean, clippy clean, cargo test --no-fail-fast 1581 passed, 0 failed, 55 ignored, adr and arch checks clean (agent2 target); mobile format 0 changed, analyze no issues, flutter test 1872 passed. Run by the lead in agent1.
