# B158 result

## Commit

One commit on `fix/B158-forget-on-rejoin-what-the-account-deleted`,
5c8360cf: the executor's 700a472d and the review round's 2bbf9f71
squashed by the lead, the tree unchanged.

```text
fix(sync): forget on rejoin a note the account deleted while away

A device the server signed out read the log again from zero when it
enrolled back, but a note purged meanwhile left nothing to read once its
tombstone was collected: the core kept the note, and an edit it owed was
pushed under the old id, which the server stored as a new record and
every device then took back.

The rejoin now marks every note the account had (migration 0008); each
pulled page clears the marks of the records it names, whatever the
import comes to; the pull that drains ends each note still marked as its
tombstone would, an owed edit kept as a copy; nothing is pushed while a
mark stands. The marks are rows, so a re-read cut off part-way resumes
rather than restarts, which ADR-0003's new revision records.

Closes B158
```

```text
test(sync): pin what a rejoin's re-read may and may not settle

Four rules of the rejoin had no test that fails without them: the push
guard (an exit flush after a recent pull reaches the push with marks
standing), no verdict on the rail, notes only, and a mark cleared by a
row that only retires this device's own outbox row. The fake server
gains a pull answered without moving the cursor, to produce the rail.

The trap and ADR-0003's revision said more than holds: an empty re-read
copies what is owed rather than forgetting everything, cannot tell a
purge of every note from a lost server, and the 2026-08-12 entry stands
only in part.

Closes B158
```

## Summary

After a rejoin, the pull that drains the log forgets every note the
account had and no row of the re-read named: a note whose tombstone was
collected while the device was away. An edit owed of one comes back as a
note of its own, ranked first, with a `deleted_elsewhere` notice, unless
the note is in this device's trash. Nothing is stored under the purged
id. Design B, as the maintainer chose it: a per-note mark set in the
rejoin's transaction, cleared page by page, settled at the drain.

Where to look: `pass.rs` (`apply_page`'s clear, `settle_the_reread`),
`push.rs` (the guard), `rejoin.rs`, `store.rs`' four functions.

## Changes

```yaml
core/crates/keepclone-storage/src/migrations.rs:
  0008: sync_records.awaiting_reread INTEGER NOT NULL DEFAULT 0
core/crates/keepclone-storage/tests/storage.rs:
  the step-six test undoes 0008 too; a step-seven test pins 0008 and
  that the mark leaves a note's index entry alone
core/crates/keepclone-sync/src/store.rs:
  await_reread (mark every stored, undeleted note), named_by_reread
  (clear one), unnamed_by_reread, awaits_reread; module doc's table.
  RecordRow and save_record unchanged
core/crates/keepclone-sync/src/rejoin.rs:
  marks in the same transaction; the doc comment says what the rejoin
  owes and where it is settled
core/crates/keepclone-sync/src/apply.rs:
  apply_tombstone is pub(crate), documented as the step both a tombstone
  and the settled re-read run; behaviour unchanged
core/crates/keepclone-sync/src/pass.rs:
  apply_page clears the mark of every non-tombstone row before applying
  it; pull_to_drain settles on an empty page only (not the rail), in one
  transaction, before finish_pull; forgotten ids counted as received;
  module doc's step 4
core/crates/keepclone-sync/src/push.rs:
  push returns at once while any note is marked
core/crates/keepclone-sync/tests/support/fake_server.rs:
  collect_tombstones(), the backend's maintenance collection;
  answer_next_pull_without_moving(), the rail
core/crates/keepclone-sync/tests/rejoin.rs (new): twelve cases
core/crates/keepclone-core/tests/enrolment.rs:
  enrolling again after a collected purge, through the facade
core/crates/keepclone-core/tests/live_support/mod.rs:
  LiveAccount::enrol_again, the same device enrolled a second time
core/crates/keepclone-core/tests/live_convergence.rs:
  the wire case (#[ignore]), and the module doc
```

## Tests

```yaml
base d4517683:  1302 passed, 0 failed, 49 ignored
tip 2bbf9f71:   1316 passed, 0 failed, 50 ignored
                (+12 rejoin.rs, +1 enrolment.rs, +1 storage.rs; +1 live)
cargo fmt --check:                          clean
cargo clippy --all-targets -D warnings:     clean
cargo test -p keepclone-sync --test rejoin: 12 passed
grep gate lines:  the three sentences gone; awaiting_reread only in
                  store.rs' module doc and its four functions
cairn adr check:  no findings (as at the base)
```

Red at the base: six of `tests/rejoin.rs`' first eight (the log has each
and why); the other two are guards that pass on both sides (one copy
when the tombstone still arrives; a never-stored copy is kept). The
enrolment case and the live case were each shown red with
`await_reread` taken out of `rejoin`.

