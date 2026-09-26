# B158 plan: forget on rejoin what the account deleted

Base: a556344. Written on option B below (a mark per note); the
maintainer's answer to "where the mark lives" is the one open point. If
it is A, steps 2-4 change as the fork section says and the rest stands.

# Analysis

## The mechanism today

```yaml
core/crates/keepclone-core/src/enrolment.rs:389-392:
  bind(): the database is bound to this account -> keepclone_sync::rejoin,
  its own transaction, before the settings id and the token are written
core/crates/keepclone-sync/src/rejoin.rs:22-33:
  cursor = 0, last_pull_at = None, SignedOut -> Ok. Nothing else; the
  doc comment (14-18) says no reconciler is needed
core/crates/keepclone-sync/src/pass.rs:241-265 pull_to_drain:
  page by page, each page applied and the cursor saved in one
  transaction (apply_page 296-329); stops on an empty page (drained)
  OR on a page that did not move the cursor (the rail), and runs
  finish_pull (last_pull_at) on both
core/crates/keepclone-sync/src/pass.rs:100-131, 148-165:
  the pass pulls before it pushes; the exit flush pulls first only when
  last_pull_at is not recent (after a rejoin it is None, so it pulls)
core/crates/keepclone-sync/src/apply.rs:216-238 apply_tombstone:
  fork::deleted_elsewhere (copy when a note owes an edit and is not in
  this device's trash), merge_deleted_into_adopted, queue_deletes_of_note,
  forget_record. Reached only by a tombstone row
```

So after a rejoin a note whose tombstone was collected is never named
by the re-read, stays in `sync_records`, and an owed edit for it is
sealed and pushed under its id.

## What the server does with that push (backend/, at a556344)

```yaml
SnapshotsRepository.kt:491 purgeDeliveredTombstones:
  deletes the tombstone row; the purge already deleted every version
SyncService.kt:90-97, 573-576:
  record_deleted only while a tombstone row exists; "A tombstone already
  collected refuses nothing"
SyncService.kt positionRefusal: no stored checkpoint -> no refusal
result: stored as a new record under the purged id. A checkpoint (the
  first seal of a note with no stored checkpoint, or the rule's next
  one) brings the note back on every device; a delta alone waits,
  unimported, on every other device and stays on the server
```

B116's refusal covers the tombstone that still lives; there the re-read
from 0 delivers the tombstone and B088's arm already copies and
forgets. B158 is only the collected case.

## What the old client did (frontend/, frozen reference)

```yaml
frontend/lib/sync/domain/rejoin_reconciler.dart:56-144:
  set difference: record_heads (every record this device knows the
  account had) minus what a drained re-read delivered = dead; each dead
  record to its domain with its newest owed payload; one transaction
  (92-108); only after a drained read (sync_engine.dart:200-222)
frontend/lib/sync/data/sync_repository.dart:290-316:
  the mark: one key-value row naming the account, written by enrolment
  (auth/data/database_local_account_data.dart:62-77), cleared inside
  the reconciliation's transaction
frontend/lib/sync/domain/sync_engine.dart:264-315:
  while marked the pull restarts at 0 on every attempt; the delivered
  set is in memory; nothing is pushed until a marked read drains
frontend/lib/sync/domain/sync_engine.dart:319-333:
  every non-deleted row counts as delivered, echoes included
```

## The questions the brief asked, answered

```yaml
1 which records are "not delivered" and safe to forget:
  notes (ADR-0013 2026-08-12: notes only) with delivered_version set
  (an import or an ack stored it) and not tombstoned, that no
  non-deleted row of the drained re-read named. A note made here and
  never stored has no delivered_version (apply.rs:515-540), nor does a
  copy a fork made (fork.rs:192-197): both push. Settings, labels and
  devices are never judged by absence
2 an owed edit of one: fork::deleted_elsewhere, as for a tombstone -
  a copy with copy_cause deleted_elsewhere, ranked first, its pictures
  sealed again, a notice; none for a note in this device's trash (r5)
3 the durable mark: set in rejoin's transaction with the cursor reset;
  cleared per page in that page's transaction; resolved in one
  transaction at the drain. A kill anywhere leaves either the marks or
  their resolution, never half (option B below)
4 B116: a tombstone that still lives is delivered by the re-read and
  B088's arm ends the note; a collected one is found here. The
  reconciliation runs inside pull_to_drain before finish_pull, so it
  precedes every push; the push also refuses to send while any mark
  stands, which covers the rail (a non-draining pull that still
  reaches the push)
5 the horizon: a neighbour. A device idle past ADR-0003 r5's 90 days is
  also past ADR-0040's 90-day horizon, so its re-read forks notes the
  account still has (fork::behind_horizon, a delivered row) while this
  task forgets the ones it no longer has (no row). Disjoint sets, one
  pull; neither mechanism changes
```

