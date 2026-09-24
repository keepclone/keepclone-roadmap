# Log — B100

## Baseline (41bbf91, before the first edit)

```text
cargo fmt --check                          clean (exit 0)
cargo clippy --all-targets -- -D warnings  clean (exit 0)
cargo test                                 1056 passed, 0 failed, 39 ignored
```

## Red first

Claims 1-5 and 6 in `keepclone-core/tests/application_sync.rs`, run on
the unchanged sources (the new tests use only the public vocabulary):

```text
test a_transfer_that_asks_nothing_leaves_the_device_offline ... ok
test a_transfer_the_server_answers_unavailable_is_a_failed_attempt ... FAILED
test a_transfer_that_cannot_reach_the_server_reads_offline ... FAILED
test a_transfer_refused_with_an_error_is_a_failed_attempt ... FAILED
test an_upload_refused_with_an_unread_status_is_a_failed_attempt ... FAILED
test only_a_transfer_that_completes_clears_a_failed_transfer ... FAILED
  1157: assert!(answer.last_attempt_failed)   (claims 1, 5)
  1748: assert!(answer.is_offline)            (claim 3)
  1766: assert!(answer.last_attempt_failed)   (claim 4)
  1731: left: Healthy, right: Blocked         (claim 2)
```

Each failed on the status assertion, after the outcome and delivery
assertions before it had passed, so they fail for the reason claimed.

Claim 5's sync-crate half
(`an_upload_refused_with_a_status_no_blob_answer_reads_is_named`,
`keepclone-sync/tests/attachments.rs`) was red as a compile error:
`no field 'rejected' on type 'TransferOutcome'` / `'TransferMoved'`.

Claims 6 and 7 cannot be red on today's code: today no transfer
writes any ending, so the record pass's offline stands (claim 6 green
before), and the per-slot refusal function does not exist (claim 7).
Both were seen red against the shape the plan rejected instead:

## The line whose removal turns each claim red

Each mutation applied alone to the finished sources, then reverted:

| Mutation | Red |
| --- | --- |
| drop `self.sync.record_transfer_refusal(&error);` in `transfer()`'s `Err` arm | claim 4 |
| `Completed if any_rejected && false` in `record_transfer` | claim 5 |
| `last_attempt_failed` reads `last_ending` alone | claims 1, 2, 3, 4, 5 |
| `record_pass` also clears `last_transfer_ending` (one shared slot) | claim 2 |
| `is_offline` newest-wins (transfer slot when set, else the pass's) | claim 6 |
| `record_transfer_refusal` inherits offline from `last_ending` | claim 7 |

## Done gate (finished tree)

```text
cargo fmt --check                          clean (exit 0); the first run
                                           found one test's layout, fixed
                                           with `cargo fmt`, gate rerun
cargo clippy --all-targets -- -D warnings  clean (exit 0)
cargo test                                 1064 passed, 0 failed, 39 ignored
cairn adr check                            no findings
git diff --stat 41bbf91 -- messages.rs core/bindings mobile frontend  empty
grep -c "the record pass and the flush alone" application-api.md      0
grep -c "task `B100`" ADR-0032                                         1
grep -c last_transfer_ending sync.rs                                   11
grep -c rejected keepclone-sync/src/transfer.rs                        4
```

## Notes

- A 400 and a 503 on the blob calls are staged with
  `answer_every_request_with`, set around the transfer only, so the
  record passes in the same tests run against a normal server. No new
  fake-server seam was needed.
- The narrow grep ``grep -c "task `B100`"`` needs the ADR's heading to
  keep `task` and `` `B100` `` on one line; the plan's drafted wording
  breaks between them, so the heading was reflowed, words unchanged.

## Review round 1

The review approved the change with four small items. The branch was
rebased onto main at 092874a (after B106 and B081) with no conflict.

- `application-api.md`: the failed-attempt paragraph said it answered
  "the last pass or flush" and said `Blocked` "until a pass completes".
  It now covers both passes and says what clears each one. The
  connectivity sentence now says that "sync now" runs the record pass
  only, so an `Unreachable` transfer's offline clears on the transfer's
  own schedule.
- `a_transfer_refused_with_an_error_is_a_failed_attempt` now also
  asserts `Full`, `Broken` and `FreeSpace`. I saw it red by asserting
  `Remedy::SyncNow` (`left: FreeSpace, right: SyncNow`), then restored
  it. The first sed for that also hit `a_full_account_alarms_…` line
  473; I caught it in the diff and restored it, so that test is
  unedited.
- Findings for the lead (the `messages.rs` doc comment, and "Sync now"
  running no transfer) are in 50-result.md under Follow-up.

Gate on the rebased tree: `cargo fmt --check` clean, `cargo clippy
--all-targets -- -D warnings` clean, `cargo test` 1068 passed, 0 failed,
39 ignored; `cairn adr check` no findings; `git diff --stat 092874a --
messages.rs core/bindings mobile frontend` empty.
