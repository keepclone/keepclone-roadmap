# B158 log

## Baseline at d4517683 (before the first edit)

The task's worktree was cut at d4517683 (main), not at the plan's
a556344; the plan's line numbers are read against d4517683.

```yaml
cargo fmt --check:                         clean
cargo clippy --all-targets -D warnings:    clean
cargo test --no-fail-fast:                 1302 passed, 0 failed, 49 ignored
cargo test -p keepclone-sync --test rejoin: no such target yet
grep "specified by the Dart client" sync-loop.md:        244
grep "There is no reconciler" account.md:                230
grep "Reconciling a signed-out device" scope-and-limits: 36
grep awaiting_reread store.rs:                           nothing
cairn adr check:                                         No findings
```

## Reproduction (plan step 1), red at the base

`tests/rejoin.rs` written before any engine change, with the fake
server's `collect_tombstones`. At d4517683: 6 failed, 2 passed.

```yaml
a_note_the_account_purged_while_this_device_was_away_is_forgotten:
  FAILED "the purged note stayed" - the core keeps a note no row names
an_edit_owed_of_a_purged_note_comes_back_as_a_copy_and_never_under_its_id:
  FAILED "a row was stored under the purged id" - the owed edit pushed
  under the old id and the fake, holding no tombstone, stored it
a_purged_note_in_this_devices_trash_leaves_no_copy: FAILED (note kept)
a_re_read_cut_off_part_way_forgets_nothing_until_a_later_one_drains:
  FAILED at the drained pass (note kept); the part-way half held
a_re_read_that_ends_before_its_empty_page_settles_after_a_restart: FAILED
a_note_whose_row_the_re_read_held_in_the_quarantine_is_kept:
  FAILED on its control (the purged note kept); the kept half held
a_tombstone_the_re_read_still_delivers_ends_the_note_once: ok (B088's arm)
a_copy_made_before_the_sign_out_and_never_stored_is_kept_and_sent: ok
```

The two that pass at the base are guards: they pin what the change must
not break (one copy, not two; a never-stored copy is not "the account
had it").

## Decisions

- **Maintainer, 2026-09-26: option B**, a per-note `awaiting_reread`
  mark set in the rejoin's transaction, cleared page by page, resolved
  at the drain; the re-read resumes like any pull. The plan's design (B)
  section is the design.
- **Maintainer: the migration is 0008, not 0007.** T027 took 0007 for
  the note index on main. Every 0007 of the plan's files-to-modify,
  sync.md's table and storage.md's migration list reads 0008 here.
  check.mjs's `SCHEMA_VERSION` (T091's) is not touched; the gap it opens
  is under the result's findings.
- **Maintainer: ADR-0003's dated revision is authorised** (the mark is
  per note and the re-read resumes), written per `doc/adr/00-RULES.md`
  as a Revisions entry; ADR-0013 gains binds only. No other ADR.
- **Maintainer: B162 and D028 are on the board already**; not re-filed.
  The maintenance cron's variable name is confirmed against the stack
  started and recorded in the live-test documentation, and no more
  (no docker-compose.yml change).
- **Mine: the tombstone arm is shared by making `apply_tombstone`
  `pub(crate)`**, not by a new function: its body already is the one
  step both callers need (copy, merge, picture deletes, forget, and the
  "held here" answer that counts it received). The name stays, so
  sync.md's tombstone trap and its diagram stay true untouched.
- **Mine: the fake server's switch is a one-shot `collect_tombstones()`**
  (the maintenance run), not an on/off flag: collection is an event.
- **Mine: four store functions, not three** - mark, clear one, the
  notes still marked, whether any is (the plan's "and whether any is").
  Both reads exclude `tombstoned = 1`: a note deleted here while the
  re-read is pending is `send_deletes`' to end, not the verdict's.

## Deviations, and facts the plan had wrong

- **The plan's 0007 is 0008** (maintainer, above). A consequence the
  plan did not list: `keepclone-storage/tests/storage.rs`'
  `a_file_at_step_six_gains_the_note_index_and_keeps_its_rows` builds a
  step-six file by undoing what 0007 added to a fully migrated one, so it
  now undoes 0008's column too, or 0008's `ADD COLUMN` fails on the
  migrate; its `LATEST_VERSION == 7` pin moved to a new
  `a_file_at_step_seven_gains_the_rejoin_mark_on_no_record`, which also
  pins that setting the mark leaves a note's index entry alone (the
  index triggers fire on `UPDATE OF document` only).
- **`live_support/mod.rs` gained `LiveAccount::enrol_again`**: the live
  case has to enrol the same device (its database and secret store) a
  second time and open it with the new token, which the support could
  not do. Not in the plan's file list; it is the live case's own
  plumbing.
- **The plan's Risk premise is false: the settings record is not always
  in a live account's log.** It is written only by a setting (trash
  window, cadence), the recovery-kit mark or labels; an account that
  never touched any of them has notes only (the engine tests' accounts
  are such). So a drained re-read that delivered nothing forgets every
  stored note that owes nothing (one that owes an edit comes back as a
  copy). The plan said to bring this back rather than guard it silently:
  no guard was added, and it is escalated in the result. Evidence that
  the behaviour is the documented one: `doc/recovery.md` ("A server
  restored from an older backup ... takes the restored log as the truth
  and drops what the log no longer mentions"); the old client did the
  same set difference.
- **The rail is not driven by a test.** The push guard matters only when
  a pull stops on a page that did not move the cursor; the fake server
  cannot answer such a page, and a switch for it would widen the fake's
  diff beyond the collection switch F150's rebase has to cross. Removing
  the guard fails no test. Listed under findings.
- **ADR-0013's 2026-08-12 entry says the client expresses "notes only"
  "by asking the domain rather than by naming notes in the sync layer"**;
  the core names the note type in `store::await_reread`, as the plan's
  design has it (the core's engine is type-aware throughout: fork,
  apply). Not revised (only binds were authorised); listed under
  findings.

## Red without the mark

Beside the base run above, the two cases outside `tests/rejoin.rs` were
checked red by removing `store::await_reread` from `rejoin` and put back:

```yaml
enrolment.rs enrolling_again_leaves_off_a_note_the_account_purged_meanwhile:
  FAILED: notes() held both ids, the purged one included
live_convergence.rs a_rejoin_after_a_collected_purge_forgets_it_and_keeps_the_edit:
  FAILED "the purged note came back" (own stack, :8158)
```

## Live case

Own stack `keepclone-b158` (backend only, :8158), started with a second
compose file from the scratchpad setting
`KEEPCLONE_SYNC_MAINTENANCECRON="*/2 * * * * *"`. Confirmed by
`docker exec ... printenv` and by the backend's log: "dropped 1
orphaned cursor(s)", "collected 2 delivered tombstone(s)" within
seconds (the default is 04:00). Green in 2.4 s, and again on the final
code. Torn down with `down -v`.

## Tip

Branch `fix/B158-forget-on-rejoin-what-the-account-deleted`, one commit
on d4517683: **700a472d**. Suite at the tip: 1312 passed, 0 failed, 50
ignored; fmt and clippy clean; `cairn adr check` no findings. Removing
the push guard fails nothing in `keepclone-sync` or `keepclone-core`
(checked, guard put back). Status left `in-progress`; the lead puts it
up for review.
