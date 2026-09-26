# F150 result

## Commit

Three commits on `feat/F150-park-the-transfer-pass`, over `d4517683`
(`653c1b47`, `92d18c9a`, tip `0afa75b0`);
the maintainer may land them as they are or squash them into the
first message below.

```text
refactor(sync): write the transfer pass as steps with the network between

feat(sync): serve every command while a picture goes up or comes down

doc(sync): say the transfer waits at the network, and what that settles

Closes F150
```

The full bodies are the commits' own (`git log d4517683..`).

## Summary

The phone's actor ran each command to its end with `block_on`, and a
transfer pass was one command, so an upload held every keystroke, pin
and undo sent meanwhile. The transfer is now steps with the network
between them (the maintainer's D1, sans-IO): a step is a plain `&mut`
call that runs its transactions and returns the next request or the
end, and the request goes out as a `'static` future owning a clone of
the `Http` port and nothing of the session. The actor is an async loop
on a `LocalSet`: `TransferPass` answers `Accepted`, the call is spawned
beside the loop, its answer comes back as `Envelope::Arrived` in the
same inbox, and the session takes the next step there. A borrow held
across the wait does not compile.

The vocabulary (D3): `Reply::Accepted`; `CoreEvent::PassFinished {
command_id, ended: PassEnded { Transfer | Refused | Cancelled } }`,
exactly once per accepted pass and last; `Reply::TransferFinished`
removed; `Schedule.next_transfer_at` absent while a transfer is in
flight. One pass in flight, a second coalesced (Accepted, nothing sent,
no `PassFinished`). `Background`, `GoingAway`, sign-out and the
server's drop cancel a parked pass; its late answer is dropped by a
process-unique ticket. Events and activity per step (D6). Budget 30 s
(D4). An upload's headers bound grows with its bytes at 16 KiB/s (D5).

## Changes

```yaml
keepclone-sync:
  transfer.rs:   the plan on the engine (TransferPlan), transfer_start /
                 transfer_answer / transfer_cancel / transfer_in_flight,
                 transfer_pass as the driver over them; the budget 30 s
  http.rs:       record_request/answer and blob_request/answer; the async
                 exchange and blob_exchange are wrappers; Answer exported
  push.rs:       read_storage split into storage_request / storage_answered
  ports.rs, http/native.rs: RequestBounds::slowest_upload_bytes_per_second,
                 headers_for(carries, body_length)
  engine.rs, error.rs, lib.rs: the plan field, NoTransferInFlight, exports
  tests/request_bounds.rs: the growing bound over a local socket
keepclone-core:
  application/transfer.rs (new): start, arrived, take_call (Call),
                 call_in_flight, cancel_transfer, per-step events and
                 activity, the ending slot
  application/sync.rs: the schedule absent while in flight; Uploading
                 while an upload is out; lifecycle cancels before flush
  application/session.rs: take_call / arrived / call_in_flight; the
                 signed-out check on events and at arrived; sign-out and
                 the server's drop cancel the pass
  application/messages.rs: D3
  account/attachments.rs, account.rs: the step API, marks per step
  tests: application_transfer.rs (new, 13), session.rs (+1 and the
                 signed-out test on the event), the rest TransferFinished
                 -> the two_devices driver; live_attachments +1 (parked)
bindings/flutter:
  actor.rs:      the async loop, Served, the stand-in tests (3)
  Cargo.toml:    tokio `sync`
  src/third_party/.../messages.rs: the PassEnded stub
  frb_generated.rs, mobile/packages/keepclone_core/lib/src/rust/**: regenerated
mobile:
  lib/core/core_sync.dart: transferPass() reads Accepted
  lib/sync/sync_clock.dart: doc comment on the guard
  test/sync/sync_clock_test.dart: Accepted, and the clock-freed test
  tool/measure/core_bridge_test.dart: keystrokes while a picture uploads
docs:
  core/doc/architecture/application-api.md, attachments.md, sync.md,
  bindings.md; core/doc/slices/application, bindings-flutter;
  mobile/doc/architecture/sync.md; doc/toolbox.md;
  doc/adr/0038 (built_note, "Not settled here" settled, an alternative,
  a Revisions entry)
```

## Tests

```yaml
core (cargo test --no-fail-fast):   base 2ad2b39b: 1297 passed, 49 ignored
                                    tip over d4517683: 1322 passed,
                                    0 failed, 51 ignored (B155 adds 5)
                                    (+20 tests; +2 ignored: the parked
                                    live test and the transfer
                                    measurement)
mobile (fvm flutter test):          base +1592, tip +1593, all passed
keepclone-sync tests/attachments.rs: unedited (git diff main empty), 45 passed
live (own backend, keepclone-f150 on :8150): live_attachments 4/4 (the
  parked path included); live_sync 5, live_convergence 18,
  live_account 6, live_session 2 — all green
tool/measure (release, own backend): all passed, 4 tests
fmt, clippy -D warnings, flutter analyze (app and package): clean
codegen then git status --porcelain core/bindings/flutter mobile/packages:
  0 lines after the last commit; the bare-name collision check prints
  nothing
greps: TransferFinished 0 hits; block_on(dispatched) 0; PassEnded::Cancelled
  in application/transfer.rs
cairn adr check: no findings; cairn arch check: the 10 base notices
cairn context application/sync.rs: "A record pass's activity is reported
  after the pass, not during it"
```

The actor's load-bearing test was run once against a stand-in whose
`TransferPass` awaited its call inside `dispatch` (the held shape): the
`Accepted` never came, red as claimed; reverted.

## The measurement

```yaml
host, release, a transfer uploading one picture, two views open, the
calls the fake server's (median of 3, ms, a loaded host):
                 whole pass   first step   longest step
  N = 1,000          10.9          5.2          5.7
  N = 10,000        158.5         78.5         80.0
bridge, release, own backend on this host, an 8 MiB picture:
  the upload, Accepted -> PassFinished:  219 ms
  Accepted after the first step:           4.2 ms
  195 keystrokes sent while it was out: median 0.88 ms, slowest 3.8 ms
  a steady keystroke: median 0.84 ms
```

Before, a command sent during a transfer waited the whole pass,
network included (219 ms on this host for 8 MiB, seconds on a phone);
now it waits at most the step running when it arrives — about 5 ms at
1,000 notes and 80 ms at 10,000, the free's walk and the reprojection
after a stored picture. The "before" column is the same work on this
branch (the whole pass with its calls), not a build of the base. The
typical hold on a phone stays open.

## Documentation

Updated: the pages listed under Changes. Left alone: the design note
(dated), ADR-0032 (its §4 is the target this now meets for the
transfer), the application-api vocabulary notes that still argue
`DeleteForever`/`MoveNote`/`PurgeLabel` from "one command at a time"
(the record pass is still held; ADR-0038's built_note names the
read-in-the-writing-transaction work as not built).

## Findings to file

```yaml
dead_pooled_connection: an upload on a pooled connection that died
  with a network change waits its whole grown headers bound (about
  11 min for 10 MiB) before it is Unreachable; the transfer and every
  picture behind it wait (said in sync.md). pool_idle_timeout was not
  shortened; the no-progress bound is the fix named there
uploads_starve_downloads: uploads go first and the budget is 30 s, so a
  device with an upload backlog makes no download until it clears
downloads_fixed_bound: a download's body keeps the fixed 2-minute bound;
  a large picture on a link under ~85 kB/s never comes down, and its
  stall put-off would have to grow with it
cancel_starves_slow_uploads: every departure from the app cancels the
  upload in flight, so a person who leaves more often than an upload
  takes never gets it up (ADR-0021; said in attachments.md)
refused_sign_out_cancels: a SignOut refused because an editor would not
  seal still cancels the transfer and raises PassFinished { Cancelled };
  the account stays open and the next TransferPass starts again
```

## Follow-up

The record pass, `AttachmentBytes`, `Devices` and `RevokeDevice` still
hold the core across their calls (F151); the activity trap narrowed to
the record pass is F151's to delete. `download_blob` uses the shared
halves and keeps its async form. The browser worker (F099 phase 3)
takes the same `Call`/`Arrival` shape on its mailbox.
