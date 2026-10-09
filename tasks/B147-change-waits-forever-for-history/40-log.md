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

