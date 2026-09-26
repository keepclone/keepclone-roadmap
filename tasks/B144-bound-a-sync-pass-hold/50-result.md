# Result: B144

## Commit

Branch `fix/B144-bound-a-sync-pass-hold`, rebased onto 63f37ef, tip
**df182751a9c4f65f163f2a15dc896623095a420a**. Three commits:

```text
a8db40b fix(sync): give a request up when one of its phases outlasts its bound
1a17ed2 fix(sync): end a transfer pass at its budget and leave the rest owed
df18275 doc(sync): say what bounds a request and what ends a transfer pass

        Closes B144
```

## Summary

A sync pass could hold the core without end: `NativeHttp` built
`reqwest` with no timeout, and a transfer pass moved every owed picture
in one hold. Now every request is bounded by phase (10 s connect, 10 s
to the headers, 20 s for the body, 2 min on the phase that carries a
picture), an expired bound is `Unreachable`, a download whose body
stalled puts its address off, and a transfer pass ends `Completed` once
2 s on the engine's clock are spent, having made at least one call. No
message changed, no binding was regenerated, `mobile/` is untouched,
and the schedule is as it was.

Where to look: `ports.rs` (the port's new shape), `http/native.rs` (the
enforcement), `transfer.rs` (budget and put-off).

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
  the provider install stays first
core/crates/keepclone-sync/src/http.rs:
  a blob PUT carries Upload, a blob GET Download, the rest Nothing;
  AfterHeaders becomes BlobExchange::BodyLost for a blob call and an
  Unreachable ending for a record call
core/crates/keepclone-sync/src/transfer.rs:
  TRANSFER_BUDGET_MILLIS (2 000), checked after each upload and each
  download call; BodyLost on a GET waits the address out from the time
  the call gave up, on a PUT or DELETE ends the pass unreachable and
  keeps the row or the debt
core/crates/keepclone-sync/src/lib.rs:     re-exports Carries, RequestBounds, TRANSFER_BUDGET_MILLIS
core/crates/keepclone-sync/Cargo.toml:     tokio (native, "time") direct; tokio dev-dep ("net", "time")
core/Cargo.lock:                           the new edge only; no package added
core/crates/keepclone-core/src/api.rs:     its requests carry Nothing
core/crates/keepclone-core/tests/live_support/mod.rs: its Request literal
Offline fakes (engine.rs, account/notes.rs): Unreachable::BeforeHeaders
tests/support/fake_server.rs:
  on_each_blob_call (a hook, so the facade's tests can share the file),
  stall_body_of / unstall_blobs
tests/request_bounds.rs (new): silent server, slow upload, stalled
  body, a route that never connects, and a sync_pass over a
  short-bounded NativeHttp against the silent server
tests/attachments.rs: the upload budget, a download backlog over the
  budget, a stalled download put off, a download with no answer that
  puts nothing off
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
green at the tip: all three, and the six others added
gate at df18275:
  cargo fmt --check                       clean
  cargo clippy --all-targets -D warnings  clean
  cargo test                              1223 passed, 0 failed, 46 ignored (base: 1214)
  wasm-pack build bindings/wasm           Done
  grep Client::default() native.rs        nothing
  diff --stat messages.rs, bindings, mobile   empty
  cairn context native.rs / transfer.rs   each lists its trap
  cairn arch check                        exit 0, the base's 10 notices
silent listener, measured:
  the test's 300 ms bounds                a pass in 301.180249ms
  the default bounds (one-off run)        a pass in 10.002025485s
live run, own stack on :8094 (compose project keepclone-b144, removed after):
  live_account 6, live_attachments 3, live_convergence 18,
  live_session 2, live_sync 5: all passed
mutations (40-log.md): headers bound removed, connect bound removed,
  one short bound on uploads, budget check removed, put-off removed;
  each fails the test aimed at it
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
- **The put-off counts from after the call**, not from the `now` read
  before it, or a stall that took the whole bound would be put off into
  the past.
- **`ClientBuilder::build()` falls back to `reqwest::Client::new()`**:
  the builder returns a `Result`, `expect` is denied, and the only
  failures are the ones `Client::new()` panics on itself. Behaviour on
  that path is unchanged from `Client::default()`.
- **A connect test was added** (`request_bounds.rs`, a listener whose
  accept queue is full): the plan's step 5 listed three adapter tests,
  the acceptance criteria also ask for the connect bound.
- **A download-backlog budget test** beside the upload one, since the
  budget is checked in both loops.
- **`core/doc/architecture.md`'s index** gained the two traps and the
  budget in its rows, to keep the index true; the plan did not list it.
- tokio's dev-dependency adds `net` and `time`; `rt` and `macros` come
  from the workspace entry.

## Documentation

```yaml
core/doc/architecture/sync.md:
  new trap "Every request is bounded by phase, or a silent server holds
  the core" (binds http/native.rs, ports.rs), beside the adapter's
  traps; the tokio trap says the timer must be enabled and what the
  panic reads; "How a status is classified" names an expired bound
core/doc/architecture/attachments.md:
  upload answers gain the bound and the lost body; download answers
  gain the stalled body; the budget paragraph; new trap "A transfer
  that ends `Completed` may leave pictures owed" (binds transfer.rs)
core/doc/architecture/application-api.md: transfer-ends table row
core/doc/slices/sync/sync.md: "Where the cut runs" says the adapter bounds each phase
core/doc/architecture.md: index rows and the trap paragraph
store, F099 10-description.md: a bullet under "Left by F101 and F098"
  (uncommitted, as the store's git is not this session's)
left alone: every ADR (ADR-0042 gains no text; the trap sits on the
  sync page under its adapter), the design note
```

## Follow-up (findings to file)

- The stalled-body put-off starts at 2 s and doubles, but the next
  transfer is due 5 s after the last one started, so the first two
  put-offs have usually run out: a stalling picture is asked for first
  two or three more times, 2 min each, before others get ahead of it.
- A stalled or 404'd address becomes "wanted" and goes to the head of
  the download queue whenever its wait runs out (behaviour shared with
  the 404 path, older than this task).
- A 10 MiB picture on a link under about 85 kB/s never finishes inside
  its 2 min bound, and as the oldest pending row it is tried first on
  every pass; a bound that grows with the bytes wants the pass parked
  first (F150).
- A first sync pulls every page under one hold: each page is bounded,
  the count of pages is not.
- While uploads are owed, a pass whose uploads spend the budget makes no
  download; downloads wait for the upload backlog to clear (order
  unchanged, by design, noted for F150's budget sizing).
- 2 s is unmeasured; the device batch after F150 is where it is sized.
