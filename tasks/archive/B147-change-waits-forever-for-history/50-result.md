# B147 — result

Branch `fix/B147-change-waits-forever-for-history`, cut from 3835d23d.
Tip: **31194dff6c0a0a5c64650731214ebcc272f7ff7c**.

Under a lead. Steps the lead's brief took over: `roady task ready` and
`roady task start` (the lead's), `roady task review` (not run), the store
commit (this file and the log are left uncommitted), and the commit in
keepclone (made here, on the task branch, with the lead's passed-on
permission).

## Commit

```text
d0e06ede fix(sync): hold a downloaded change whose history never comes
         (Closes B147: core, its tests, the docs, ADR-0024)
1fc28ce5 fix(sync): say why a change missing its history is set aside
         (B147 in the body: the shell's sentence and its test)
31194dff test(sync): pin that a fork's refetch is not set aside as
         missing history   (B147 in the body: review round 1)
```

## Summary

RFC003's option B, as the plan drafts it. Once a pull has drained the
log, a row still waiting on its history is moved to the quarantine with a
new error type, `missing-history`, stamped with its record type. It is
reported (health Broken, remedy Report, severity by record kind), retried
every pass, and read as held by Delete forever, the trash's sweep and
what a delete names. It freezes only the checkpoint and the compaction,
as it did while it waited: the note's edits go out and its later rows
apply. One store read, `is_frozen_by_quarantine`, carries that exception,
and only the gate and the inbound order use it. ADR-0024 gains a revision
saying so.

Where to look first: `store.rs` (`is_frozen_by_quarantine`,
`rows_missing_history`), `apply.rs` (`hold_rows_missing_history`, the new
arm in `retry_quarantine`), `pass.rs` (`page_answered`), `seal.rs`
(`gate_hold`), and ADR-0024's last Revisions entry.

## Veto table

| # | Taken? |
|---|---|
| V1 | As written: on an empty page, in its own transaction after `settle_the_reread`; a row whose record holds a quarantined row or owes a refetch is left waiting. |
| V2 | As written: `error_types::MISSING_HISTORY` = `missing-history`, with the header's record type. |
| V3 | As written: a still-waiting `missing-history` row stays held and stops no chain; one that applies is released. |
| V4 | As written (B): `apply_pulled` and `gate_hold` read `is_frozen_by_quarantine`; `frozen`, `compact.rs` and `records_to_compact` unchanged. |
| V5 | As written: every other reader keeps `is_quarantined`. |
| V6 | As written: a `Report` rung beside the `malformed-*` codes. |
| V7 | As written; the plan's sentence, unchanged. |
| V8 | As written, with RFC003's two conditions (both lifted parts named, Delete forever's reason given); last in the Revisions; ADR-0040 not edited. |
| V9 | As written: the move counts nowhere; the trap says so. |

## Acceptance Criteria

```yaml
AC1_a_test_produces_the_stuck_row_red_at_the_base:
  evidence: the fake server's new lose_row(seq) (a restore or a purge
    losing a row) and the existing inject build it. Run at the base
    (the base's sync sources, with only the constant and lose_row):
    sync notes.rs, the final tests, 4 red - C1, C2, C3 and the updated
    a_row_waiting_on_its_history_neither_checkpoints_nor_compacts_its_note,
    each "left: 0, right: 1" on the held count; C5, C6 and T089's P4
    green there (guards; the mutations below turn them red);
    core, 4 red - C8 note, C8 settings, C4 (an earlier form, asserting
    the held count after the pass), C9; each "left: 0, right: 1"
  outputs: B147-red-sync-2.txt, B147-red-core.txt (B147-red-sync.txt is
    the first run, before C6's arrangement was fixed)
AC2_the_remedy_holds:
  C1 a_row_whose_history_the_log_lost_is_held_once_the_pull_drains:
    one held row, missing-history, type note; the note reads as before
  C2 a_row_whose_history_is_lost_is_held_on_a_device_holding_nothing:
    held, and no note listed
  C3 an_edit_to_a_note_missing_history_reaches_the_account_as_a_delta,
    and the updated neither_checkpoints_nor_compacts test: the edit is
    stored as a delta, nothing queued or held, the row held; the note is
    not compacted
  C4 a_change_missing_its_history_stays_held_through_every_step_of_a_pass
    (core): the status read after the command and after each answered
    call says one quarantined row at every reading
  C5 a_row_missing_its_history_applies_once_a_checkpoint_carries_it:
    the writer's checkpoint applies as it arrives, the next pass releases
    the row, the note is whole, and the device checkpoints it again
  C8 a_note_change_whose_history_is_lost_is_local_and_asks_for_a_report,
    a_settings_change_missing_history_is_systemic_and_asks_for_a_report
  C9 a_delete_forever_over_a_change_missing_its_history_sends_no_delete:
    NoteHasUnreadChange, no DELETE sent after a pass, the note in Trash
AC3_the_ordinary_case_is_unchanged:
  B143's surviving-delta tests (one page, two pages, a process ended,
  two writers, a device holding the note, held on arrival) unchanged and
  green. C6 a_row_waiting_on_a_held_checkpoint_is_not_held_as_missing_history
  (a delta waiting on a checkpoint held under a key not held yet is not
  moved; both apply once the key arrives): green at the base too, a
  guard; M5 turns it red.
  a_forks_refetch_is_not_set_aside_as_missing_history: a note that forks
  on a checkpoint leaves a later delta waiting at the drain, in a
  well-formed log, and the refetch releases it: one fork notice, nothing
  held, the note whole after one pass. 20 of 20 green
  (B147-r1-twenty.txt); M6 turns it red
AC4_the_trap_says_what_becomes_of_the_row:
  core/doc/architecture/sync.md, "A row waiting on its history is kept
  beside the document, never in it": three new paragraphs (the drained
  bound and its producers, the move and its two exceptions with the fork
  case, what the hold freezes and what it does not, the retry, the
  neighbour V9); binds gain pass.rs. cairn context on pass.rs lists the
  trap
AC5_cargo_test_clean: see Tests
```

