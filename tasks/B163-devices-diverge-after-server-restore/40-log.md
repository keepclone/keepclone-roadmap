# Log — B163

- 2026-10-13 prepared from main d4d93c9b under a lead, up to a fork the maintainer decides (SIGNAL): which side detects a restore from an older backup, and over what wire change. The preparer recommends option A (a per-account log identity the server mints, two request headers, a 409 log_restarted refusal); it binds future clients and needs a new ADR, so the lead holds the task in backlog and opens an RFC. Pictures added after the backup are out of this task (veto row 15); the lead files that as its own task.
- 2026-10-17 lead: the maintainer accepted RFC023 option a with the three recommendations: the per-account log identity on the wire, put back what a device holds, a restore is supported and documented, a new ADR. The plan was written for it and stands; description's open questions closed as decided; ai_confidence 3 -> 4. Stays at backlog; needs a slot, no re-preparing.

## Execution (2026-10-18, under the lead, slot agent3, branch from a2fa11cf)

Assumptions of the Definition of done, checked at a2fa11cf before the first edit:

```yaml
newest_migrations:      held - backend V5__attachment_blob_deleted.sql, core MIGRATIONS ends at 0012
maxSeq_reads_last_seq:  held - SnapshotsRepository.maxSeq selects accounts.last_seq; nothing lowers it
                        (nextSeq only increments; Account.lastSeq is a JPA field saved by RegistrationService only)
every_sync_call:        held - SyncController maps exactly push, pull, records/{id} DELETE, records:fetch,
                        snapshots:purge; the core never calls snapshots:purge (grep)
request_builder:        partly - http.rs `request` builds every call's headers, blob calls included; but
                        `record_request` is &self and cannot read the cursor row. Added `log_request`
                        (&mut self, fallible) for the /sync/ calls; /account/storage keeps record_request
passoutcome_syncerror:  held - nothing new needed in either; a second restart in one pass reuses
                        SyncError::UnexpectedStatus { 409 }
own_sequences:          held - only on SyncEngine, in memory
gen_random_uuid:        held - Postgres 17 (compose and Testcontainers), and V1 already calls it
```