## B143 (sync_waiting) and the quarantine

A row counts as delivered when it arrives, whatever its import does:
applied, echoed (own seq or outbox retire), held in the quarantine,
waiting on history, let go by a cut. The marks are cleared in
`apply_page` before `apply_pulled` decides any of that, so neither
table can make a live note look deleted.

# Implementation Strategy

## The fork: where the mark lives (for the maintainer)

```text
SD  A: ADR-0003 as written (the old client's shape)

rejoin ─▶ meta row "rejoin reconciliation owed"  + cursor 0
pass: pull from 0 ALWAYS while marked; delivered set in memory
   page 1..k ─▶ ✗ network drops ─▶ next pass starts at 0 again
   page 1..n ─▶ drained ─▶ reconcile(delivered) + clear mark (1 txn)
push refused while marked

SD  B: a mark per note (recommended)

rejoin ─▶ every stored note with delivered_version: awaiting_reread=1
          + cursor 0                                  (1 txn)
pass: pull from the saved cursor, as always
   page i: rows applied, cursor saved, and every non-deleted row's
           record: awaiting_reread=0                  (1 txn per page)
   page 1..k ─▶ ✗ network drops ─▶ next pass resumes at k
   ... ─▶ drained ─▶ reconcile: each note still awaiting is ended as
                     a tombstone ends it                (1 txn)
push refused while any note awaits
```

```yaml
A:
  pros: no migration; the sentence ADR-0003 records stands; the old
        client's shape
  cons: an interrupted re-read starts over, so a large account on a
        poor connection may never drain in one sitting, and until it
        does nothing this device owes is pushed; every attempt
        re-downloads the log; pull_to_drain grows a "start at 0"
        override that fights the per-page cursor save
B:
  pros: the re-read resumes like any pull; the mark sits on the rows it
        is about, so a note made or copied after the rejoin can never
        carry it and a forgotten note takes its mark with it; no
        in-memory set to lose
  cons: migration 0007 (one column); ADR-0003's 2026-08-12 mechanism
        sentence ("the pull starts from the beginning each time") is
        revised, with its reasoning answered rather than dropped
recommendation: B. The reasoning ADR-0003 gives for restarting is that
  a resumed read would call what it skipped deleted; a mark cleared in
  each page's own transaction makes a resumed read as whole as an
  unbroken one, so the restart buys nothing and costs liveness
```

## The design (B)

```text
SD  a rejoin after a purge whose tombstone was collected

enrolment.bind ─▶ rejoin (one transaction)
   cursor 0, last_pull_at None, signed_out forgotten
   UPDATE sync_records SET awaiting_reread = 1
     WHERE type = note AND delivered_version IS NOT NULL
       AND tombstoned = 0
pass ─▶ quarantine, blob deletes, deletes (as today)
     ─▶ pull_to_drain
          each page (one transaction): for every row not deleted,
            awaiting_reread = 0 on its record; apply_pulled as today;
            cursor
          empty page (drained, not the rail):
            reconcile (one transaction), for each note still awaiting:
              the tombstone arm's body (copy if owed and not trashed,
              picture deletes, forget_record); counted received, id
              into received_records
          finish_pull
     ─▶ seal ─▶ gate ─▶ push (returns at once while any note awaits)
```

Shapes rejected on the way:

- A reconciler in `rejoin.rs` or in keepclone-core's enrolment: rejoin
  runs before any pull, and the evidence exists only after one.
- A new hold reason for an awaiting note's rows: a hold is reported to
  the shell as a row that could not be sent; this is a wait of a pass
  or two, and the whole-push guard is what ADR-0013 records.
- A separate `sync_rejoin` table of awaiting ids: the same fact as a
  column, plus a delete in `forget_record` and a join at the drain.
- Treating `!created_here` as "the account had it": every note not
  created here already has `delivered_version`; the column is the one
  fact, and it also covers this device's own notes once stored.

# Files to Modify

