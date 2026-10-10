# B165 result

## Commit

Branch `fix/B165-downloads-wait-behind-uploads` in keepclone, on base
f3f7fec1, tip `b47e736e`: two commits, `82349165` carrying the change
(message below, footer `Closes B165`) and `b47e736e`
`doc(sync): say what a failed upload ends wherever the docs name it`,
the review round 1 doc fixes (no keyword footer). Committed by the
executor with the maintainer's permission passed on by the lead. The
lead's brief took over the status commands (`roady task start`,
`roady task review`) and the store commit; nothing was committed in the
store.

```text
fix(sync): bring other devices' pictures down while uploads wait or fail

A transfer pass sent every owed upload before any download, and ended
at the first upload that found no route or a 5xx/429. A phone with a
backlog of its own photos, or one photo that failed on every pass,
brought down no picture another device stored: a grey box in the note
for minutes, or for good, and Sync now did not help.

A pass now starts with an upload and takes turns while both are owed
(RFC010, option a); the budget is checked after a download, and after
an upload only when no download is owed, so a pass owing both makes
one of each. An upload that fails for the route or the server ends the
pass's uploads, not its downloads, and the pass still ends with that
failure, so the status reads as before. 401 and 426 end it at once.
ADR-0014 §8 carries the revision.

Closes B165
```

## Summary

- `keepclone-sync/src/transfer.rs`: `TransferPlan` gains `turn` and
  `upload_failed`. `next_call` alternates; `owes_a_download` asks what
  `next_download` asks (drawings, pull to the end, the queue) and leaves
  the download it would send at the head; `after_upload` ends at the
  budget only when no download is owed; `record_upload` reads
  unreachable, 5xx, 429 and a lost body as `AfterUpload::Failed`, which
  clears the pass's uploads and keeps the outcome; `transfer_finished`
  ends a pass no call ended with that outcome or `Completed`.
