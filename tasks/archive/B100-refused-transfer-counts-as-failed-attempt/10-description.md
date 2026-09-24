# Count a refused picture transfer as a failed attempt in the sync status

# Abstract

A picture that never uploads leaves the sync status green. The status
reads whether the last attempt failed from `last_ending`, which only
the record pass and the flush write (`B091`). A transfer pass that
fails writes nothing there, so health stays `Healthy` while the note's
pictures stay `Owed`. The maintainer, 2026-09-23: "a person with a
photo that never uploads should not see a green status."

# Context

## What the code does now

In `core/crates/keepclone-core/src/application/sync.rs`, `transfer`:

- A local `Err` from `account.transfer_pass()` replies `Refused` and
  raises what the pass moved (`B092`). It calls no `record_refusal`,
  so `last_ending` is untouched.
- An `Ok` whose `TransferOutcome.ended` is `Unreachable` or
  `ServerUnavailable` replies `TransferFinished` with that outcome. It
  sets no ending either.
- An upload the account answers with a status no blob answer reads
  (`BlobExchange::Refused` in `keepclone-sync/src/transfer.rs`: the
  backend's 400 for a malformed or mismatched hash, or a proxy's 403)
  leaves the row pending and the pass goes on to end `Completed`. The
  next pass sends it again and is refused again, and nothing anywhere
  says so.

`last_attempt_failed` and `is_offline` in the same file read only
`last_ending`. `status.rs` feeds `last_attempt_failed` into
`health_of`. So nothing a transfer does reaches health.

The old client counted no transfer either: its tracker
(`frontend/lib/sync/domain/sync_status_tracker.dart`, `_onOutcome`)
read the flush's outcome alone and took only an activity from the
transfer. This task goes past the old client on purpose.

## The rule this changes

ADR-0032's revision of 2026-09-14 says: "a transfer that fails never
changes health, because being offline is already said, a picture too
large is the tile's to say, and a full account is its own state."

That holds while a record pass fails the same way. It does not hold
when the record pass completes and only the transfer fails. **ADR-0032
gains a dated revision**, and this change of its rule is intended. The
two cases that revision kept off health for their own reasons stay off
it: a picture too large (a 413, said on the tile, the viewer and the
sync screen, and permanent: `T048`) and a full account (its own broken
state, ADR-0032's second 2026-09-14 revision).

## Decided in preparation (defaults, open to the maintainer's veto)

1. **What counts.** A transfer counts as a failed attempt when it
   ends in an `Err`, when it ends `Ok` with any outcome but
   `Completed` (the rule a record pass follows, so `UpgradeRequired`
   and `SignedOut` count too, under the account state that already
   says them), and when it ends `Completed` having had an upload
   refused with a status no blob answer reads. A 413, a 507, and a
   download that is "not yet" (404), deleted (410) or does not hash
   do not count.
2. **Two endings, read with an "or".** The transfer keeps an ending of
   its own beside the record pass's. The last attempt failed while
   either says so, and the device is offline while either says so. A
   completed record pass does not clear a transfer's failure.
3. **Offline.** An `Unreachable` transfer sets `is_offline` as a record
   pass does; a refusal the server answered clears the transfer's
   part; a fault on this device leaves it as the transfer before it
   left it (`B091`'s classes, per slot).
4. **What clears it.** The next transfer that ends `Completed` with no
   upload refused, and nothing else.
5. **No message changes.** `Status` and the `Transfer` reply keep their
   fields; the refused uploads ride on `keepclone-sync`'s own
   `TransferOutcome`, which no binding sees.

## Related

- `T048` refuses a too-large picture on the device before sealing it,
  and makes a 413 permanent with no retry. Neither touches this task:
  a 413 does not count here, and a refusal in `AttachPicture` is a
  command's, never a transfer's. No dependency either way.
- `B107` will say on the sync screen that pictures are waiting to go
  out; this task changes health, that one a sentence. Independent.
- `U015` (how far a failure that never ends escalates) reads the same
  `status.rs`. A hash-mismatch upload refused on every pass reads
  `Blocked` / `SyncNow` for good once this lands, where `Report` would
  be the truer remedy; that is `U015`'s question, not this task's.

# Goal

A transfer pass that fails counts as a failed attempt in the sync
status, so a device whose pictures cannot go up does not show a green
status, and ADR-0032 records the changed rule.

# Acceptance Criteria

- After a completed record pass, a transfer that ends
  `ServerUnavailable` with a picture owed reads `last_attempt_failed`,
  `Blocked`, `SyncNow` and not offline, and raises one
  `StatusChanged`; a core test in
  `keepclone-core/tests/application_sync.rs` pins it and is seen red
  against today's code.
- A transfer that ends `Unreachable` reads `is_offline` and
  `last_attempt_failed`, pinned the same way.
- A transfer refused with an error (the 507 whose storage read is
  answered 418, the one seam that reaches the `Err` arm) reads
  `last_attempt_failed` and not offline.
- An upload refused with a 400 makes a transfer that replies
  `Completed` read `Blocked` / `SyncNow`, and the picture stays
  `Owed`.
- A completed record pass after a failed transfer leaves health
  `Blocked`; a transfer that then completes turns it `Healthy`.
- A picture refused as too large, and a full account, still move
  health no further than they do today
  (`a_picture_refused_as_too_large_reads_too_large_and_leaves_health_alone`
  and the full-account tests stay green unchanged).
- ADR-0032 has a dated revision stating the new rule;
  `core/doc/architecture/application-api.md` (the status facts, the
  connectivity sentence and "The events" paragraph on a refused
  transfer), `attachments.md` (the upload answers, `transfer_pass`)
  and `sync.md` (`last_transfer_moved`) say the same.
- No `Status` or `Transfer` field changes, and `messages.rs` and the
  generated bindings are untouched.
- The core gates in `CLAUDE.md` are clean.

# Evidence

- `B092`'s `50-result.md` and the review in its `40-log.md`
- `B091`'s `50-result.md` (`last_ending`, the refusal classes)
- `core/crates/keepclone-core/src/application/sync.rs`: `transfer`,
  `last_attempt_failed`, `is_offline`, `record_refusal`
- `core/crates/keepclone-core/src/application/status.rs`: `health_of`,
  `attempt_failed`
- `core/crates/keepclone-sync/src/transfer.rs`: `upload`, the
  `BlobExchange::Refused` arm; `http.rs`: `blob_exchange`
- `frontend/lib/sync/domain/sync_status_tracker.dart`: `_onOutcome`
- ADR-0032, revision 2026-09-14 (the first one)
- The maintainer's decision of 2026-09-23