```yaml
core/crates/keepclone-storage/src/migrations.rs:
  0007: sync_records.awaiting_reread INTEGER NOT NULL DEFAULT 0
core/crates/keepclone-sync/src/store.rs:
  module doc's table; three functions - mark every stored note for the
  re-read, clear one record's mark, the notes still marked (and whether
  any is). RecordRow and save_record stay as they are: the upsert
  leaves the column alone, forget_record deletes it with the row
core/crates/keepclone-sync/src/rejoin.rs:
  mark in the same transaction; doc comment says what the rejoin now
  owes and where it is settled
core/crates/keepclone-sync/src/apply.rs:
  apply_tombstone's body becomes one function both the tombstone and
  the reconciliation call (its name and home are the executor's)
core/crates/keepclone-sync/src/pass.rs:
  apply_page clears the marks of every non-deleted row; pull_to_drain
  reconciles on a drained ending only, before finish_pull; module
  doc's step 4 names it
core/crates/keepclone-sync/src/push.rs:
  push sends nothing while any note awaits the re-read
core/crates/keepclone-sync/tests/support/fake_server.rs:
  a switch that collects every tombstone (the backend's collection once
  every cursor passed); module doc says so
core/crates/keepclone-sync/tests/rejoin.rs (new):
  the reproduction and the engine-level cases
core/crates/keepclone-core/tests/enrolment.rs:
  one case through Enrolment::enrol -> bind -> rejoin -> a pass
core/crates/keepclone-core/tests/live_convergence.rs:
  the wire case; needs a backend whose maintenance runs often
core/doc/architecture/sync.md:
  the tables (step 0007, the column), the pass's step 4, and a trap
core/doc/architecture/storage.md: the migration list (0007)
core/doc/architecture/account.md:
  "What a rejoin keeps": the "no reconciler, deliberately" paragraph
  rewritten to say what the rejoin marks and where it is settled
doc/architecture/sync-loop.md:
  228-245 rewritten: the core does it; the Dart-client sentence goes
doc/architecture/deletion.md: the "not yet the core's" clause goes
doc/architecture/scope-and-limits.md:
  "Reconciling a signed-out device" leaves the limits list
doc/adr/0003-opaque-per-device-tokens.md:
  a dated revision: the mark is per note and resumes (only under B)
doc/adr/0013-deletion-via-tombstone-and-purge.md:
  binds gains rejoin.rs and pass.rs; no revision (decision and
  reasoning unchanged)
```

# Task Checklist

1. **Reproduce, red at a556344.** Add the fake server's collection
   switch and `tests/rejoin.rs`' first case: a device holding notes A
   and B (both stored) and a note made offline; signed out; another
   device deletes A for good and the tombstone is collected; the device
   rejoins over its own database and passes to the end. Claims: A is
   gone, B stays, the offline note stays and is on the server. Second
   case: A owes an edit; claims: after the pass the server holds no row
   under A's id and the device holds a copy with a `deleted_elsewhere`
   notice ranked first. Both fail at the base; say how in the log.
2. **Migration 0007** and the store functions.
3. **Mark in `rejoin`**, in its one transaction.
4. **Clear per page** in `apply_page`, for every row that is not a
   tombstone, before it is applied.
5. **Factor the tombstone arm** so the reconciliation calls the same
   step; the tombstone's behaviour and its tests do not change.
6. **Reconcile on a drained pull** in `pull_to_drain`, one transaction,
   before `finish_pull`; nothing on the rail. Forgotten ids reach
   `received_records` and `PassMoved::received` as a tombstone's do.
7. **Guard the push** while any note awaits.
8. **The remaining cases** (see Tests). Then the core-level enrolment
   case, then the live case.
9. **Docs and records** (Files to Modify), including the trap and, if B
   stands, ADR-0003's revision. Grep the diff for "Dart client",
   "no reconciler", "not built", "not yet the core's" leftovers.
10. The done gate.

## Tests (claims, not recipes)