- Base gates at a2fa11cf: core `cargo test --no-fail-fast` 1943 passed, 0 failed, 62 ignored; backend `./gradlew test` 214 tests, 0 failures.
- The first restore case at the base core (fake server with the restore switch): with the restore losing one row and a new device pushing one, the tablet's Seen equals the new end - the hole the plan names - and the base silently misses the row ("no note ..."); with two rows lost the base fails with "the server answered 409". The case was reshaped to the second.
- Deviation: a third column, `sync_records.put_back_due`, in core step 0013. Without it the put-back is not a checkpoint: a pulled checkpoint sets has_checkpoint during the re-read, the policy then seals a delta from nothing (mutation run showed `delta`). Kept off RecordRow, as awaiting_reread and push_unanswered are. The step also seeds log_seen from the cursor.
- Deviation: `blobs.rs` changed in its test module only - the fixture that rewinds a file to step 9 must drop step 13's columns, as it drops step 12's. No line of picture behaviour moved; Boundary "transfer.rs and blobs.rs untouched" read as about pictures (row 15). Signal to the lead.
- Deviation: the live case is `core/crates/keepclone-core/tests/live_restore.rs`, its own binary, not a case in live_convergence.rs: pg_restore puts back the whole database, and live_convergence's tests run in parallel threads on the same server. It reads the db container from KEEPCLONE_DATABASE_CONTAINER and runs pg_dump/pg_restore through `docker exec`; doc/toolbox.md has its own row.
- Backend tests: `APPLIED_EVERY_ROW = Long.MAX_VALUE` is now a restore signal (a delete's applied_seq above last_seq). Replaced by `ApiTestClient.purgeRecordAppliedThroughNewest`, which names the newest seq a fetch of the record answers. `CheckpointCompactionApiTest`'s "a checkpoint naming rows the log does not hold" now expects the whole push refused log_restarted.
- Backend: a malformed `Keepclone-Log-Seen` is 400 `log_seen_invalid` (not in the plan; a header must be read somehow); a malformed identity is compared as text and is simply another identity.
- Exit flush meeting log_restarted ends `PassOutcome::Completed` (row 13, row 14 forbid a new outcome); its seal leaves every put-back owed while no checkpoint may be written.
- Dead end: the first backend race test ran 8 parallel pulls; with the lock re-check removed it still passed (no overlap in practice). Replaced by a seam on SnapshotsRepository.lockAccount that runs the second call to its end before the first takes the lock; it fails without the re-check.
- Mutations run, each reverted (diff checked clean after): core - Seen header dropped (5 restore cases fail), identity header dropped (1), rejoin marks kept (1), no put-back owed (6), applied_seq kept (1), log_restarted read as a refusal (10), ack not heard (4), exit flush seals put-backs (1), put-back not forced to a checkpoint (1); live - no put-back owed (live_restore fails "and it is put back"); backend - identity minted inside a thrown transaction (3 RestoredLogApiTest cases fail), lock re-check removed (1).
- Live, own stack keepclone-b163 (:8163/:9163, maintenance every 2 s), from this branch: smoke 119/119; live_sync 5, live_convergence 20, live_account 6, live_session 2, live_attachments 4, live_restore 1, all passed. A first live run without the maintenance cron failed only the collected-purge case, as its doc says. Stack taken down with -v.
- restore.rs ran 20 times: 20 x 11 passed.
- Committed on the branch under the lead's permission: 9251dcde doc(adr), ccdcbb28 fix(sync) (Closes B163). Tip ccdcbb28.

## The lead's decisions (2026-10-18)

- (a) The fixture-only edit in `blobs.rs` is accepted: the boundary means picture behaviour, which did not change. The lead's decision.
- (b) An exit flush that meets `log_restarted` must not leave a false "successful sync". Checked first: the shell (`keepclone-core` `record_pass`) records a Completed flush only when it drained or sent; the push-first case therefore already records nothing, but a flush whose pull drained the old log and whose push then met the restart did record one - the new case `an_exit_flush_that_meets_the_restart_reports_no_drain_and_nothing_sent` failed on `drained`. No existing PassOutcome fits without saying something false (Unreachable, ServerUnavailable) and a cancel ends with no outcome at all, so the outcome stays Completed and the restart sets `PassMoved.drained` back to false: the drain read the lost log. The case now passes; committed as its own `fix(sync)` commit naming B163 in its body.
- Rebased onto 0324aafd (B045, B126, D040): no conflict, no colliding ADR number or migration. New tip e5990781 (22ae32f0 doc(adr), 4a24c809 fix(sync) Closes B163, e5990781 fix(sync)). Gates after the rebase: fmt and clippy clean; core `cargo test --no-fail-fast` 1958 passed, 0 failed, 63 ignored; restore.rs 20 x 12 passed; backend `./gradlew test --rerun-tasks` 223 tests, 0 failures. Live not rerun: the wire did not change. Slot left detached at e5990781.
- 2026-10-18 lead, review round 1: exit back (2 findings in ADR text: ADR-0012:108 'never reused' held only within one log; ADR-0045:259-261 named the transition; nit: the smoke test's last identity check passed with no identity). Fixed by the lead in agent1 as a fourth commit db68e9bd on the branch (two sentences, one smoke assertion); the result's tip updated by the lead; reviewer re-checks. Gates, six mutations and the live case rerun by the reviewer on its own stack; every check could run.
- 2026-10-18 lead, review round 2: exit accept (0 findings) at db68e9bd. Then rebased clean onto c47e20b6 by the lead (B056 landed; no shared file), tip d1cc4349 (a905fa8c, 7663fe13, b9377683, d1cc4349); hashes in the result updated by the lead; the reviewer reruns every suite at the new tip.
- 2026-10-18 lead: suites rerun at d1cc4349 by the reviewer: core 1967 passed, 0 failed, 63 ignored; backend 223 tests, 0 failures. Accepted.
