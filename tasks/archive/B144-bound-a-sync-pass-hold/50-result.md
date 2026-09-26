# Result: B144

## Commit

Branch `fix/B144-bound-a-sync-pass-hold`, rebased onto 737b551, tip
**e185e52a62133da35ebc95e1045d1d1ebebebde6**. Six commits; only the
tip carries the keyword:

```text
1f57774 fix(sync): give a request up when one of its phases outlasts its bound
5121334 fix(sync): end a transfer pass at its budget and leave the rest owed
ff0f5a6 doc(sync): say what bounds a request and what ends a transfer pass
6a1079c fix(sync): keep a stalling picture from holding the core pass after pass
af020d9 doc(sync): say what a stall is put off for, and where a bound stops
e185e52 test(sync): pin that a stall never moves a picture ahead of newer ones

        Closes B144
```

## Summary

A sync pass could hold the core without end: `NativeHttp` built
`reqwest` with no timeout, and a transfer pass moved every owed picture
in one hold. Every request is bounded by phase (10 s connect, 10 s to
the headers, 20 s for the body, 2 min on the phase that carries a
picture), and an expired bound is `Unreachable`. A download whose body
stalled after the server answered puts that address off for a wait of
its own (4 min doubling to 1 h, counted after the call, kept apart from
the addresses a drawing waits on, honoured by a drawing's download too),
so a stalling picture cannot hold the core pass after pass. A transfer
pass ends `Completed` once 2 s on the engine's clock are spent, having
made at least one call. No message changed, no binding was regenerated,
`mobile/` is untouched, and the schedule is as it was.

Where to look: `ports.rs` (the port's shape), `http/native.rs` (the
enforcement), `transfer.rs` (budget and stall put-off).

## Changes

```yaml
core/crates/keepclone-sync/src/ports.rs:
  Request::carries (Carries: Nothing, Upload, Download); RequestBounds
  with the old client's figures as its Default, headers_for/body_for;
  Unreachable is an enum, BeforeHeaders or AfterHeaders. Compiles for
  wasm (std Duration only)
core/crates/keepclone-sync/src/http/native.rs:
  NativeHttp::with_bounds; connect_timeout on the client; the headers
  phase (send) and the body phase (bytes) each in tokio::time::timeout;
  the provider install stays first; the Client::new() fallback says in
  a comment why it never returns a client without the bound
core/crates/keepclone-sync/src/http.rs:
  a blob PUT carries Upload, a blob GET Download, the rest Nothing;
  AfterHeaders becomes BlobExchange::BodyLost for a blob call and an
  Unreachable ending for a record call
core/crates/keepclone-sync/src/transfer.rs:
  TRANSFER_BUDGET_MILLIS (2 000), checked after each upload and each
  download call. FIRST_STALL_WAIT_MILLIS (4 min) and
  LONGEST_STALL_WAIT_MILLIS (1 h): BodyLost on a GET puts the address
  off in stalled_blobs from the clock after the call, doubling each
  stall; owes_download and download_blob honour it; a user's sync ends
  the wait and keeps its length. BodyLost on a PUT or DELETE ends the
  pass unreachable and keeps the row or the debt
core/crates/keepclone-sync/src/engine.rs:  stalled_blobs beside wanted_blobs
core/crates/keepclone-sync/src/lib.rs:     re-exports Carries, RequestBounds, TRANSFER_BUDGET_MILLIS, the stall waits
core/crates/keepclone-sync/Cargo.toml:     tokio (native, "time") direct; tokio dev-dep ("net", "time")
core/Cargo.lock:                           the new edge only; no package added
core/crates/keepclone-core/src/api.rs:     its requests carry Nothing
core/crates/keepclone-core/tests/live_support/mod.rs: its Request literal
Offline fakes (engine.rs, account/notes.rs): Unreachable::BeforeHeaders
tests/support/fake_server.rs:
  on_each_blob_call and on_each_stall (hooks, so the facade's tests can
  share the file), stall_body_of / unstall_blobs
tests/request_bounds.rs (new): silent server, slow upload, stalled
  body, a route that never connects, and a sync_pass over a
  short-bounded NativeHttp against the silent server
tests/attachments.rs: the upload budget, a download backlog over the
  budget, a stalled download put off, a stall not asked for again on
  the passes that follow, a second stall put off for longer, the
  put-off counted after the call, a drawing inside the put-off asking
  nothing, a stalled picture back in recency order behind a newer one
  when its put-off ends, a download with no answer that puts nothing
  off
```

## Tests

```text
red at the base (b4eb290):
  a_server_that_never_answers_is_unreachable_within_the_bound
    panicked: still waiting on a silent server after 15s
  a_pass_against_a_server_that_never_answers_ends_unreachable
    panicked: a pass still held after 15s
  a_transfer_owing_more_than_its_budget_moves_one_and_leaves_the_rest
    left: 3  right: 1
red at df18275 (review round 1):
  a_stalled_download_is_not_asked_for_again_on_the_passes_that_follow
    left: [true, true, false]  right: [false, false, false]
  a_download_that_stalls_again_is_put_off_for_longer
    assertion failed: !asked_for(&account.server, &first)
mutation pins (pass at df18275, fail under their mutation):
  the_put_off_for_a_stall_runs_from_when_the_call_gave_up    (count from before the call)
  a_drawing_asking_for_a_stalled_picture_within_its_put_off_asks_nothing (drawing ignores the wait)
  a_stalled_picture_goes_back_in_recency_order_when_its_put_off_ends (a stall also put in wanted_blobs)
full gate at db35dca (on 8c3fac5; the tree under core/ is identical to
the tip e185e52, since 737b551 touches mobile/ only):
  cargo fmt --check                       clean
  cargo clippy --all-targets -D warnings  clean
  cargo test                              1241 passed, 0 failed, 46 ignored (80 binaries)
  wasm-pack build bindings/wasm           Done (at e185e52)
  grep Client::default() native.rs        nothing
  diff --stat messages.rs, bindings (from b4eb290), mobile (from 737b551)   empty
  cairn context native.rs / transfer.rs   the bounds trap; the Completed trap and the stall trap
  cairn arch check                        exit 0, the base's 10 notices
silent listener, measured:
  the test's 300 ms bounds                a pass in 301.180249ms
  the default bounds (one-off run)        a pass in 10.002025485s
live run, own stack on :8094 (compose project keepclone-b144, built
  from the branch, removed after), at df18275 and again at e185e52:
  live_account 6, live_attachments 3, live_convergence 18,
  live_session 2, live_sync 5: all passed both times
mutations (40-log.md): headers bound removed, connect bound removed,
  one short bound on uploads, budget check removed, put-off removed,
  put-off counted from before the call, drawing ignoring the put-off,
  a stall also put among the wanted addresses; each fails the test
  aimed at it
```

The status half of the first criterion (`is_offline`,
`last_attempt_failed`, health `Blocked` after an `Unreachable` ending)
is carried by the existing `application_sync.rs` tests
(`a_transfer_that_cannot_reach_the_server_reads_offline` and the record
pass's); a timeout reaches the status as that same ending. No
session-level test over a real listener was added: the harness has no
cheap way to put a `Session` on a socket.

No device step: nothing in `mobile/` or the binding changed, and the
actor's runtime already enables the timer.

## Deviations from the plan

- **`Unreachable` is an enum**, not a struct with a flag, and the
  engine adds `BlobExchange::BodyLost` so only a blob download acts on
  it. The plan named the fact, not the shape.
- **A lost body on a `PUT` or a `DELETE`** ends the pass unreachable
  and keeps the row pending or the delete owed. The plan spoke only of
  downloads; this is what "keeps nothing" means for the other two.
- **The stalled-body put-off is not `wait_longer`'s** (the plan's
  words): it has its own wait, 4 min doubling to 1 h, apart from
  `wanted_blobs`, and a drawing's download honours it. The plan's
  2-second put-off left the core held by a stalling picture most of the
  time (review round 1).
- **`ClientBuilder::build()` falls back to `reqwest::Client::new()`**:
  the builder returns a `Result`, `expect` is denied, and the only
  failures are the ones `Client::new()` panics on itself. Said in a
  comment, since the core has no logger.
- **A connect test was added** (`request_bounds.rs`, a listener whose
  accept queue is full): the acceptance criteria ask for the connect
  bound.
- **A download-backlog budget test** beside the upload one, since the
  budget is checked in both loops.
- **`core/doc/architecture.md`'s index** gained the traps and the
  budget in its rows, to keep the index true; the plan did not list it.
- tokio's dev-dependency adds `net` and `time`; `rt` and `macros` come
  from the workspace entry.

## Documentation

```yaml
core/doc/architecture/sync.md:
  trap "Every request is bounded by phase, or a silent server holds the
  core" (binds http/native.rs, ports.rs): the figures, why by phase,
  why the adapter enforces them, an expired bound keeps nothing, the
  connect bound covers a new connection only (a pooled connection that
  died waits the picture bound), and the browser cannot bound connect.
  The tokio trap says the timer must be enabled and what the panic
  reads; "How a status is classified" names an expired bound
core/doc/architecture/attachments.md:
  upload answers gain the bound and the lost body; download answers
  gain the stalled body; the budget paragraph; traps "A transfer that
  ends `Completed` may leave pictures owed" and "A stalled download's
  put-off has to outlast the stall" (both bind transfer.rs)
core/doc/architecture/application-api.md: transfer-ends table row
core/doc/slices/sync/sync.md: "Where the cut runs" says the adapter bounds each phase
core/doc/architecture.md: index rows and the trap paragraph
store, F099 10-description.md: a bullet under "Left by F101 and F098",
  saying fetch cannot separate connect from headers (uncommitted, as
  the store's git is not this session's). F150's line about shrinking
  the stall wait was written, then superseded by F150's own
  preparation, whose `stall_wait` decision leaves the wait to F151 to
  re-size; not re-added
left alone: every ADR (ADR-0042 gains no text; the trap sits on the
  sync page under its adapter), the design note
```

## Follow-up (findings to file)

- A stalled download reads the device as offline and health Blocked,
  though the server answered: the pass ends `Unreachable` because no
  outcome says "a picture stalled" without a message change.
- A pooled keep-alive connection (reqwest keeps idle ones 90 s) that
  died with a network change skips the connect phase, so an upload on
  it waits the full 2-minute picture bound; F150 may shorten
  `pool_idle_timeout`.
- The browser's `fetch` adapter cannot bound connect apart from the
  headers: a browser upload to a dead route waits the full picture
  bound (F099 is told).
- A 10 MiB picture on a link under about 85 kB/s never finishes inside
  its 2 min bound, and as the oldest pending row it is tried first on
  every pass; a bound that grows with the bytes wants the pass parked
  first (F150).
- A first sync pulls every page under one hold: each page is bounded,
  the count of pages is not.
- While uploads are owed and spend the budget, a pass makes no
  download; downloads wait for the upload backlog to clear.
- 2 s is unmeasured; the device batch after F150 is where it is sized.
