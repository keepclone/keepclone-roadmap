# B182 — result

## Commit

Committed under the lead's passed-on permission, on
`fix/B182-a-delete-never-wipes-a-restore` at `387c3d16`, on main's
`a9ad5609`:

```text
fix(sync): refuse a delete over a restore its device never saw

A device deletes a note from itself at once and sends the DELETE with a
later pass; a restore another device pushed in between was among the
rows the server dropped, with no copy anywhere.

The DELETE now names applied_seq, the newest row of the record its
device applied, and the server refuses it record_changed while the
record holds a live row above it. The core keeps each state of a
record's way out as a row, fetches a refused record back as the account
has it, and keeps a note's picture deletes until its own is taken.
Migration step 0009 holds the two seqs and what a delete waits on.

The fake server's purge now answers as the backend's does, which is
T081's work.

Closes B182
```

Steps the lead's brief took over: the status changes (`roady task start`
and `roady task review` were not run), the commit (made here, as the
brief allows), and the store commit (this file and the log are left
uncommitted for the lead).

## Summary

`DELETE /sync/records/{recordId}?applied_seq=n` is refused 409
`record_changed`, dropping nothing, while the record holds a live row
above `n`; a missing or malformed `n` is 400 `applied_seq_invalid`. The
core names the newest row it applied, below the lowest row it held or
kept waiting, and keeps each state of a deleted record as a row:
[deleted here] (tombstoned, no document) and [fetch owed] (tombstoned,
`refetch_due`). A refusal fetches the record back and applies it as one
never held, counted as received, with no notice. A note's picture
deletes wait on its record's delete (`blob_deletes.waits_on`) and go in
the same pass once it is taken. Where to look first: `store.rs`
(`delete_here`, `delete_names`, `raise_applied_seq`), `pass.rs`
(`record_delete_answered`), `fetch.rs` (`fetched`), `apply.rs`
(`apply_pulled`'s drop and the raises), `push.rs` (`record_ack`), and
`SyncService.purgeRecord` with the two refusals `SyncController` maps
itself (ADR-0025: nothing points into `sync/`). A note deleted while it
still owes a fork's refetch names 0, so its delete is refused and the
note fetched back once.

V1-V14: all taken as written, with these changes (each argued in
`40-log.md`): V3 and V4 are kept in two columns (`applied_seq`,
`unapplied_seq`) rather than one, so V4 needs no "not capped" test; V7's
owed picture deletes go in the same pass, by a second blob-delete stage
after the record deletes; a row an account record's cut let go also
raises `applied_seq`; a record fetched back keeps `created_here`.

## Acceptance Criteria

- **Two devices, A owes a delete, B restores, A refused and fetches back,
  with pictures** — `application_delete_race.rs`
  `a_delete_forever_raced_by_a_restore_leaves_the_note_on_both_devices`
  and `a_sweep_raced_by_a_restore_leaves_the_note_on_both_devices`: one
  DELETE sent, every row live, the note in both Notes views and neither
  Trash view, both pictures on the account and on both devices (none
  missing), one of them a picture whose only copy was A's when it
  deleted (and A ran a transfer, the free, while the delete was owed).
  With the fake purging unconditionally, as the base server does, both
  fail.
- **The same across an exit flush** — the two `..._owed_across_an_exit_flush_...`
  tests: Background sends no DELETE (asserted), Foreground and a sync
  end as above. Red under the unconditional fake.
- **Back where the account has it, no notice** —
  `the_note_comes_back_as_a_restore_pulled_would_with_no_notice`: A's
  `Note` equals a fresh third device's, which only pulled; A has no
  notices. `deletes.rs`
  `a_note_a_refused_delete_brought_back_counts_as_received`: received
  ≥ 1 and the id in `take_received_records`. Both red under the
  unconditional fake.
- **A held newer row refuses the purge (B187's)** — `deletes.rs`
  `a_delete_over_a_row_held_in_the_quarantine_is_refused`: the DELETE
  went, every row is still live. Nothing more is asserted about what A
  shows. Red under the unconditional fake.
- **An unraced delete purges at the next pass; old tests green** —
  `deletes.rs` `a_delete_nobody_raced_purges_the_note_at_the_next_pass`,
  `a_delete_after_this_devices_own_edit_names_that_edit_and_is_taken`,
  `application_delete_race.rs` `a_delete_forever_nobody_raced_still_purges_the_note_and_its_pictures`;
  every existing delete-forever, sweep, purge and attachment test is
  green (`cargo test` 1492 passed, 0 failed). None relied on the fake's
  old tombstone; one, `application_trash_sweep.rs` `deletes_sent`,
  compared the whole request path and now strips the query.
- **A retry answered as already deleted, and a fetch finding the note
  deleted, end it with no retry and no error** — `deletes.rs`
  `a_retried_delete_answered_as_already_deleted_ends_the_note` (the
  answer lost, the retry answered 0, one tombstone, nothing owed after),
  `a_fetch_that_finds_the_note_deleted_ends_it_with_no_retry` and
  `a_fetch_that_finds_nothing_left_of_the_note_ends_it_with_no_retry`
  (outcome Completed, the next pass sends neither a DELETE nor a fetch).
- **A stop in each state resumes to the uninterrupted end** — `deletes.rs`
  `a_stop_with_the_delete_owed_...`, `..._delete_out_...`,
  `..._deletes_answer_lost_...`, `..._fetch_owed_...`, `..._fetch_out_...`:
  each drops the engine at that point, reopens the same database file,
  and ends with the note back on both devices, live on the account, no
  notice, nothing held. Red under the unconditional fake.
- **The named seq never passes a row the device lacks, a fork's reset
  included** — `deletes.rs`
  `a_delete_before_a_forks_refetch_lands_is_refused_and_the_note_returns`:
  forked, a later row applied, the refetch cut off, then deleted; the
  DELETE names 0, is refused, and the note comes back. Without the fix
  it names the later row (4) and the purge is taken.
- **The backend** — `SyncApiTest`: `a delete naming the newest live row
  drops every row and tombstones`, `a delete naming a seq below a live
  row is refused and drops nothing` (409 `record_changed`, both rows
  still there, no seq spent), `a sibling's push between the deleter's pull
  and its delete is what refuses it`, `a delete without an applied seq
  is refused as invalid` (missing, `-1`, `forty`), and `purging is
  idempotent` (the retry is 200, 0, no second tombstone). The ceiling is
  never asked: `StorageCeilingApiTest` `an account at its limit can still
  purge, delete and rewrap` stays green. `./gradlew test`: 211 tests,
  0 failures, over Postgres. On the base these fail: the base deletes
  over a newer row and has no 400.
- **Docs** — `wire-contract.md` has the heading "A record's delete is the
  one write refused over a newer row" with the parameter, the codes and
  the retry; `deletion.md` "Purging"; `core/doc/architecture/sync.md`
  has "A note's delete is stored state, not a step of the pass" with a
  `trap:` block binding `pass.rs`, `checked.rs`, `apply.rs`, `fetch.rs`
  and `blobs.rs` (`cairn context .../blobs.rs` lists it), saying why the
  pictures wait; ADR-0018, ADR-0013 (without the r4 sentence, RFC001) and
  ADR-0014 gained their revisions; `cairn adr check` and `cairn arch
  check`: no findings.

Can-fail evidence beyond the unconditional fake: removing the cap turns
`a_delete_over_a_row_waiting_below_an_applied_one_is_refused` red; a raise
on any ack turns `a_delete_while_its_own_row_is_out_is_refused_over_a_row_between`
red; no ack raise turns five `deletes.rs` tests and `record_steps.rs`
`a_note_deleted_while_its_rows_are_pushed_is_gone_after_the_next_pass`
red. Each mutation was reverted before the commit.

## Changes

```yaml
backend:
  SyncController.kt:   applied_seq read as text; 400 when not a number ≥ 0;
                       its own handlers map the 409 and the 400
                       (config/ is unchanged: ADR-0025)
  SyncService.kt:      purgeRecord refuses over a live row above the seq;
                       the two exceptions
  SnapshotsRepository.kt: holdsLiveRowAbove (seq and deleted only)
  dto/SyncDtos.kt:     APPLIED_SEQ, RECORD_CHANGED, APPLIED_SEQ_INVALID
  tests:               ApiTestClient.purgeRecord takes the seq
                       (APPLIED_EVERY_ROW where the claim is not the
                       refusal); four new SyncApiTest claims
  tool/smoke_test.py:  the DELETEs name their seq; the refusal, the take
                       after it, and the 400
core:
  keepclone-storage migrations.rs: step 0009 (applied_seq, unapplied_seq,
                       blob_deletes.waits_on)
  keepclone-sync store.rs: the columns, delete_here (a note owing a fork's
                       refetch names 0), delete_names, deletes_owed,
                       raise_applied_seq, is_tombstoned,
                       owe_fetch_of_deleted; refetch reads both states
  checked.rs, account_records.rs: both deletes through delete_here
  blobs.rs:            waiting deletes: queue, owe, drop; the free counts
                       them as owed
  apply.rs:            the raises; a row of a deleted record dropped;
                       apply_tombstone owes the waiting deletes
  push.rs:             a contiguous ack raises, deleted records included
  pass.rs:             the seq on the DELETE; the answer's three outcomes;
                       a second blob-delete stage after step 3
  transfer.rs:         the blob-delete stage knows what follows it
  fetch.rs:            a refused record forgotten and applied as new, in
                       the fetch's one transaction; counted as received
  http.rs, wire.rs:    a refusal carries its body's code; the parameter
  fork.rs, engine.rs, keepclone-core notes.rs: doc comments
  tests:               deletes.rs (18), application_delete_race.rs (6),
                       the V14 test in account_records.rs, the step-8
                       migration test, live_convergence.rs's live case;
                       fake_server.rs answers as the backend (T081)
docs:                  wire-contract, deletion, sync-loop, history,
                       security, versioning, toolbox; backend api.md,
                       slices/sync/sync.md, slices/config/config.md (the
                       one refusal not mapped there); core sync.md,
                       attachments.md, application-api.md; ADR-0013,
                       ADR-0014, ADR-0018
```

## Tests

```yaml
core:     cargo fmt --check clean; cargo clippy --all-targets -D warnings
          clean; cargo test --no-fail-fast 1492 passed, 0 failed,
          55 ignored (on a9ad5609)
repeated: deletes.rs (with the fork case) and account_records.rs, and
          application_delete_race.rs with application_trash_sweep.rs,
          20 runs each, all green
backend:  ./gradlew test, 211 tests, 0 failures
live:     a stack of my own built from the rebased tree (keepclone-B182,
          8182/9182, maintenance every 2 s): smoke_test.py 115/115 checks passed; live_sync 6,
          live_account 4, live_convergence 20 (the new case among them),
          live_session 2, live_attachments 5 — 37 passed, 0 failed;
          stack taken down with -v
not run:  Flutter, wasm, bindings, device (nothing under mobile/ or
          bindings/ changed)
```

## Documentation

Updated as listed under Changes. Left alone: ADR-0013's rationale
entries, ADR-0016's endpoint table and ADR-0027 (Boundaries); ADR-0025
and `backend/doc/architecture/slices.md`, whose "nothing points into
`sync/`" holds as written; `deletion.md`'s "the purge is garbage collection"
paragraph, which predates this task and still holds for convergence.

## Follow-up

- **T081** is done by this change (V11); the lead deprecates it at the
  accept.
- **B187** keeps what a device shows and says of a note whose held row
  refused its delete; no test pins it here.
- Not filed, for the lead to weigh: a picture's delete waits on one note
  (`blob_deletes` keys on the address). If two notes ever named one
  address — ADR-0014 §4 re-seals a copy's pictures so that they do not —
  and both were deleted here, with only the first refused back, the
  second's accepted delete would owe the address and take the picture
  the returned note shows. Only reachable where §4 already failed.

## Noticed

- `backend/CLAUDE.md` and ADR-0035 §4 name a `records:purge` endpoint
  that does not exist; the call is `DELETE /sync/records/{recordId}`.
- `backend/doc/slices/config/config.md` says config has "seven edges";
  the registry lists four slices.
