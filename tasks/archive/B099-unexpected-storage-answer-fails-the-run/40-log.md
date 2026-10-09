- 2026-10-09 lead: readied after reading the veto table, Boundaries and Definition of done. V1 to V6 are the lead's defaults, not reviewed. Core only, no device; lands before B149; rebases onto T093 and T101.

## Execution (branch fix/B099-unexpected-storage-answer-fails-the-run, cut from 2c8dc2aa)

Lead's decisions, recorded as the lead's: V1 to V6 stand as written;
only the storage read's judgement changes (`record_answer_of` and
`blob_answer` keep `UnexpectedStatus`); 401 and 426 on the read still
recorded; a storage fault inside the read still ends the pass with an
error; no new outcome, field or flag; nothing under `*/src` exists to
serve the fault; the fault hits a write, never a read, never the index
tables. The lead ran `roady task ready` and `start`, and takes over the
commit (permission passed for the task branch) and `roady task review`
(not run here).

### Assumptions, checked at 2c8dc2aa

- `storage_answered` is the only judge of a storage read; callers
  `transfer.rs:321`, `pass.rs:375`, `push.rs:81` (`room_answered`).
  Held; the plan's lines are one off (T101 touched no `src`).
- `answer_storage_reads_with` used only at `attachments.rs:639` and
  `application_sync.rs:2194`. Held (grep over `core/crates`).
- After the change only a local fault ends a transfer in an error:
  `limits_answered` swallows every answer, `blob_answer` maps every
  status, `stop_or_response` errs only through `record_state`'s
  storage write. Held.
- The engine's `Storage` is `pub(crate)` (`engine.rs:423`). Held.
- `TwoDevices::device` opens `:memory:`, `device_at` a file. Held.
- `application_full.rs` counts storage reads and never answers one
  oddly. Held.
- Drift: B149 is now `ready`, not backlog (`cairn context`); it shares
  files only, as the plan says.

### During execution

- S1 written first and seen red on the base code for the plan's reason:
  `transfer_pass` unwrapped `Err(UnexpectedStatus { status: 418 })`
  (scratchpad `B099-s1-red.txt`).
- The rule's shape: a match on the classifier's result, with
  `UnexpectedStatus` beside every non-`Answered` exchange returning
  `Ok(())`. Matching the variant is exact here: `stop_or_response`
  errs only through `record_state`'s storage write, so the only
  `UnexpectedStatus` that reaches `storage_answered` is the classifier's.
