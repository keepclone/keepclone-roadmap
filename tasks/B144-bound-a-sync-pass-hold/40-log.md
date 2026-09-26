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
