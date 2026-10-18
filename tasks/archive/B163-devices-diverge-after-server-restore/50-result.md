# Result — B163

Branch `fix/B163-devices-diverge-after-server-restore`, cut from
`a2fa11cf`, rebased onto `0324aafd`. Tip `d1cc4349`.

## For the maintainer to read

**ADR-0045** — `doc/adr/0045-a-restored-log-is-found-by-its-identity.md`:
*A server restored from an older backup is found by its log's identity,
and every device puts back what it holds.* Drafted under RFC023 (option a
and its three recommendations); refines ADR-0012 and ADR-0013, each of
which gained a 2026-10-18 revision entry, and cites ADR-0003. `built:
partial` — pictures added after the backup are not sent again (B231).
r3 and r4 are recorded as your preferences.

## Commit

Committed by this session under the lead's permission (the brief took
over the commit and the status changes; no `roady task` command was run):

```text
a905fa8c doc(adr): record how a restored server is found and put right
7663fe13 fix(sync): keep devices in step after the server is restored

         Closes B163
d1cc4349 fix(sync): record no successful sync for a flush that met a restart
```

Rebase: from `a2fa11cf` onto `0324aafd` (B045, B126, D040), no
conflict; the gates below were run again after it.

## Summary

A device signed in across a restore kept its place above the restored
end and silently missed what others pushed; notes written since the
backup lived only on devices. Now every `/sync/` call names the log's
identity (`Keepclone-Log-Id`) and the highest position the device heard
(`Keepclone-Log-Seen`). The backend checks both before the call, in a
transaction of its own: another identity, or a position above
`last_seq`, is refused `409 log_restarted` with the current identity —
the second after replacing it under the account lock. The core reads
that answer once (`http.rs`), restarts in one transaction (`restart.rs`,
`store::restart_log`), reads the log again from 0 in the same pass and,
once drained, seals a put-back checkpoint of every live record.

Where to look first: `LogIdentityCheck.kt` (the verdict and its own
transaction), `SyncController.kt` (headers, positions, the 409), core
`restart.rs` + `store::restart_log` (what a restart clears), `seal.rs`
(the put-back is a checkpoint; none while checkpoints are forbidden).

## Acceptance Criteria