- Docs: `attachments.md` (upload answers, the turns, the budget, a new
  trap heading), `sync.md` (two sentences), `http.rs` (`BodyLost`'s
  doc), ADR-0014 (§8's sentence, `revised:`, the entry as drafted).
- Tests: the fake server can fail blob uploads alone; nine sync tests,
  three facade tests.

Where to look first: `next_call`, `owes_a_download` and `after_upload`
in `transfer.rs`.

## Acceptance Criteria

| Criterion | Evidence | Result |
| --- | --- | --- |
| A pass whose upload ends unreachable, 5xx, 429 or body lost, owing a download, makes it in the same pass; the upload stays owed; the transfer reads failed as today. Red at the base | `an_upload_that_found_no_route_lets_the_pass_make_its_download`, `an_upload_the_server_failed_lets_the_pass_make_its_download` (503, 429, body lost), `a_pass_whose_upload_failed_ends_with_that_failure_at_its_budget`; facade `a_picture_lands_beside_an_upload_with_no_route_and_the_pass_reads_offline` (arrival, `Unreachable`, `is_offline`, `last_attempt_failed`; cleared by a later completed transfer). All four red at f3f7fec1 (no download made) | pass |
| More uploads than one budget carries and a download owed: the download is made in the first pass, every pass still sends an upload first. Red at the base | `a_download_comes_down_in_the_first_pass_behind_a_backlog_of_uploads` (blob calls `[PUT, GET]`), `every_pass_owing_both_starts_with_an_upload_and_takes_turns` (three passes, each `[PUT oldest owed, GET]`, every upload confirmed, every download held). Both red at f3f7fec1 (`[PUT]` only) | pass |
| A picture answered "not stored" whose bytes then reach the account lands and raises `AttachmentsArrived` in the first pass after its wait ends, whatever this device has to upload. Red at the base | facade `a_picture_not_stored_lands_once_stored_behind_a_backlog_of_uploads` (three own photos, each call spends the budget) and `a_picture_not_stored_lands_once_stored_while_an_upload_always_fails` (503 on every upload; no arrival inside the wait, arrival after it). Both red at f3f7fec1 (no arrival) | pass |
| While a drawing's own download waits or is out, a pass owing uploads past its budget ends at its budget, as at the base | `a_pass_beside_a_waiting_drawing_ends_at_its_budget_after_one_upload` (`[PUT]` only, `Completed`). Green at the base by design; red when `owes_a_download` ignores `Drawings` (mutation run by hand, reverted, logged) | pass |
| `attachments.md` states the order and what a failed upload ends; ADR-0014 carries a §8 revision entry and `revised:` its date | `attachments.md`: "Uploads and downloads take turns while both are owed", "A pass ends at its budget", the upload answers block, and the trap "A failed upload ends the uploads, not the pass, and the pass keeps its failure" (binds `transfer.rs` and `application/sync.rs`). ADR-0014: `revised: [..., 2026-10-10]`, §8's sentence "taking turns with anything being uploaded, behind anything a drawing is waiting on", the entry worded as drafted. `cairn adr check` and `cairn arch check`: no findings | pass |
| Core gate clean; no message, binding, migration or shell change | gate below; `git diff --stat f3f7fec1` lists only `keepclone-sync/src/{transfer,http}.rs`, test files, `core/doc/architecture/{attachments,sync}.md` and ADR-0014 | pass |

Other claims of the plan:

- T3 `an_upload_refused_for_the_account_ends_the_pass_before_any_download`
  (401, 426: `[PUT]` only). Red when a 401/426 is read as a failed
  upload (mutation, reverted).
- T4 `a_download_with_no_route_after_a_failed_upload_ends_the_pass`
  (503 upload, then a `GET` with no route: ends `Unreachable`, nothing
  after). Red at the base.
- T5 `a_failed_upload_stops_the_passs_uploads_and_goes_first_in_the_next`.
  Red when the uploads are not cleared after a failure (mutation,
  reverted).
- T8: `a_transfer_owing_more_than_its_budget_moves_one_and_leaves_the_rest`
  and `a_download_backlog_past_the_budget_comes_down_over_several_passes`
  pass unedited. No existing test was edited.

## Changes

```yaml
core/crates/keepclone-sync/src/transfer.rs: the turns, the kept failure,
  owes_a_download, transfer_finished; module, budget and function docs
core/crates/keepclone-sync/src/http.rs: the docs of BlobExchange::Ended
  and BodyLost: what each ends for an upload, a download and a delete
core/crates/keepclone-sync/tests/support/fake_server.rs:
  UploadFault and fail_blob_uploads, met before set_unreachable
core/crates/keepclone-sync/tests/attachments.rs: nine tests and helpers
core/crates/keepclone-core/tests/support/two_devices.rs: the fake_server
  module made pub, so the facade's tests reach UploadFault
core/crates/keepclone-core/tests/application_transfer.rs: three tests
core/doc/architecture/attachments.md: as above, and the not-stored
  list's trap: a pass's downloads take turns with this device's uploads
core/doc/architecture/sync.md: an upload with no route, or whose body is
  lost, ends only the transfer's uploads; the transfer ends offline /
  unreachable unless a later download ends it with its own outcome
doc/adr/0014-attachments-as-content-addressed-blobs.md: §8, revised,
  the 2026-10-10 entry
```

## Tests

```yaml
cd core && cargo fmt --check: clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test --no-fail-fast:
  branch: 1790 passed, 0 failed, 59 ignored (101 suites), at 82349165
    and again at b47e736e after the review round 1 fixes
  base f3f7fec1: 1778 passed, 0 failed, 59 ignored (101 suites)
  difference: the 12 new tests; no existing test edited
red at the base (new tests run against f3f7fec1's transfer.rs):
  keepclone-sync attachments: 6 of the 9 new tests fail (T1, T2, T2b,
    T4, T6, T7); T3, T5, T9 pass there by design
  keepclone-core application_transfer: all 3 new tests fail (C1, C2 x2)
cairn arch check, cairn adr check: no findings
```

Outputs are in the scratchpad (`B165-test.txt`, `B165-base-test.txt`,
`B165-sync-tests-at-base.txt`, `B165-core-tests-at-base.txt`,
`B165-sync-tests-mutated.txt`, `B165-clippy.txt`).

New tests that depend on random ids (sealed picture addresses): the
nine sync tests and three facade tests each ran 20 times, by their test binaries: 20 of 20
green each.

Not run, as the plan says: the wasm build (no `ports.rs` or `cfg`
change), the mobile gates, the binding's regeneration, the backend
suite. No live test against a server.

## Device check

Not run (row 7; the emulator is the lead's). Offered for the next
emulator batch, after reading `D048`: shape the interface that
`ip route get 10.0.2.2` names, egress only, to about 100 kbit/s. Attach
ten photos of about 1 MiB on the emulator while offline; on a second
device add a picture to a note the emulator had drawn while offline;
bring the emulator online. Expected: that picture's tile fills within
the first transfer after the uploads start (base: after the last photo
is up).

## Documentation

Updated: `attachments.md`, `sync.md`, `http.rs` and `transfer.rs`
comments, ADR-0014. Left alone: ADR-0032 (row 9; its "the core already
uploads before it downloads" stays true, since every pass starts with an
upload), `application-api.md`'s table of how a transfer reads (the
outcomes it lists are unchanged), `mobile/doc` (no shell change).

## Follow-up

- The plan's finding for the lead still holds after this change: one
  upload that fails on every pass also holds every upload behind it,
  since the pass stops its uploads at the first failure and the next
  starts with the same oldest one. A small photo attached after a large
  one that never goes up never goes up either. What this task changed
  is that downloads no longer wait on it. B211 is the nearest task.

## Noticed

- Under turns a pass may run one upload and one download past its
  budget; with B166 a download has only a no-progress bound, so that
  one download can last minutes on a slow downlink (RFC010's cost row,
  written into `attachments.md`).

friction: `<friction store>/reports/task-execute-B165.md`
