# Log: B144

## Baseline at b4eb290 (branch fix/B144-bound-a-sync-pass-hold)

```text
cargo fmt --check                        clean
cargo clippy --all-targets -D warnings   Finished `dev` profile (clean)
cargo test                               1214 passed, 0 failed, 46 ignored (79 binaries)
grep "Client::default()" native.rs       27:  client: reqwest::Client::default(),
git diff --stat b4eb290 -- messages.rs core/bindings mobile   (empty)
cairn arch check                         exit 0; 10 notices (unused), none new
```

The first baseline `cargo test` raced an edit to the shared
`tests/support/fake_server.rs` (the file is compiled into keepclone-core's
tests too, where `super::ManualClock` does not resolve); the edit was set
aside, the baseline rerun on the clean base, and the fake's clock hook
became a plain `Fn()` so the facade's copy of the file compiles.

## Red at the base

Written against the base's API: the held tests use `NativeHttp::new()`
and a `Request` without the new field, the budget test a local 2 000 ms
constant, since neither the short-bounds constructor nor the exported
budget existed yet. Both switch to them with the fix.

```text
request_bounds  a_server_that_never_answers_is_unreachable_within_the_bound
                  panicked: still waiting on a silent server after 15s
request_bounds  a_pass_against_a_server_that_never_answers_ends_unreachable
                  panicked: a pass still held after 15s
attachments     a_transfer_owing_more_than_its_budget_moves_one_and_leaves_the_rest
                  assertion `left == right` failed  left: 3  right: 1
```

## Mutations, each against the finished code

```text
headers bound removed (send() awaited bare)
  request_bounds: never_answers, pass_against_silent  -> panicked at GIVE_UP (15 s)
                  upload_still_sending                -> FAILED (short request answered)
connect_timeout removed from the client
  request_bounds: route_that_never_connects           -> FAILED  took 5.001882539s
headers_for(Upload) = headers (one short bound)
  request_bounds: upload_still_sending                -> FAILED
spent_budget() always false
  attachments: transfer_owing_more_than_its_budget    -> left: 3 right: 1
               download_backlog_past_the_budget       -> two downloaded, one expected
BodyLost arm without wait_longer
  attachments: download_whose_body_stalls_is_put_off  -> FAILED
```

The connect test needs a route that swallows the SYN on the host: a
tokio `TcpSocket` listening with backlog 1, its queue filled and never
accepted. Linux then drops further SYNs, so the connection never forms;
the mutation run above is what shows it is the connect bound that ends
it, not the upload's 5 s headers bound.

## Decisions taken in execution

- `Unreachable` became an enum (`BeforeHeaders`, `AfterHeaders`) rather
  than a struct with a flag; the engine maps `AfterHeaders` to a
  `BlobExchange::BodyLost` so only a blob call acts on it. A record call
  and a blob `PUT`/`DELETE` read it as unreachable; a `DELETE` whose
  body was lost stays owed, since whether it landed is unknown.
- `reqwest::ClientBuilder::build()` returns a `Result` and the workspace
  denies `expect`. The fallback is `reqwest::Client::new()`, which is
  reqwest's own panic for the same failure (a TLS backend or resolver
  that cannot start); `connect_timeout` adds no way for the build to
  fail. Behaviour on that path is what `Client::default()` gave before.
- The put-off for a stalled body runs from the clock *after* the call,
  not the `now` read before it: a stall costs the whole body bound, so
  a wait counted from before it would have expired already.
- The first commit carries the bounds and the stalled-body put-off, the
  second the budget; the test hook for the budget
  (`FakeServer::on_each_blob_call`) went with the second.

## Rebased onto 63f37ef (D022) at the lead's word

The two code commits were rebased onto 63f37ef before the doc commit;
the new trap "One record pass is in flight per device" sits earlier on
`sync.md` and did not meet any hunk of this task. The gate below ran on
the rebased tip.

## Gate at the tip df18275

