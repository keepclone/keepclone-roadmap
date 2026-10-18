# F156 result

## Commit

Branch `feat/F156-core-hands-picture-uploads-to-the-shell`, cut from
`04eee9fc` (main), two commits, committed under the lead's permission:

```text
afbc29a1 feat(sync): let the core hand a picture upload to the shell and read its answer

The core sent every picture upload through its own HTTP client, so a
shell that can keep an upload going after the app is left had nothing
to take it from. Under the shell's mover the core now hands each owed
picture out as an order (the PUT as it builds it, the body in a file
copy) and reads the answer the shell brings back through the same
blob_answer and record_upload a pass uses. Retries, marks and cancels
stay the core's; the app stays on the core's own mover.

Closes F156

d115de0d doc(sync): say who carries a picture's upload and what the core keeps
```

The lead took over: `roady task start` and `roady task review` (none
run here), the store commit, and the code commits (made here, with the
lead's permission). Nothing was pushed.

## For the maintainer at the accept: the ADR revisions

Drafted here, as the plan names them; please read both:

- `doc/adr/0014-attachments-as-content-addressed-blobs.md`: §7 gains
  "An upload's bytes are carried by the core or by the shell, and every
  rule stays the core's" (the two movers, the three hand-out points, no
  order before the report or while full or stopped, nothing stored about
  what is out, what cancels an order, ADR-0021 named as where running
  after the app is left is decided); §8 gains one sentence (downloads run
  beside the shell's uploads without turns); a new claim r16 ("an
  upload's answer has one reading, whoever carried the bytes"); two
  alternatives (a shell reading the answer itself; storing what is out);
  `binds` adds the two `orders.rs`; a 2026-10-18 revision entry. `built`
  stays `full` (V15).
- `doc/adr/0038-one-rust-core-and-a-shell-per-platform.md`: the diagram
  adds "messages the shell answers: Lifecycle, picture upload orders";
  "The phones" gains a paragraph on a shell carrying an upload as
  messages, not a fourth port; the alternative "Handing sync to the
  operating system's background scheduler" is narrowed; a new
  alternative "A port for an upload's bytes, filled by the shell"; the
  Relations sentence that still called the lifecycle "a port" now says
  "a command" (the 2026-09-21 revision made it one); `built_note` names
  F156; a 2026-10-18 revision entry.

Both state the target only. ADR-0021, ADR-0042 and ADR-0044 are not
touched (F157's).

## Summary

The core can run with either mover, chosen once when the shell starts it
(`start(..., mover)` in the binding, `Session::moving_uploads`,
`Application::moving_uploads`; V1). Under the core's own mover nothing
changes but one thing: an attach makes a transfer due now (V3). Under the
shell's mover:

- `keepclone-sync/src/orders.rs`: what is owed (a pending row a note names,
  no delete owed, not marked; none while full or stopped; the notes walked
  only when a pending row is not out), the out set with each order's
  hand-out instant, the start report, an answer read through the pass's own
  `blob_answer` and `record_upload`, cancels. A pass plans no upload.
- `keepclone-core/src/application/orders.rs`: the hand-out points
  (`TransferPass`, the attaching `Edit`, `UploadsHeld`), file copies
  written as `<address>.partial` and renamed, the report's sweep, each
  answer with the transfer slot written as a one-upload pass would end it
  (V12), the cancels (removal, 507, 401, 426, let_go, closed-phase Start
  and SignOut).
- `messages.rs`: `UploadMover`, `UploadOrder` (token as `SecretString`,
  V8), `OrderHeader`, `OrderBounds`, `HeldUpload`, `UploadAnswer`,
  `CancelledUploads`; `Command::UploadsHeld`, `Command::UploadAnswered`;
  `CoreEvent::UploadsOrdered`, `CoreEvent::UploadsCancelled`.
- The session watches a 401 answered to an order and runs the server's
  drop, as for a pass.
- The app stays on the core's own mover (`core_bindings.dart` passes
  `UploadMover.core()`; `CoreBindings` unchanged).

Where to look first: `application/orders.rs` `answer_order` (the parity
rule), `application/transfer.rs` `ended` (V12), and
`tests/application_orders.rs`'s parity table.

## Acceptance Criteria

1. **Every answer leaves row, mark, account state and status as under the
   core's own mover; downloads go on while orders are out.**
   `every_answer_to_an_order_leaves_what_it_leaves_when_the_core_sends`
   runs 201, 200, 410, the server's 413, a proxy's 413, 400, a redirect
   (302), 507, 503, 429, 401, 426, no connection, no headers and no body,
   each under both movers through one fake server, and compares the
   picture's delivery, whether the account stores it, the log lines the
   answer raised and the whole status (ids blanked): equal for all 15.
   `the_answers_compared_leave_different_things_behind` shows the
   compared values differ between answers (so a merged reading would
   show). Red when the answer writes no slot (batch B below: the proxy's
   413 row differs). `a_pass_downloads_while_orders_are_out_and_sends_no_put`:
   the other device's picture arrives in the pass while an order is out,
   and the server sees no new PUT; red when a pass plans uploads under
   the shell's mover (2 PUTs).
2. **Start and the report.** `the_report_keeps_what_is_held_takes_its_answers_and_cancels_the_rest`
   (held and owed stays out, a kept 201 is taken and the note reads
   Delivered, a held order for a picture already stored is cancelled
   Listed, a lost owed picture is handed out, only the files of orders
   out remain, a `.partial` swept); `nothing_goes_out_and_no_answer_is_read_before_the_report`
   (after an open: no order on attach or pass, an early answer Done with
   no events and nothing written); `a_start_hands_nothing_out_until_the_next_report`;
   `the_report_hands_out_when_the_app_is_not_in_front` (Background, Start,
   report: the order goes out); the orders are among the report's own
   events, which the binding posts before the reply (actor.rs, unchanged);
   `a_start_with_no_account_open_drops_every_order` (session.rs: Every,
   directory emptied, and the report refused NoAccount). Red when
   `reported` starts true (three tests fail) and when the closed-phase
   cancel is removed.
3. **Removal, sign-out, the server's drop.**
   `a_picture_taken_off_its_note_cancels_its_order_and_its_late_answer`,
   `a_note_deleted_forever_cancels_its_pictures_order` (Listed cancel, file
   gone, late 201 Done with no events); session.rs:
   `a_sign_out_cancels_every_order_and_removes_every_copy`,
   `a_refused_sign_out_has_cancelled_the_orders_before_the_tables_go`
   (the store refuses the sign-out: the cancel and the empty directory
   are already there and the database is still bound, so the cancel runs
   before the tables), `an_order_answered_401_runs_the_servers_drop`
   (phase SignedOut, Every, directory empty),
   `a_sign_out_with_no_account_open_drops_every_order`. Red with the
   removal cancel off (2 fail) and let_go's cancel off (3 fail).
4. **An order carries the request as the core builds it.**
   `an_order_carries_the_put_the_core_sends_and_its_own_bounds`: the same
   owed picture on one database file is first sent by the core (captured
   whole by the fake server) and then handed out; the request rebuilt from
   the order (URL, headers with `Authorization` revealed, body read from
   the file, `Carries::Upload`) equals the core's own, and the bounds equal
   `RequestBounds::default()`'s connect, grown headers and body figures.
   `no_string_the_api_produces_carries_the_token_of_an_order`: the order's
   `authorization` reveals `Bearer device-token`, and the `Debug` of the
   attach's events does not contain it.
5. **Core's own mover unchanged; live tests.** `cd core && cargo test
   --no-fail-fast`: 2107 passed, 0 failed, 64 ignored; before the new tests
   the same tree ran 2082 passed, 0 failed, 64 ignored, so every existing
   test, `application_transfer.rs`'s B167 kept-upload tests among them,
   passes unchanged; the 25 new are 20 in `application_orders.rs` and 5 in
   `session.rs`. `an_attach_makes_a_transfer_due_now_under_the_cores_own_mover`
   (red with the line removed: due at last + 5000). Live tests on stack
   `keepclone-f156` (ports 8156/9156, maintenance every 2 s, removed after
   with its image): live_account 6/6, live_attachments 4/4, live_session
   2/2, live_sync 5/5, live_convergence 19/20.
   `a_label_deleted_for_good_leaves_no_copy_of_its_name` fails at
   `live_convergence.rs:497` (the offline flush answers `Completed`, the
   test expects `Unreachable`), and **fails the same way on base
   `04eee9fc`** against the same stack: it predates this branch. Reported
   to the lead to file. (A first run without the maintenance variable also
   failed the collected-purge test; it passes with it, as `doc/toolbox.md`
   says.)
6. **ADRs and pages.** ADR-0014 and ADR-0038 revised (above);
   `core/doc/architecture/attachments.md` (new section "Two movers" with two
   traps), `sync.md` (an order's bounds; a mover follows no redirect),
   `application-api.md` (the two commands, the two events, the token
   paragraph, `Session::moving_uploads`, Start), `bindings.md` (start's
   mover; trap "A struct carrying a SecretString crosses as a handle unless
   an override says not"). `cairn adr check`: no findings.
7. **Bindings, core gate, mobile gate.** Regenerated with
   `flutter_rust_bridge_codegen generate` and committed; a second run left
   the md5 of `frb_generated.rs` and every file under `lib/src/rust`
   identical (0 lines changed; `git status` clean). Collision check (the
   toolbox's perl line): printed nothing. `cargo fmt --check` clean;
   `cargo clippy --all-targets -- -D warnings` clean. Mobile gate below.

## Changes

```yaml
core/crates/keepclone-sync/src/orders.rs (new): Mover, Order,
  OrderAnswered, OrderEnded, Reported; orders_owed, order_of, order_out,
  cancels, take_report, order_answer
core/crates/keepclone-sync/src/transfer.rs: no uploads planned under
  Mover::Shell; record_upload writes into a caller's TransferMoved
core/crates/keepclone-sync/src/engine.rs: mover and orders_out fields,
  carried by with_policy
core/crates/keepclone-sync/src/lib.rs: the module and its exports
core/crates/keepclone-core/src/application/messages.rs: the vocabulary
core/crates/keepclone-core/src/application/orders.rs (new): hand-out,
  file copies, report, answers, cancels
core/crates/keepclone-core/src/application.rs: moving_uploads, dispatch
  of the two commands, the attach's hand-out or due-now, Start forgets
  what is out
core/crates/keepclone-core/src/application/transfer.rs: hand-out before
  a pass; V12 in ended; orders in stop_upload_of_removed_picture
core/crates/keepclone-core/src/application/session.rs: the mover,
  closed-phase cancel on Start and SignOut, let_go's cancel, the 401 watch
core/crates/keepclone-core/src/application/sync.rs, status.rs: Uploading
  while an order is out
core/crates/keepclone-core/src/account.rs: AccountError::FileCopy
core/crates/keepclone-core/src/account/attachments.rs: forwarding
core/bindings/flutter/src/api.rs, actor.rs: start's mover, passed to the
  session at spawn; tests updated
core/bindings/flutter/src/third_party/.../messages.rs: three enum stubs
  and the UploadOrder struct stub
core/bindings/flutter/src/frb_generated.rs, mobile/packages/keepclone_core/
  lib/src/rust/*: regenerated
mobile/lib/core/core_bindings.dart: passes UploadMover.core()
core/crates/keepclone-sync/tests/support/fake_server.rs: UploadFault::
  Answered and ::NotConnected; uploads() records every blob PUT whole
core/crates/keepclone-core/tests/support/fake_mover.rs (new): the
  hand-written mover and a copies directory guard
core/crates/keepclone-core/tests/application_orders.rs (new): 20 tests
core/crates/keepclone-core/tests/session.rs: 5 tests
docs and ADRs: as listed above
```

## Tests

```text
cd core && cargo fmt --check                                  clean
cd core && cargo clippy --all-targets -- -D warnings          clean
cd core && cargo test --no-fail-fast                          2107 passed, 0 failed, 64 ignored
  application_orders, 20 runs                                 20 x 20 passed
  session order tests (5), 20 runs                            20 x 5 passed
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate   then md5 before/after a second run: identical
  ... | grep 'randomly pick one' | perl ...                    printed nothing
cd core && cargo build -p keepclone-flutter                   ok
cd mobile/packages/keepclone_core && fvm flutter test         25 passed
cd mobile/packages/keepclone_core && fvm flutter analyze      no issues
cd mobile/packages/keepclone_core && fvm dart format .        0 changed
cd core && cargo ndk -t x86_64 clippy -p keepclone-flutter -- -D warnings   clean
cd core && cargo build --target wasm32-unknown-unknown -p keepclone-wasm    ok
cd core && cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm -- -D warnings   clean
cd mobile && fvm dart format .                                0 changed
cd mobile && fvm flutter analyze                              no issues
cd mobile && fvm flutter test                                 2439 passed
cd core && cargo build --release -p keepclone-flutter --lib --examples, then
cd mobile && fvm flutter test tool/measure                    6 passed
grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l               1
grep -rn "^import 'package:keepclone_core" mobile/test mobile/tool | wc -l  0
cairn arch check                                              no findings
cairn adr check                                               no findings
live tests (stack keepclone-f156)                             36 of 37; the one failure fails on base too
```

Not run: the toolbox import row's third line (`grep -rln
"revealSecret\|secretFromText"`), refused by the worktree harness for
its alternation; `mobile/lib` changed only in `core_bindings.dart`, which
names neither.

Each new test was run red against a build that breaks its claim:

```yaml
batch A (V12 check off; due-now line off; 401 watch off):
  the_status_reads_orders_out_and_each_answer_writes_the_slot: "a pass beside an order cleared the failure"
  an_attach_makes_a_transfer_due_now_under_the_cores_own_mover: due at +5000
  an_order_answered_401_runs_the_servers_drop: no PhaseChanged
batch B (copy written in place; no slot write on an answer; reported from
  the start; uploads planned under the shell's mover): 9 tests failed,
  among them the rename test (inode unchanged), the parity table (a
  proxy's 413 row), the report-wait tests, the no-PUT test (2 PUTs) and
  the file-copy test
batch C (removal cancel off; 507 cancel off; let_go's cancel off;
  closed-phase Start cancel off): the two removal tests, the 507 test,
  and four session tests
```

## Documentation

Updated: the two ADRs, `core/doc/architecture.md` (index line),
`attachments.md`, `sync.md`, `application-api.md`, `bindings.md`,
`core/doc/slices/application/application.md`, `core/doc/slices/sync/sync.md`.
Left alone: ADR-0021, ADR-0042, ADR-0044, ADR-0008, `doc/security.md`
(F157), every `mobile/doc` page (the app is unchanged).

## Follow-up

- `a_label_deleted_for_good_leaves_no_copy_of_its_name`
  (`live_convergence.rs:497`) fails on main `04eee9fc` against a fresh
  stack: the offline device's exit flush answers `Completed` where the
  test expects `Unreachable`. For the lead to file.
- F157 builds on: `start(..., UploadMover.shell(directory: ...))`,
  `UploadsHeld` once per Start or Open, reveal `authorization` only at
  the channel, forget on `Done`, keep on a refusal, at most 64 KiB of body.

## Noticed

- Under the shell's mover every writing command reads `owes_delete` once
  per order out (`orders_owing_delete`), as the transfer's own removal
  check reads once while an upload is out; no read while none is out.