| Criterion | Evidence | What it showed |
|---|---|---|
| A device signed in across a restore receives every row another device pushes after it | `restore.rs` `a_device_signed_in_across_a_restore_receives_what_is_pushed_after_it`; live `live_restore` | passes; at the base core it fails ("the server answered 409", and with the restore losing one row the row is silently missing) |
| A note or edit the restore lost is back after that device's next drained sync, and reaches a device signed in afterwards | `restore.rs` `a_note_the_restore_lost_is_put_back_…`, `a_push_answered_log_restarted_…`; `live_restore` asserts the note gone from the log after `pg_restore` and back after the passes | fails with no put-back owed (mutation) |
| A second device finds it, even when the log has grown past its old position | `restore.rs` `a_second_device_finds_the_restore_after_the_log_passed_its_place` (asserts `last_seq` above the tablet's old place first); backend `a call naming the old log is refused once the log has grown past it` | fails without the identity header (core) and with the identity minted inside a thrown transaction (backend) |
| No write after a restore is based on a position from before it | backend `a refused push stores nothing, spends no sequence and compacts nothing`, `a refused delete drops nothing and leaves no tombstone`, `a pull from beyond the restored end…` (device cursor stays at the restored end); core `a_note_deleted_here_before_the_restart_comes_back_rather_than_purged` (delete sent with `applied_seq=0`, no tombstone, note back) | core case fails when the restart keeps `applied_seq` |
| A server restarted without a restore makes no device read again | `restore.rs` `no_device_reads_the_log_again_when_nothing_was_restored` (4 rounds, 0 refusals, identity unchanged); backend `calls without the headers, or inside the current log, go on as before`; the existing 1943 core and 214 backend tests all pass with the fake and the server checking every call | — |
| The rule is recorded, and recovery and operator docs say what a restore does | ADR-0045; `doc/recovery.md` "What if I lose the server?"; `doc/security.md` "For people running this" and Integrity; `backend/README.md` "Backing up, and restoring from a backup"; `cairn adr check` no findings | — |
| Core and backend gates clean | see Tests | all green |

The plan's other claims: a device behind the restored end with own rows
above it (`a_device_behind_the_restored_end_…`, fails without Seen and
without the ack raising it); a push, delete or fetch answered
`log_restarted` (`a_push_…`, `a_delete_answered_…`, `a_fetch_answered_…`
— no hold, no refetch, the re-read follows; fail when the 409 is read as
a refusal); a rejoin cut across by a restart (`a_rejoin_cut_across_…`,
fails when the marks are kept); a restart cut off part-way
(`a_re_read_cut_off_part_way_…`: nothing pushed before the drain, then 4
pulls from the saved cursor, not 6 from 0); two calls with the same
evidence (`two devices finding the same restore at once…`, deterministic
through a seam on `lockAccount`; fails without the re-check under the
lock).

## Changes

```yaml
backend:
  V6__sync_log_identities.sql:   sync_log_identities, one row per account
  LogIdentitiesRepository.kt:    currentOrCreate, current, replace
  LogIdentityCheck.kt:           the verdict, @Transactional on its own;
                                 LogRestartedException (no id in its message)
  SyncController.kt:             reads both headers and each call's highest
                                 position, checks before the service; pull
                                 answers log_id; 409 log_restarted, 400
                                 log_seen_invalid, own handlers
  SyncService.kt:                docs: pull and positionFault after a restore
  dto/SyncDtos.kt:               header names, LOG_RESTARTED, LOG_SEEN_INVALID,
                                 PullResponse.logId
  config/SecurityConfig.kt:      both headers on the CORS allow list
  tests:                         RestoredLogApiTest (9, new); ApiTestClient
                                 names a log, purgeRecordAppliedThroughNewest
                                 replaces APPLIED_EVERY_ROW; CorsApiTest and
                                 CheckpointCompactionApiTest updated
  tool/smoke_test.py:            section 11b; preflight asks for both headers
core:
  keepclone-storage migrations:  0013 - sync_cursor.log_id, log_seen (seeded
                                 from cursor), sync_records.put_back_due
  keepclone-sync wire.rs:        header names, LOG_RESTARTED, PullResponse.log_id
  http.rs:                       log_request; Exchange::LogRestarted read in
                                 record_answer_of
  restart.rs (new):              restart_log, log_restarted; the module doc
  store.rs:                      CursorRow.log_id/log_seen/heard; restart_log,
                                 owes_put_back, put_back
  pass.rs, push.rs, fetch.rs:    every site handles LogRestarted; Seen heard
                                 on a page and an ack; identity taken from a
                                 page when none is held
  seal.rs:                       put-back forces a checkpoint; none sealed
                                 while checkpoints are forbidden
  rejoin.rs:                     doc - identity and Seen kept
  blobs.rs:                      test fixture only (rewind past step 13)
  tests:                         restore.rs (11, new), fake server identity,
                                 check and restore switch, storage step test,
                                 keepclone-core live_restore.rs (new, ignored)
```

**An exit flush that meets the restart records no successful sync**
(the lead's decision (b)). No existing `PassOutcome` fits without saying
something false, so it still ends `Completed`; the restart sets
`PassMoved.drained` back to false, since a drain before it read the lost
log, and the shell's `record_pass` takes a Completed flush that neither
drained nor sent as one that asked the server nothing. Pinned by
`an_exit_flush_that_meets_the_restart_reports_no_drain_and_nothing_sent`,
which failed on `drained` before the change.

The `blobs.rs` fixture edit is accepted by the lead (decision (a)).

## Tests

After the rebase onto `0324aafd`:

```yaml
backend ./gradlew test --rerun-tasks: 223 tests, 0 failures (base 214)
core cargo fmt --check:           clean
core cargo clippy --all-targets -- -D warnings: clean
core cargo test --no-fail-fast:   1958 passed, 0 failed, 63 ignored
                                  (base 1943 / 0 / 62, before the rebase)
restore.rs x20:                   20 x 12 passed
cairn adr check, cairn arch check: no findings
live, own stack keepclone-b163, maintenance every 2 s (before the
rebase; the wire has not changed since):
  smoke_test.py:                  119/119
  live_sync / convergence / account / session / attachments: 5/20/6/2/4 passed
  live_restore:                   1 passed (fails with no put-back owed)
  stack taken down with -v
```

No phone step: the shell does not change.

## Documentation

Updated: `doc/architecture/wire-contract.md` (new section, two position
sentences), `doc/architecture/sync-loop.md` (a restored server; the
rejoin keeps identity and Seen), `doc/recovery.md`, `doc/security.md`,
`core/doc/architecture/sync.md` (tables, the pass, a new trap section,
the live tests), `core/doc/architecture/storage.md` (step 0013),
`backend/doc/slices/sync/sync.md`, `backend/doc/architecture/api.md`,
`backend/doc/architecture/persistence.md`, `backend/README.md` (backup and
restore), `doc/toolbox.md` (a `live_restore` row; the smoke row).
Left alone: `doc/adr/0024` (its "a restore from backup lost" row case
still holds for a row another device wrote), `mobile/`, the bindings.

## Follow-up

- B231 (filed by the lead) — pictures added after the backup.
- B230 — a put-back on a large account is that large push.