```text
cargo fmt --check                        clean
cargo clippy --all-targets -D warnings   Finished `dev` profile [unoptimized + debuginfo] target(s) in 6.53s
cargo test                               1223 passed, 0 failed, 46 ignored (80 binaries)
wasm-pack build bindings/wasm --release --target web
                                         [INFO]: ✨   Done in 28.09s
grep -n "Client::default()" native.rs    (nothing)
git diff --stat b4eb290 -- messages.rs core/bindings mobile   (empty; also from 63f37ef)
git diff 63f37ef -- core/Cargo.lock      + "tokio" under keepclone-sync's dependencies; no package added
cairn context native.rs                  Every request is bounded by phase, or a silent server holds the core
cairn context transfer.rs                A transfer that ends `Completed` may leave pictures owed
cairn arch check                         exit 0; the same 10 notices
```

## Measured

```text
a pass against a silent server, the test's bounds (300 ms):  301.180249ms
a pass against a silent server, the default bounds (10 s):   10.002025485s
  (a one-off run of the same test with NativeHttp::new(), not committed)
```

## Live run against a stack of my own

`WEB_PORT=9094 BACKEND_PORT=8094 docker compose -p keepclone-b144 up
--build -d backend`, built from this branch; torn down with `down -v`
afterwards.

```text
live_account      ok. 6 passed
live_attachments  ok. 3 passed
live_convergence  ok. 18 passed
live_session      ok. 2 passed
live_sync         ok. 5 passed
```

No "timers are disabled" panic: `#[tokio::test]` enables the timer.

## Review round 1 (on df18275): the stall put-off was a production limit

The reviewer showed the stalled-body put-off did not keep a stalling
picture from holding the core. The stall spends the 2-minute picture
bound, the next transfer is stamped due `last + 5 s` at dispatch and so
is due at once, the 2 s put-off was over before it began, and the
address sat in `wanted_blobs`, which puts it at the head of the queue.
Fixed in this task (the maintainer's rule: a known production limit is
a bug): a stall has its own wait, `FIRST_STALL_WAIT_MILLIS` (4 min,
twice the picture bound) doubling to `LONGEST_STALL_WAIT_MILLIS` (1 h),
counted from the clock after the call, kept in a `stalled_blobs` map
apart from `wanted_blobs`. `download_blob` (a drawing) honours it too:
the shell asks again each time a picture is drawn, which would have
been the same loop by another door; inside the wait it answers the
stall's `Ended(Unreachable)` without a request. A sync the person asks
for ends the wait and keeps its length.

Red at df18275, with every keepclone-sync source touched first:

```text
a_stalled_download_is_not_asked_for_again_on_the_passes_that_follow
  assertion `left == right` failed  left: [true, true, false]  right: [false, false, false]
a_download_that_stalls_again_is_put_off_for_longer
  panicked: assertion failed: !asked_for(&account.server, &first)
```

`the_put_off_for_a_stall_runs_from_when_the_call_gave_up` and
`a_drawing_asking_for_a_stalled_picture_within_its_put_off_asks_nothing`
are mutation pins: the first passes at df18275 (it already counted from
after the call), the second pins the new drawing rule.

```text
put-off counted from the clock read before the call (the reviewer's N1)
  -> the_put_off_for_a_stall_runs_from_when_the_call_gave_up FAILED, the other 4 ok
download_blob ignores the stall put-off
  -> a_drawing_asking_for_a_stalled_picture_within_its_put_off_asks_nothing FAILED, the other 4 ok
```

A stale build answered one run: before the fix the put-off test first
failed against df18275 with the second pass asking the address again,
which the source could not do; an `eprintln!` in `owes_download` then
printed nothing and the test passed. Touching only `tests/*.rs` had not
been enough; from then on every run touched the crate's `src/` too.

Also in the round: the narration in the new sync.md and attachments.md
text is gone; the connect bound is said to cover a new connection only
(a pooled keep-alive connection that died skips the connect phase); the
`Client::new()` fallback got a comment saying why it never returns a
client without the bound (no logger in the core to log it once); F099's
bullet says `fetch` cannot bound connect apart from the headers.

`Closes B144` had landed on df18275 already; the doc commit was
rewritten to "Part of B144." so only the tip carries the keyword.

## Gate at cad49e1 (round 2, on 63f37ef)