- The fault (`keepclone-storage/tests/support/storage_fault.rs`) goes
  through the public `Storage::open` and `Storage::transaction`, so it
  needs no `rusqlite` dev-dependency; unlike `temporary_database.rs` it
  names `keepclone_storage`, which both including crates depend on. It
  refuses a table of the note index by assertion (T093's tables).
- The module is `pub mod storage_fault` in both supports, not
  re-exported: a `pub use` in a support module every test file includes
  warned `unused_imports` in the files that do not use it.
- Targets: an upload's confirm is `UPDATE blobs` for the chosen address
  (S4, C1 to C6); a download's bytes are `INSERT INTO blob_contents`
  for the chosen address (C7). Neither table is read through the fault,
  and the free and the index fill at a pass's start write neither row,
  so the fault fires only at the chosen picture (Risk 2: C1's stored
  note is announced, so it did not fire early).
- C6 drops the full-account assertions (veto row 5's exception) and
  asserts `assert_a_failed_attempt`: failed, not offline, `Blocked`,
  `SyncNow`. Not offline here is the completed record pass's, which a
  local fault leaves as it was.
- C7: the newer note's picture lands first (download order is note
  recency), the older one's bytes are refused; the arrival names only
  the landed picture and precedes `PassFinished { Refused }`, which is
  last.
- Docs the change made false, beyond the plan's list:
  `keepclone-core/src/account/attachments.rs` (the doc on
  `transfer_pass` named the storage read as a transfer's error; doc
  comment only) and the "transfer ends" table in `application-api.md`
  (row "an error the server answered" removed: no transfer ends so any
  more).
- A third commit fixes a test helper's comment (`a_large_png`) that
  still named the full account's room; comment only, `fmt --check`
  clean after it.

### Mutations (each applied alone, the three test files run, reverted)

| # | mutation | red | output |
|---|---|---|---|
| 1 | `storage_answered` errs on `UnexpectedStatus` again (the base rule) | S1, S2, S3 | `B099-m1.txt` |
| 2 | engine `transfer_pass` empties the record on `Err` | S4 | `B099-m2.txt` |
| 3 | `Account::stepped` announces moves only when the pass ends `Ok(Ended)` | C1, C2, C5, C7, and the existing one-arrival test | `B099-m3.txt` |
| 4 | every open note marked on an `Err` step | C1, C2, C3, C4 | `B099-m4.txt` |
| 5 | `record_transfer_refusal` not called | C6 | `B099-m5.txt` |
| 6 | a local fault with no earlier ending reads offline | C6 | `B099-m6.txt` |
| 7 | a landed download left out of the engine's record | C7, and the existing one-arrival test | `B099-m7.txt` |
| 8 | the record not cleared as a pass starts | C4 | `B099-m8.txt` |
| 9 | the storage read's cursor write put into `let _ =` (review round 1) | S5 alone, over the full suite | `B099-m9.txt` |

Outputs are in the lead's scratchpad, prefixed `B099-`. With mutation
1 applied, no core test failed: none depends on the read ending a pass
any more.

## Review round 1 (2026-10-09, reviewer, detached at 77b0c679)

Outputs in the reviewer's scratchpad, prefixed `B099-review-`.

```yaml
gates:
  cargo fmt --check: clean
  cargo clippy --all-targets -D warnings: clean
  cargo test --no-fail-fast: 1607 passed, 0 failed, 57 ignored
  cairn adr check / arch check: no findings
  model gate, three awk lines: no output
  new and moved tests x20: 12 tests, 240 ok, 0 failed
mutations run (each alone, restored, three test files):
  m1 base rule back:            S1 (Err UnexpectedStatus 418), S2, S3
  m2 engine record emptied:     S4
  m3 moves only on Ok(Ended):   C1, C2, C5, C7, one-arrival test
  m4 every open note on Err:    C1, C2, C3, C4
  m5 refusal not recorded:      C6
  m6 local fault reads offline: C6
  m7 download not recorded:     C7, one-arrival test, and 7 sync
                                attachments tests (the outcome reads
                                the record)
  m8 record not cleared:        C4, and 6 sync attachments tests
  m9 (own) the read's cursor write error swallowed in
     storage_answered: whole suite green
```

Findings:

1. minor - Boundary "a storage fault inside the read still ends the
   pass with an error" is pinned by no test (m9: whole suite green). A
   test is cheap with the new support: a throwaway probe in
   `keepclone-sync/tests/attachments.rs` drove `transfer_start` /
   `transfer_answer` against the fake server, called
   `refuse_writes(path, Update, "sync_cursor", None)` just before
   answering the `/account/storage` call, and saw
   `Err(SyncError::Storage(..REFUSAL..))`; green on the branch, red under
   m9. About 30 lines; discarded.
2. nit - `application-api.md:2304-2305` leaves "engine therefore" on a
   line of its own (reflow).

Checked and true: V1-V6; `record_answer_of` and `blob_answer`
unchanged; 401/426 still recorded before the classifier; nothing under
any `src/` serves the fault; no binding, mobile or migration change; the
fault refuses the three index tables by assertion; the doc comment on
`Account::transfer_pass` and the removed "an error the server answered"
row (no transfer path yields `AccountError::Server` any more:
`UnreadableResponse` is the record pass's only). C6 keeps its claim:
failed and not offline; Blocked/SyncNow are what the full account used
to mask.
- 2026-10-09 lead: review round 1, exit back, 1 finding (minor: the Boundary "a storage fault inside the read still ends the pass with an error" has no test; the reviewer's 30-line probe pins it) and 1 nit (a stray line in application-api.md), no signal; the reviewer ran every probe.

### Answers to review round 1 (executor)

1. Fixed. S5
   `a_storage_read_whose_figure_cannot_be_saved_ends_the_pass_in_an_error`
   (`keepclone-sync/tests/attachments.rs`): a 507 on an empty-room
   account, the steps driven by hand against the fake server, and just
   before the `/account/storage` answer `refuse_writes(path, Update,
   "sync_cursor", None)`; it expects `Err(SyncError::Storage(..))`
   naming `REFUSAL`. The reviewer's m9 (`let _ =` on the transaction,
   `Ok(())` returned) over the full suite: S5 the only failure
   (`B099-m9.txt`); restored. 20 runs green (`B099-r1-repeat20.txt`).
2. Fixed: the paragraph rewrapped, in the same commit.

Commit `d56531b7` (test(sync), B099 named in the body, no Closes
footer). Gates on it: fmt clean, clippy clean, `cargo test
--no-fail-fast` 1608 passed, 0 failed, 57 ignored (`B099-r1-test.txt`),
`cairn adr check` and `arch check` no findings, the three awk lines no
output (`B099-r1-*.txt`).

## Review round 2 (2026-10-09, reviewer, detached at d56531b7)

```yaml
diff 77b0c679..d56531b7: S5 and its Http import in
  keepclone-sync/tests/attachments.rs, and the rewrapped paragraph in
  application-api.md (same words, one paragraph); nothing else
finding 1: closed. m9 re-run over the whole suite: S5 the only failure
  (B099-review-r2-m9-full.txt). S5 cannot pass vacuously: a pass that
  ends Ok fails its assert
finding 2: closed
S5 x20: 20 ok
gates: fmt and clippy clean; cargo test 1608 passed, 0 failed, 57
  ignored; cairn adr check and arch check no findings; three awk lines
  empty
exit: accept
```
- 2026-10-09 lead: review round 2, exit accept, 0 findings, no signal; the reviewer ran every probe. Rebased onto 12d4cd62 (T093); core gate re-run by the lead, see below.
- 2026-10-09 lead: rebased tip 5c730846; fmt clean, clippy clean, cargo test --no-fail-fast 1615 passed, 0 failed, 57 ignored, adr and arch checks clean (agent2 target, run by the lead).
