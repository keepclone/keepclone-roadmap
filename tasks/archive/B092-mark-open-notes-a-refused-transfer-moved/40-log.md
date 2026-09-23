# B092 log

## Baseline at 314f82c

`cd core` gate green before the first edit: `fmt --check` clean,
`clippy --all-targets -D warnings` clean, `cargo test` 999 passed,
0 failed, 39 ignored.

## Drift since the plan (written at eade356)

- `transfer.rs` and `engine.rs` are unchanged; every line the plan
  names there still holds (`transfer_pass` at :110, `upload` at :245,
  `pass_moved` at engine.rs:302, the rebuild at :376).
- `account/attachments.rs`: B075's `RefusedPictures` moved
  `transfer_pass` to :192; its body is as the plan read it.
- `application/sync.rs`: B091 added `SyncState::last_ending`,
  `record_refusal` and `Ending`; `transfer()` is now at :300. Its Err arm
  still returns `Refused` with no events and does not call
  `record_refusal` — a transfer is not a pass or flush, and its Ok arm
  sets no ending either, so the plan's arm (reply `Refused`, raise
  `transferred()`, no `report`) holds and records no ending.
- `application.rs`'s refused-pass arm (B091/B089) raises `pulled()`;
  the transfer arm mirrors it with `transferred()`.
- The plan's test line references (`application_sync.rs:639-704`) moved
  with B091/B075; the tests they name are unchanged.

The plan holds; executed as written.

## During execution

- Two pictures sealed in the same second upload in address order
  (`blobs::pending` orders by `sealed_at, address`), so the first
  "stored, then 507" test drew the large picture first and moved
  nothing. The tests advance the clock a second between the attaches;
  a comment at the first one says why.
- The plan's engine claim ("a pass that downloads one and ends at the
  next names it in the record") cannot be red under "fill the record
  only at the end": an `Ok` ending fills it either way, and no wire
  answer follows a download with an `Err`. The engine's red test is the
  upload-then-`Err` case instead
  (`a_transfer_refused_after_an_upload_still_names_the_upload`); the
  download side is pinned only as record == outcome on a completed
  pass, which is the plan's "by construction" risk, unchanged.
- The refused transfer arm does not call B091's `record_refusal`:
  `last_ending` answers the record pass and the flush, and a completed
  transfer sets no ending either. application-api.md now says so.
- The lead's brief named `sync.md` among the docs, the plan
  `attachments.md`; both are updated.

## Mutations (each turned the named tests red, then reverted)

| mutation | red |
|---|---|
| `?` restored before the marks | stored, refused |
| only `uploaded` marked on `Err` | refused |
| every open note marked on `Err` | moved-nothing, no-re-announce, stored, refused |
| clear at the start dropped | no-re-announce, engine forgets, two existing engine tests |
| record filled only when the pass returns `Ok` | engine refused-after-upload, stored, refused |
| `TransferFinished` answered on `Err` | every refused-transfer test |
| `report` on `Err` | enters-no-activity |

## Review (fresh reviewer, branch review/B092 at 349b5e6)

### Gate

Shared target, every source touched first: `fmt --check` clean,
`clippy --all-targets -D warnings` clean, `cargo test` 1007 passed,
0 failed, 39 ignored. Nothing changed under `core/bindings` or
`mobile/` (314f82c..349b5e6).

### Mutations (each applied alone, full `cargo test --no-fail-fast`,
restored)

| mutation | red |
|---|---|
| `?` back before the marks | stored, refused |
| only `uploaded` marked on `Err` | refused |
| every open note marked on `Err` | stored, refused, moved-nothing, no-re-announce |
| clear at the start dropped | no-re-announce, asks-nothing-forgets, and two existing engine tests |
| record emptied on `Err` (filled only on `Ok`) | engine refused-after-upload, stored, refused |
| `TransferFinished` answered on `Err` | all five refused-transfer tests |
| `report` called on `Err` | enters-no-activity |

### Download then `Err`

Not reachable over the wire: downloads are the pass's last step, a
GET's every status maps to a `BlobExchange` variant, addresses are
`is_address`-filtered before `blob_path`, and the transfer's only
storage read (the one `answer_storage_reads_with` reaches) follows a
507 in the upload step, so after a download only a local storage
transaction can fail. No test added; the plan's Risk stands.

### Re-derived

Clear before `stopped()`; entries pushed after `confirm`,
`mark_too_large` and `store_downloaded` commit; `TransferOutcome`
copied from the record; the field carried through `with_policy`; the
account marks from the record on either answer; the `Err` arm raises
`transferred(downloaded)` and replies `Refused`, with no `report` and no
`record_refusal`. Docs (application-api.md, attachments.md, sync.md)
match the code.

B091's rule and a refused transfer: consistent in letter, since
`last_ending` is written only by the record pass and the flush and a
transfer that ends `Ok` with a non-`Completed` outcome sets no ending
either. The word "pass" is overloaded, though: the heading under "The
status" says "a pass or flush", while the same page calls the transfer
"a transfer pass"; only the new paragraph under "The events" says a
transfer is not read. Left for the lead, rule unchanged.

### Changes

None. No defect found; the branch stays one commit, 349b5e6, on
314f82c. main has since moved to fcc6aa4 (labels); a three-way
merge-tree shows no conflict with it.
