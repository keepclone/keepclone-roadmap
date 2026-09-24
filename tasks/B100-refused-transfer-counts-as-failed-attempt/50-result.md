# Result — B100

## Commit

```text
fix(sync): keep the status off green while a picture cannot go up

The status read only the record pass and the flush, so a transfer
that failed (a 5xx, an unreachable server, an error, or an upload
refused with a status no blob answer reads) left health Healthy
while the picture stayed owed. The transfer now keeps its own ending
beside the record pass's, and a failed attempt or offline holds while
either says so; only a completed transfer clears its part. A 413 and
a full account still stay off health. ADR-0032 records the rule.

Closes B100
```

## Summary

A transfer pass is now an attempt the status reads. `SyncState` keeps
`last_transfer_ending` beside `last_ending`; `last_attempt_failed` and
`is_offline` are the "or" of the two slots. B091's refusal classes
apply per slot. An upload refused with a status the blob classifier
does not read is named in a new `rejected` list, and it makes a
`Completed` transfer count as failed. Health, loudness and remedy move
only through the existing `delayed` input, so `Blocked` / `SyncNow`
follow with no status.rs change. No message or binding changes.

As built:

| Transfer ends | Slot | failed | offline |
| --- | --- | --- | --- |
| `Err`, the server answered (507 + 418 storage read) | `Refused { false }` | yes | no |
| `Err`, fault on this device | `Refused { slot's previous }` | yes | unchanged |
| `Unreachable` | `Finished(Unreachable)` | yes | yes |
| `ServerUnavailable` / `UpgradeRequired` / `SignedOut` | `Finished(that)` | yes | no |
| `Completed`, an upload rejected (400, 403 …) | `Refused { false }` | yes | no |
| `Completed`, 413 / 507 / download 404, 410, bad hash | `Finished(Completed)` | no | no |
| `Completed`, nothing rejected | `Finished(Completed)` | no | no |

## Changes

- `core/crates/keepclone-core/src/application/sync.rs`: the
  `last_transfer_ending` slot; the readers as an "or"; `refused()` (the
  B091 classes over one slot); `record_transfer_refusal`,
  `record_transfer`; `transfer()` writes its ending on both arms. One
  in-crate test (claim 7).
- `core/crates/keepclone-sync/src/transfer.rs`: `rejected` on
  `TransferOutcome` and `TransferMoved`; the `BlobExchange::Refused` arm
  of `upload()` records the address. `NotYetStored` stays silent, and
  the row stays pending.
- `core/crates/keepclone-core/src/account.rs`: `account::TransferOutcome`
  gains `rejected` and its `From`. `account::TransferMoved` does not.
- `core/crates/keepclone-core/tests/application_sync.rs`: six tests
  (claims 1-6).
- `core/crates/keepclone-sync/tests/attachments.rs`: one test (a 400
  upload is named `rejected`, the row stays `Pending`, the pass is
  `Completed`).

## Tests

Red first and the mutation per claim are in `40-log.md`.

| Criterion | Shown by |
| --- | --- |
| 503 after a completed pass: failed, `Blocked`, `SyncNow`, not offline, one `StatusChanged` | `a_transfer_the_server_answers_unavailable_is_a_failed_attempt` |
| `Unreachable` reads offline and failed | `a_transfer_that_cannot_reach_the_server_reads_offline` |
| an `Err` (507 + 418) reads failed, not offline; the full account still reads `Full`, `Broken`, `FreeSpace` | `a_transfer_refused_with_an_error_is_a_failed_attempt` |
| a 400 upload: `Completed`, `Owed`, `Blocked` / `SyncNow` | `an_upload_refused_with_an_unread_status_is_a_failed_attempt`, `an_upload_refused_with_a_status_no_blob_answer_reads_is_named` |
| a completed record pass leaves `Blocked`; a completed transfer turns it `Healthy` | `only_a_transfer_that_completes_clears_a_failed_transfer` |
| a transfer that asks nothing leaves the pass's offline | `a_transfer_that_asks_nothing_leaves_the_device_offline` |
| a transfer's local fault keeps its own slot's offline | `a_fault_in_a_transfer_keeps_its_own_offline_and_not_the_passes` |
| 413 and full account unchanged | `a_picture_refused_as_too_large_reads_too_large_and_leaves_health_alone`, `a_full_account_*` and the B092 refused-transfer tests are green and were not edited |
| no `Status` / `Transfer` field change | `git diff --stat 092874a -- …messages.rs core/bindings mobile frontend` is empty |

Done gate (finished tree):

```text
cargo fmt --check                          clean (exit 0)
cargo clippy --all-targets -- -D warnings  clean (exit 0)
cargo test                                 1068 passed, 0 failed, 39 ignored
                                           (on 092874a; 1064 before the rebase,
                                           which brought B106 and B081)
cairn adr check                            no findings
git diff --stat 092874a -- messages.rs core/bindings mobile frontend   empty
grep "the record pass and the flush alone" application-api.md          nothing
grep -c "task `B100`" ADR-0032                                          1
grep last_transfer_ending sync.rs / rejected transfer.rs               present
```

## Documentation

- `doc/adr/0032-what-the-app-says-about-sync.md`: a 2026-09-24 revision
  in the plan's wording; `revised:` gains the date. The first
  2026-09-14 revision is left as written.
- `core/doc/architecture/application-api.md`: the connectivity sentence
  names both passes and says "sync now" runs the record pass only; the
  failed-attempt paragraph covers both passes and what clears each; a
  new paragraph under "The status" gives the two
  slots, the outcome table and why it is "either" and not "newer"; the
  refused-transfer paragraph in "The events" says it is now a failed
  attempt.
- `core/doc/architecture/attachments.md`: `transfer_pass` names
  `rejected`; the 400 line of the upload answers says it fails the
  attempt.
- `core/doc/architecture/sync.md`: `last_transfer_moved()` lists
  `rejected`.

## Follow-up

- `messages.rs:1153`: the doc comment on `is_offline` ("Derived from
  the pass…") no longer covers the transfer. It needs the next
  runs-alone bindings regeneration, because the comment is copied into
  the generated Dart; this task's boundary kept `messages.rs` untouched.
- "Sync now" runs no transfer pass (`mobile/lib/sync/sync_clock.dart`,
  lines 130 and 233), so the button leaves a transfer-only failure
  `Blocked` until the transfer timer fires, within five seconds in the
  foreground. A shell follow-up.
- `U015`: a hash-mismatch picture now reads `Blocked` / `SyncNow` for
  good; `Report` would be the truer remedy (the plan's known risk).
- With both slots read as an "or", "Offline" can stand a beat after the
  record pass reconnects, until the next transfer (the plan accepts
  this).