```yaml
keepclone-sync/tests/rejoin.rs:
  - a note the account purged while this device was away is forgotten
    on the rejoin's drained pull; one the account still has stays
  - a note made here while signed out, never stored, stays and pushes
  - an edit owed of a purged note comes back as a copy ranked first,
    deleted_elsewhere, and nothing is ever stored under the purged id
  - a purged note in this device's trash leaves no copy
  - a re-read interrupted part-way forgets nothing and pushes nothing;
    the pass that drains does both, having resumed rather than
    restarted (B)
  - a process ending between the drain and the reconciliation settles
    on the next pass (the marks survive a reopen)
  - a note whose row the re-read held in the quarantine or kept
    waiting is not forgotten
  - a copy a fork made before the sign-out and never stored stays
  - a tombstone the re-read still delivers ends the note once, with
    one copy (B088's arm and this one do not both copy)
keepclone-core/tests/enrolment.rs:
  - enrolling again into the same account after such a purge leaves the
    purged note off the account's notes and the kept one on it
keepclone-core/tests/live_convergence.rs (#[ignore]):
  - the first and third claims against the backend, the tombstone
    collected by its maintenance pass
```

# Boundaries

- **No wire or backend change.** The re-read from 0 is the evidence
  (ADR-0013); the server answers nothing new. Nothing under `backend/`
  moves; a fast maintenance cron for the live case is an environment
  setting of one's own stack, not a code change.
- **`frontend/` is read-only** (the frozen reference).
- **The tombstone arm's behaviour is unchanged**: B088/B116's tests in
  `keepclone-sync/tests/notes.rs` and `attachments.rs` and
  `keepclone-core/tests/application_rows.rs` stay green untouched.
- **Account records are never judged by absence**: no settings, labels
  or devices record is marked or forgotten here (ADR-0013 2026-08-12,
  ADR-0027 §3).
- **`RecordRow` and `save_record` do not grow the column**: the mark is
  written and read only by the three store functions, so no other
  writer of a record can set or clear it by accident.
- **`enrolment.rs` does not change**: the rejoin stays one call from
  `bind`, and the marking is inside it.
- **No hold reason, no status field, no application-API event** is
  added: a forgotten note leaves the views as a tombstoned one does,
  and a copy's notice is B088's.
- **`core/bindings/wasm/check/check.mjs`'s `SCHEMA_VERSION`** is
  `T091`'s; 0007 widens that gap, which is recorded there, not fixed
  here.
- `pull_to_drain`'s rail and cursor rules, `finish_pull`, and the exit
  flush's `pulled_recently` window stay as they are.

# Definition of done

```sh
cd core && cargo fmt --check                            # clean
cd core && cargo clippy --all-targets -- -D warnings    # clean
cd core && cargo test                                   # all green
cd core && cargo test -p keepclone-sync --test rejoin   # the new cases
grep -n "specified by the Dart client" doc/architecture/sync-loop.md
                                                        # nothing
grep -n "There is no reconciler" core/doc/architecture/account.md
                                                        # nothing
grep -n "Reconciling a signed-out device" doc/architecture/scope-and-limits.md
                                                        # nothing
grep -n "awaiting_reread" core/crates/keepclone-sync/src/store.rs
                                                        # the functions
cairn adr check                                         # no new finding
```

By hand, and recorded in the result: the new `live_convergence.rs`
case green against a stack of one's own (`backend/README.md`) whose
backend runs its maintenance every few seconds (`keepclone.sync.
maintenance-cron`, whose environment form under Spring's relaxed
binding is `KEEPCLONE_SYNC_MAINTENANCECRON`; the executor confirms the
name against the stack it starts, and says how in `doc/toolbox.md`'s
live-test row or `sync.md`'s "The live tests"), per
`doc/toolbox.md`'s live-test row. Never the shared stack.

# Risks

- **A note whose ack was lost before the sign-out** has no
  `delivered_version` though the server stored it; if it is then
  purged and collected, it pushes and comes back. The old client had
  the same gap (heads from applies and acks). Filed as a finding, not
  fixed here; shows as a stored row under a purged id.
- **A drained re-read that delivered nothing** (a server fault) would
  forget every stored note. The settings record is always in a live
  account's log; if the executor finds a path where it is not, stop and
  bring it back rather than guard it silently.
- **Double copy**: a tombstone still in the log and a mark on the same
  note. The tombstone forgets the note (and its mark) before the drain,
  so the reconciliation never sees it; the test above pins it.
- **The live case needs collection to run**: the device's server cursor
  has to be dropped (revocation, then the maintenance pass) before the
  tombstone goes. If the backend cannot be made to collect in the
  test's time, the case is marked so in the result and the fake
  server's case stands; the wire itself is unchanged.
- **F151** will move the pull's per-page step; the reconciliation is
  one transaction at the drain and the mark-clear lives in the page's
  transaction, which is what F151 has to keep.
