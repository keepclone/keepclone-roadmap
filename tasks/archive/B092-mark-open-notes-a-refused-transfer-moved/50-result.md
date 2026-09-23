# B092 result

## Commit

```text
fix(sync): mark the open notes a refused transfer pass moved

A transfer pass that errored after an upload or a 413 had committed
dropped the list of what it moved: no open note was marked, nothing
was raised, and the editor and the cards drew those pictures Owed
until a later pass completed. The only wire case is a 507 whose
storage read is answered with a status no call reads; the rest are
local faults.

The engine now keeps what a transfer moved as each row commits,
cleared as the next one starts, and its outcome is read from that
record. The account marks the open notes from it whatever the engine
answered, and a refused transfer raises a transfer's events before
replying Refused. It enters no activity. No message changes.

Closes B092
```

## Summary

A refused transfer pass now announces what it committed before the
error, as B089 made a refused record pass announce what its pull
landed. The plan's defaults stand: an engine-held record (as
`pass_moved`), the account marking from it on either answer, the `Err`
arm raising `transferred()` and replying `Refused`, no activity, no
message change.

## Changes

- `keepclone-sync/src/transfer.rs`: `TransferMoved { uploaded, refused,
  downloaded }` replaces the private `Moved`; each entry is pushed where
  its row commits, the record is cleared as `transfer_pass` starts
  (before `stopped()`), `TransferOutcome`'s lists are copied from it,
  and `last_transfer_moved()` reads it. The steps now answer only what
  stopped them.
- `keepclone-sync/src/engine.rs`, `lib.rs`: the field, carried through
  `with_policy`; the type exported.
- `keepclone-core/src/account.rs`, `lib.rs`: `TransferMoved` restated,
  `Account::last_transfer_moved()`.
- `keepclone-core/src/account/attachments.rs`: `transfer_pass` marks
  the open notes from the record, then returns the engine's answer.
- `keepclone-core/src/application/sync.rs`: the `Err` arm replies
  `Refused` and raises `transferred(record.downloaded)`; no `report`,
  no `record_refusal`.
- `keepclone-sync/tests/support/fake_server.rs`:
  `answer_storage_reads_with`, test support only.

## Tests

- Gate: `cargo fmt --check` clean; `cargo clippy --all-targets -D
  warnings` clean; `cargo test` 1007 passed, 0 failed, 39 ignored
  (baseline 999/0/39). No change under `core/bindings/flutter` or
  `mobile/packages`.
- New, `keepclone-sync/tests/attachments.rs`: a transfer refused after
  an upload still names it; the record names what the outcome
  downloaded; a transfer that asks nothing forgets the one before.
- New, `keepclone-core/tests/application_sync.rs` ("a refused
  transfer"): the stored picture's note announced alone, views before,
  status after, reads `Delivered`; the 413 note announced, reads
  `TooLarge`; a refused transfer that moved nothing redraws nothing;
  no re-announcement of the pass before; `Refused` and no activity.
- Every mutation in the plan's table turned its tests red (40-log.md).

## Documentation

- `core/doc/architecture/application-api.md`: "The events": a refused
  transfer announces what it moved; `AttachmentsArrived` includes
  refused transfers; a refused transfer is not an attempt
  `last_attempt_failed` reads.
- `core/doc/architecture/attachments.md`: `transfer_pass()` marks on
  either answer; `last_transfer_moved()`.
- `core/doc/architecture/sync.md`: `last_transfer_moved()` beside
  `last_pass_moved()`.

## Follow-up

- None filed. The download-then-`Err` claim stays untested by design
  (no storage-fault seam), as the plan's Risks say.

## Review

Reviewed on `review/B092`; no change. Final commit `947ddda`
(`fix(sync): mark the open notes a refused transfer pass moved`), one
commit on `314f82c`, identical to
`fix/B092-mark-open-notes-a-refused-transfer-moved`. main has moved to
`fcc6aa4` since; the commit applies to it without conflict.