Mutations, each run alone and the file restored after (outputs
`B147-mutation-*.txt`):

| # | Mutation | Red |
|---|---|---|
| M1 | the drained step's call removed (`pass.rs`) | C1, C2, C3, the updated compaction test, C4, both C8, C9 |
| M2 | the retry's `missing-history` arm removed (back to waiting) | C4 |
| M3 | `gate_hold` reads every held row (B built as A, outbound) | C3, the updated compaction test, `a_delete_over_a_row_waiting_below_an_applied_one_is_refused` |
| M4 | `apply_pulled` reads every held row (B built as A, inbound) | C5, T089's P4, the deletes test above |
| M5 | the held-record exclusion dropped from `rows_missing_history` | C6 |
| M6 | the refetch exclusion dropped | `a_forks_refetch_is_not_set_aside_as_missing_history` alone: one row held, `missing-history`, seq 6 (`B147-mutation-m6-refetch-not-excluded-2.txt`, sync and core crates) |
| M7 | the `Report` rung removed | both C8 |
| M8 | the shell's `missingHistory` arm removed | the sentence's test |

## Changes

```yaml
keepclone-sync/src/status.rs: error_types::MISSING_HISTORY and its doc
keepclone-sync/src/store.rs: is_frozen_by_quarantine (the one narrowed
  read), rows_missing_history (V1's selection), sealed_from shared with
  waiting_rows_of; is_quarantined documented; the module table
keepclone-sync/src/apply.rs: Reader::hold_rows_missing_history and
  record_type_of; retry_quarantine's missing-history arm; apply_pulled
  reads is_frozen_by_quarantine; the module doc
keepclone-sync/src/pass.rs: the drained step and its method; step 4 in
  the module table
keepclone-sync/src/seal.rs: gate_hold reads is_frozen_by_quarantine,
  with a doc saying why that is safe
keepclone-core/src/application/status.rs: the Report rung
keepclone-core/src/account/notes.rs: delete_forever's doc (one sentence)
tests: keepclone-sync tests/notes.rs (C1, C2, C3, C5, C6, the fork's
  refetch; the compaction test updated; T089's P4 edited, see the log),
  tests/deletes.rs (a doc), tests/support/fake_server.rs (lose_row);
  keepclone-core tests/application_sync.rs (C4, C8 x2),
  application_delete_forever_held.rs (C9)
mobile/lib/sync/sync_words.dart: the missing-history sentence and code
mobile/test/sync/sync_words_test.dart: its test
docs: ADR-0024, core/doc/architecture/sync.md, application-api.md,
  doc/architecture/sync-loop.md
```

## Tests

All outputs in the lead's scratchpad, prefixed `B147-`.

```yaml
core, on 31194dff's tree:
  cargo fmt --check: clean (B147-r1-fmt.txt)
  cargo clippy --all-targets -- -D warnings: clean (B147-r1-clippy.txt)
  cargo test --no-fail-fast: 96 binaries, 1577 passed, 0 failed,
    55 ignored (B147-r1-cargo-test.txt); main's 1567 plus the 10 new.
    a_tick_costs_the_same_late_in_a_session (T088) passed
mobile, on 1fc28ce5's tree (31194dff changes nothing under mobile/, so
  this gate was not run again):
  fvm dart format .: 221 files, 0 changed (B147-dart-format.txt)
  fvm flutter analyze: no issues (B147-analyze.txt)
  fvm flutter test: 1871 passed, all (B147-flutter-test.txt)
  (fvm flutter pub get ran first: the fresh worktree had no package
  config, B147-pub-get.txt)
cairn adr check, cairn arch check: no findings, on 31194dff
T115's three greps: empty, on 31194dff
not run: no device step, no backend (none changed; the plan names none)
```

## Documentation

- ADR-0024: the last Revisions entry (2026-10-09, `B147`), r6, two
  `alternatives` (RFC003's A and C), `binds` gain `seal.rs` and
  `store.rs`. Earlier entries untouched. **The maintainer reads it at
  the accept.**
- `core/doc/architecture/sync.md`: the waiting-row trap (AC4), the
  storage table, steps 1 and 4.
- `application-api.md`: Delete forever's "Only the quarantine counts"
  paragraph names the new hold.
- `doc/architecture/sync-loop.md`: step 3, the held-row paragraph, the
  `frozen-by-quarantine` row.
- Left alone: ADR-0040 (the lead's decision; r7 already says such a row
  is quarantined), ADR-0028 (the lead filed RFC007), the trash sweep's
  doc.

## Follow-up

- **ADR-0028 §1** says `frozen-by-quarantine` holds a record "quarantined
  on pull"; ADR-0024's new entry carves `missing-history` out of it. Not
  edited here; the lead filed it as RFC007.
- A held row is released at the next pass's retry, not in the pull that
  brings its history, so the note shows the change one pass later than a
  plain waiting row would. The plan's design; P4 shows it.
- Noticed: `retry_quarantine` also runs on a keyring change
  (`set_keyring`), which the plan's assumption missed; V3's rule holds
  there too.
