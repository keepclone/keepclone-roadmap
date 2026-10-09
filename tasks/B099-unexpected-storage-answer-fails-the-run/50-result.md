# B099 result

Branch `fix/B099-unexpected-storage-answer-fails-the-run`, cut from
`2c8dc2aa`, tip `d56531b7761241027f8903159f2d54feac372daa`.

Taken over by the lead: `roady task ready`, `roady task start`, the
commits (permission passed for the task branch; four commits, made
here), and `roady task review` (not run here).

## Commit

Committed on the branch, as the lead asked:

```text
d56531b7 test(sync): pin that a storage read this device cannot save still errs   (review round 1)
77b0c679 test(core): say what the large test picture is for now
7ab9f53a fix(sync): let the transfer go on when the storage read answers oddly   (Closes B099)
a3dda919 test(core): let a test make this device's storage refuse a write
```

## Summary

- `SyncEngine::storage_answered` (`keepclone-sync/src/push.rs`): an
  answer whose status no record call reads (`UnexpectedStatus`) now
  changes nothing and the pass goes on, like every other answer without
  a figure. One rule for the three callers (the transfer's read after a
  507, a full account's room read, the read after an `account_full`
  push). 401 and 426 are still recorded; a storage fault still errs.
  `record_answer_of` and `blob_answer` are unchanged.
- A test-only storage fault
  (`keepclone-storage/tests/support/storage_fault.rs`): a second
  connection over the device's file adds a trigger that aborts one
  chosen write, optionally for one address. It refuses the note index
  tables by assertion. Included by `#[path]` into both test supports;
  the core's gains `TwoDevices::shell_over_a_file`.
- B092's refused-transfer tests move onto the fault; one new test shows
  a picture that landed before a fault is still announced, and one
  shows a storage fault inside the read still ends the pass in an error.

Where to look first: `push.rs` (the rule), `storage_fault.rs`, the
"a refused transfer" section of `keepclone-core/tests/application_sync.rs`.

## Acceptance Criteria

1. **An unrecognised status on the storage read changes nothing.**
   S1 `a_storage_read_answered_with_an_unread_status_lets_the_downloads_go_on`
   (sync `attachments.rs`): after a 507 and a 418 read, the pass ends
   `Completed`, downloads the owed picture, the account stays `Full` and
   the refused picture `Pending`. Red on the base (`Err(UnexpectedStatus
   { status: 418 })`, `B099-s1-red.txt`). Record pass: S2
   `a_room_read_answered_with_an_unread_status_still_sends_the_checkpoint`
   (the queued deltas go as one checkpoint, state stays `Full`) and S3
   `a_baseline_read_answered_with_an_unread_status_ends_the_pass_as_usual`
   (`Completed`, `Full`, the delta queued), both in `server_states.rs`.
   Mutation 1 (the base rule back) turns S1 to S3 red. The Boundary that
   a storage fault inside the read still errs: S5
   `a_storage_read_whose_figure_cannot_be_saved_ends_the_pass_in_an_error`
   (`Err(SyncError::Storage(..))` when the cursor write is refused), red
   alone over the full suite under mutation 9 (the write's error
   swallowed).
2. **A local storage fault still ends a transfer `Refused`, failed, not
   offline.** C6 `a_transfer_refused_with_an_error_is_a_failed_attempt`:
   `PassFinished { Refused }`, then `assert_a_failed_attempt` (failed,
   not offline, `Blocked`, `SyncNow`). Red under mutations 5 (refusal not
   recorded) and 6 (a local fault reads offline).
3. **The fault, B092's claims on it, and the new one.** S4 and C1 to C5
   assert what they asserted (C6 drops only the full-account lines the
   507 made true, as veto row 5 allows). C7
   `a_transfer_refused_after_a_picture_landed_still_announces_it`: the
   landed picture's `AttachmentsArrived`, before a last
   `PassFinished { Refused }`; the refused one is never announced. Each
   is red under at least one mutation (40-log.md, "Mutations").
4. **Docs.** `sync.md` ("How a status is classified", "A full
   account"), `attachments.md` (the 507 row), `application-api.md` (the
   refused-transfer paragraph and the "transfer ends" table), and the
   doc on `Account::transfer_pass` say the new behaviour.
5. **No message, binding or migration change; gates clean.**
   `git diff --stat 2c8dc2aa..d56531b7` touches only `core/crates/*`
   and `core/doc/architecture/*`; nothing under `core/bindings`,
   `mobile/`, a migration, or `keepclone-storage/src`. Gates below.

## Changes

```yaml
core/crates/keepclone-sync/src/push.rs: the rule and its doc
core/crates/keepclone-core/src/account/attachments.rs: doc comment only;
  it named the storage read as a transfer's error
core/crates/keepclone-storage/tests/support/storage_fault.rs: new, the fault
core/crates/keepclone-sync/tests/support/mod.rs: includes the fault
core/crates/keepclone-core/tests/support/two_devices.rs: includes the
  fault; shell_over_a_file
core/crates/keepclone-sync/tests/attachments.rs: S1, S5; S4 on the fault
core/crates/keepclone-sync/tests/server_states.rs: S2, S3
core/crates/keepclone-core/tests/application_sync.rs: C1 to C6 on the
  fault, C7
core/doc/architecture/sync.md, attachments.md, application-api.md: docs
```

## Tests

All with `CARGO_TARGET_DIR={keepclone}/agent2/core/target`,
sources touched first; outputs in the lead's scratchpad, prefixed `B099-`.
On the tip `d56531b7`:

```yaml
cargo fmt --check: clean (B099-r1-fmt.txt)
cargo clippy --all-targets -- -D warnings: clean (B099-r1-clippy.txt)
cargo test --no-fail-fast: 1608 passed, 0 failed, 57 ignored
  (B099-r1-test.txt); main 1603/57, plus S1, S2, S3, S5, C7
cairn adr check: no findings (B099-r1-adr.txt)
cairn arch check: no findings (B099-r1-arch.txt)
model gate, the three awk lines: no output (B099-r1-awk1..3.txt)
twenty runs of the new and moved tests (random ids and addresses):
  20/20 green (B099-repeat20.txt; S5: B099-r1-repeat20.txt)
mutations: nine, each red as listed in 40-log.md (B099-m1..9.txt)
```

No device check: core only, as the plan says.

## Documentation

Updated as under criterion 4. `doc/toolbox.md` left alone: the fault is
test support, not a command (T101's file).

## Follow-up

None.