The four cases added in review each fail under the mutation they pin
(applied, run, reverted):

```yaml
push guard removed:        an_exit_flush_before_the_re_read_drains_sends_nothing
                           (and a_pull_stopped_on_the_rail_settles_no_mark)
the rail settles:          a_pull_stopped_on_the_rail_settles_no_mark
notes-only filter dropped: an_account_record_the_re_read_never_names_is_kept
clear only when applied:   a_note_named_only_by_its_own_echo_is_kept
```

A waiting row (`sync_waiting`) clearing the mark on its own cannot be
produced with the fake: a note's newest checkpoint is always readable,
so a waiting row always arrives beside a row of the note that applies or
is held.

**The live case**, green twice against a stack of my own, torn down
after. Not rerun for round 2: nothing under `src/` changed.

```sh
# maintenance.yml: services.backend.environment.
#   KEEPCLONE_SYNC_MAINTENANCECRON: "*/2 * * * * *"
WEB_PORT=9158 BACKEND_PORT=8158 docker compose -p keepclone-b158 \
    -f docker-compose.yml -f maintenance.yml up --build -d backend
cd core && KEEPCLONE_SERVER_URL=http://localhost:8158 cargo test \
    -p keepclone-core --test live_convergence \
    a_rejoin_after_a_collected_purge -- --ignored
docker compose -p keepclone-b158 down -v
```

The variable's name was confirmed on that stack: `printenv` in the
container, and the backend logging "dropped 1 orphaned cursor(s)" and
"collected 2 delivered tombstone(s)" seconds into the test.

No phone step: the plan names none, and nothing here reaches the shell.

## Documentation

```yaml
core/doc/architecture/sync.md:
  the tables (0002 to 0008, the column), the pass's steps 4 and 10, the
  trap "A rejoin finds a purge by absence, and only once the re-read
  drains", and "The live tests" (the new case; how to run the
  maintenance often: the property, its environment name, a second
  compose file of one's own)
core/doc/architecture/storage.md:     the migration list gains 0008
core/doc/architecture/account.md:     the rejoin row; "no reconciler"
                                      rewritten as what the rejoin marks;
                                      the revocation paragraph names the
                                      marks
doc/architecture/sync-loop.md:        the rejoin section says what the
                                      core does; the Dart-client and
                                      "not built" sentences are gone
doc/architecture/deletion.md:         the "not yet the core's" clause
                                      goes; why a collected tombstone's
                                      push cannot come from a live device
doc/architecture/scope-and-limits.md: "Reconciling a signed-out device"
                                      leaves the list
doc/adr/0003:  2026-09-26 revision: the mark is per note, the re-read
               resumes; names what of the 2026-08-12 entry stands
doc/adr/0013:  binds gains pass.rs and rejoin.rs; no revision
```

Left alone: `core/doc/slices/sync/sync.md` still says the sync tables
are "steps 0002 and 0003" (stale before this task, and not in its plan);
check.mjs' `SCHEMA_VERSION` (T091's, a boundary).

## Follow-up

### For the maintainer (escalated, not decided here)

- **The plan's Risk premise does not hold: the settings record is not
  always in a live account's log.** It is written only by a setting, the
  recovery-kit mark or labels. So a re-read that drains having named
  none of the stored notes — a server restored from an older backup, or
  an account whose every note was purged — ends every one of them:
  forgotten, or a copy where an edit is owed and the note is not in this
  device's trash. The plan said to bring this back rather than guard it.
  No guard was added: `doc/recovery.md` already says a rejoin "takes the
  restored log as the truth and drops what the log no longer mentions",
  and the old client did the same. If that sentence is still the
  intent, nothing is owed; if an empty re-read should be refused, that
  is a design question (a guard has to hold every mark and so every
  push, and the legitimate "every note purged" case looks the same).

### Findings to file

- **check.mjs' `SCHEMA_VERSION` is 7 and `LATEST_VERSION` is now 8**
  (`core/bindings/wasm/check/check.mjs:31`): the browser check's
  `migratedToLatest` fails until it moves. T091's to fix, not this
  task's (boundary).
- **ADR-0013's 2026-08-12 entry says "notes only" is expressed "by
  asking the domain rather than by naming notes in the sync layer"**;
  the core names the note type in `store::await_reread`. The sentence
  describes the old client; whether it should say so is an ADR wording
  question, not authorised here.
- `core/doc/slices/sync/sync.md` names the sync tables as "steps 0002
  and 0003", stale since 0004.

Already on the board, not re-filed: B162 (a note whose ack was lost
before the sign-out is not marked, and pushes), D028 (the maintenance
cron variable is documented nowhere and compose does not pass it; this
task documents how to run it for the live tests only).