```text
cargo fmt --check                        clean
cargo clippy --all-targets -D warnings   Finished `dev` profile [unoptimized + debuginfo] target(s) in 7.61s
cargo test                               1227 passed, 0 failed, 46 ignored (80 binaries)
wasm-pack build bindings/wasm            [INFO]: ✨   Done in 1m 17s
grep -c "Client::default()" native.rs    0
git diff --stat b4eb290 -- messages.rs core/bindings mobile   (empty)
cairn context native.rs, transfer.rs     Every request is bounded by phase, ...
                                         A transfer that ends `Completed` may leave pictures owed
                                         A stalled download's put-off has to outlast the stall
cairn arch check                         exit 0
```

## Rebased onto 2b5d1bd (B145) at the lead's word

63f37ef..2b5d1bd touches four files, all under mobile/. After the
rebase `git diff cad49e1 9616474 --stat -- core` is empty, so the gate
above stands for the rebased tip 9616474 and was not re-run;
`git diff --stat 2b5d1bd 9616474 -- mobile core/bindings messages.rs`
is empty.

## Re-check at 9616474: nothing pinned "a stall stays out of wanted"

The reviewer added `self.wait_longer(address, now)` beside
`put_off_stalled` and all 44 attachments tests passed: in every stall
test the stalled picture was first by note recency anyway, and
`owes_download` reads the stall before the wait. The new test,
`a_stalled_picture_goes_back_in_recency_order_when_its_put_off_ends`,
stalls the older of two pictures, lets a newer note's picture arrive
during the put-off, and after the wait needs the newest asked for
first. Under the reviewer's mutation:

```text
a_stalled_picture_goes_back_in_recency_order_when_its_put_off_ends ... FAILED
  asked ["/attachment/blobs/bcb438cf…"]   (the stalled one first, stalling again)
test result: FAILED. 44 passed; 1 failed
```

Three pictures in all, as asked; the third arrives after the stall,
because with all three present at once the stalled one is either first
by recency or reached only after the others have come down.

The trap now says the wait lives in memory on the engine (a restart
asks again at once), `core/doc/architecture.md`'s long line is wrapped,
and F150's description in the store gains the line that its parked
pass should shrink the stall wait (uncommitted).

The doc changes were amended into the doc commit, whose footer became
"Part of B144."; the test is the new tip and carries `Closes B144`.

```text
tip df120f3; git diff --stat 9616474 df120f3 -- core
  tests/attachments.rs +34, core/doc/architecture.md, attachments.md  (tests and docs only)
cargo fmt --check                        clean
cargo clippy --all-targets -D warnings   Finished `dev` profile [unoptimized + debuginfo] target(s) in 9.71s
cargo test -p keepclone-sync             182 passed, 0 failed, 6 ignored
cairn context transfer.rs                lists the stall trap; cairn arch check exit 0
```

The rest of the gate stands from cad49e1: the diff to it under core/ is
tests and docs only.

F150's line did not survive: F150 was prepared in the meantime and its
description rewritten, with a `stall_wait` decision of its own (the
wait stays until F151 parks the drawing's call, which re-sizes it). The
point is carried there; the line was not re-added.

## Rebased onto 114b560 (B143), then 8c3fac5 (B138), then 737b551 (B121)

At the lead's word, each by sha. No conflict at any step; B143's
`sync.md` and `engine.rs` hunks did not meet this branch's. The full
gate ran on db35dca (on 8c3fac5) after touching every Rust source
under core/crates, and the wasm build, greps and cairn on the final
tip; 737b551 touches mobile/ only (`git diff --stat 8c3fac5 737b551 --
core` and `git diff --stat db35dca e185e52 -- core` both empty).

```text
tip e185e52a62133da35ebc95e1045d1d1ebebebde6
cargo fmt --check                        clean
cargo clippy --all-targets -D warnings   Finished `dev` profile [unoptimized + debuginfo] target(s) in 7.72s
cargo test                               1241 passed, 0 failed, 46 ignored (80 binaries)
wasm-pack build bindings/wasm            [INFO]: ✨   Done in 30.84s
grep -c "Client::default()" native.rs    0
git diff --stat b4eb290..HEAD -- messages.rs core/bindings   (empty)
git diff --stat 737b551 HEAD -- mobile core/bindings messages.rs   (empty)
cairn context native.rs, transfer.rs     the three traps
cairn arch check                         exit 0
live run, own stack :8094 from e185e52   account 6, attachments 3, convergence 18,
                                         session 2, sync 5: all passed
```
