# Plan: bound how long a sync pass can hold the core

## Analysis

```yaml
the adapter:   core/crates/keepclone-sync/src/http/native.rs
  NativeHttp::default() builds reqwest::Client::default(): no connect,
  headers or body bound. send() awaits builder.send() (resolves when the
  headers are in; a PUT's body is written before that) and then
  answer.bytes(); either error is Unreachable
the port:      core/crates/keepclone-sync/src/ports.rs
  Request { method, url, headers, body }; Unreachable is a unit struct;
  "a timeout" is already listed as one of its causes in the doc comment
who builds a Request:
  keepclone-sync/src/http.rs  SyncEngine::request(), for exchange()
                              (records) and blob_exchange() (PUT, GET,
                              DELETE of a blob)
  keepclone-core/src/api.rs   build(), for enrolment and the account's
                              own endpoints
  keepclone-core/tests/live_support/mod.rs:287, a live test helper
Http impls:    NativeHttp; FakeServer (sync tests/support); Offline in
               engine.rs and account/notes.rs; CannedServer in
               keepclone-core/tests/session.rs
the transfer:  core/crates/keepclone-sync/src/transfer.rs
  transfer_steps(): stopped? -> the free (one transaction) ->
  upload_owed() loops every pending row a note names, oldest first ->
  download_missing() loops the queue (wanted first, then by note
  recency, only once pulled_to_end). Nothing bounds either loop
  fetch_blob(): an Ended(Unreachable) is returned as is; only a 404 or
  a refusal calls wait_longer()
the runtime:   tokio is already compiled with net and time (reqwest's own
               native dependency). The phone's actor builds a
               current-thread runtime with enable_all (bindings/flutter,
               tokio features net+time); #[tokio::test] enables all
the status:    keepclone-core/src/application/sync.rs
  an Unreachable ending sets is_offline and last_attempt_failed for the
  slot it ends (record pass or transfer); health Blocked, loudness Calm
  until stale (status.rs). Completed clears the transfer's failure.
  notes_with_pictures_owed, has_undelivered_work and
  attachments_not_on_device are read from rows, not from the outcome
the shell:     mobile/lib/core/core_sync.dart reads nothing out of
               Transfer but that it answered; the clock runs on
               Schedule.next_transfer_at = last_transfer_at + 5 s, stamped
               when the pass is dispatched
the browser:   no fetch adapter exists (http.rs gates `native` on
               not-wasm); F099 owns it ("Left by F101 and F098")
```

```text
SD  one request, bounded by phase (native)

 engine            NativeHttp                         server
   | send(req) ---> | connect ............ <= 10 s ---->|
   |                | write request + body ------------>|  headers phase:
   |                | wait for status + headers <-------|  10 s, or 2 min
   |                |                                   |  for a blob PUT
   |                | read the body <-------------------|  body phase:
   |                |                                   |  20 s, or 2 min
   |<-- Response ---|                                   |  for a blob GET
   |<-- Unreachable | any bound expired: the request future is dropped,
   |                | reqwest closes the connection; nothing is kept
```

## Implementation Strategy

**1. The bounds: figures beside the port, enforcement in the adapter.**
A request says which of its phases carries a picture (none, the headers
phase of an upload, the body phase of a download); the figures for each
kind live in one target-agnostic type in `keepclone-sync` beside the
`Http` port, with the old client's numbers as its default; `NativeHttp`
is built from that type and enforces it. Why the adapter enforces and
the engine does not: only the adapter sees where the headers end and
the body begins, and each target has its own timer (tokio here, an
`AbortController` beside `fetch` in the browser). The browser's adapter
reads the same kind off the same `Request` and the same default
figures, so nothing is decided twice.

Rejected on the way:

```yaml
a single total timeout per request (reqwest's RequestBuilder::timeout):
  cannot tell a silent server from an upload still sending; either a
  silent server holds for 2 min or a slow upload is cut
the adapter infers the kind from method and Content-Type:
  a blob GET and a record GET look the same without reading the path
a timer above the adapter (a Sleep port raced in the engine):
  cannot see the phase boundary, and each target implements a port
  anyway
figures on the Request (durations per call):
  a test could not shorten them without shortening the engine's; with
  figures on the adapter, a test builds NativeHttp with short bounds
```

**2. Connect bound.** `ClientBuilder::connect_timeout` at the headers
figure (10 s), so a route that swallows the SYN fails in 10 s even
under an upload's 2-minute headers phase. The old client could not
split connect from headers (`package:http`); reqwest can. The headers
and body bounds are `tokio::time::timeout` around `send()` and
`bytes()`: precise per phase, and tokio's timer is already in the
graph through reqwest.

**3. A stalled body puts the address off.** The port's failure says
whether the headers had come back. `fetch_blob` then calls
`wait_longer` for an address whose body stalled (the server answered;
the failure is about that picture) and still ends the pass
`Unreachable`, as the old client did; no headers in time puts nothing
off (the route, not the picture). Without it a bound introduces a loop
the unbounded code did not have: a picture too slow for its body bound
is asked for first on every pass, 2 minutes each time, and nothing
behind it downloads.

**4. The transfer budget.** A time budget on the engine's `Clock`,
measured from the pass's start and checked after each blob call (an
upload or a download, whatever it answered): once spent, the pass ends
`Completed` and the rest stays owed. The first call always happens, so
every pass makes progress. Order is unchanged: uploads (the only copy)
before downloads.

Why time and not a count or bytes: the thing bounded is the hold, which
is time; a count of one starves everything behind an upload that is
refused on every pass (`rejected`, oldest first) while a time budget
spends a few milliseconds on it and goes on; bytes are a proxy for time
that misses the link's speed. And the engine's tests run on a
`ManualClock` nobody advances within a pass, so no existing test moves.

**5. Status honesty.** A timeout is `Unreachable` (the pass ends,
`is_offline`, `last_attempt_failed`, health `Blocked`, calm until
stale), as the old client classified it. A budget-ended transfer is
`Completed`: nothing failed, and what is still owed is already said by
`notes_with_pictures_owed`, `has_undelivered_work` and
`attachments_not_on_device`, which read rows. Neither needs a word the
vocabulary lacks, so no message changes.

```text
SD  a transfer pass with more owed than its budget

 tick 1   free; upload A (1.4 s); upload B (0.9 s) -> 2.3 s >= 2 s: end
          Completed; C, D pending; status: note still in
          notes_with_pictures_owed
 +5 s     (schedule: last_transfer_at + INTERVAL, unchanged)
 tick 2   free; upload C; upload D; downloads while budget remains
```

### Defaults taken, each open to veto

```yaml
figures:        10 s headers / 20 s body / 2 min on a picture's phase,
                the old client's (api_timeouts.dart)
  alternative:  shorter blob bounds for the hold's sake (a 10 MiB upload
                on a slow link then never completes)
connect_bound:  10 s on every request, new here
  alternative:  none, as the old client: a dead route on an upload
                holds the core for the 2-minute headers bound
stalled_body:   put the address off and end the pass, as the old client
  alternative:  leave it out and file it; a too-slow picture is then
                retried first on every pass
budget_unit:    time on the engine's clock
  alternative:  one picture per pass (simplest; starves behind a
                rejected upload) or a byte count
budget_size:    2 s, unmeasured: a command behind a transfer waits at
                most the budget plus one request
  alternative:  the old client's 1 min, which F150 may take once the
                pass is parked and the budget no longer holds anyone
next_pass:      the schedule is unchanged (5 s after the pass started)
  alternative:  due at once while pictures are owed (more throughput,
                a schedule change the shell's clock would follow)
timeout_is:     Unreachable (offline)
  alternative:  ServerUnavailable, which needs a status a timeout does
                not have: a message change
```

### Figures: which are measured and which are taken

```yaml
taken from the old client: 10 s, 20 s, 2 min (itself "chosen without
                           measurement": 10 MiB at about 85 kB/s)
chosen here:               10 s connect (= the headers figure); 2 s budget
measured in this task:     nothing is required to pass the gate. The
                           executor records, from the new tests and one
                           by-hand live run, how long a pass against a
                           silent listener takes (bound + scheduling)
still open, not this task: the typical hold times on a phone link (the
                           design note's still_open), for the device
                           batch after F150, which may resize the budget
```

## Files to Modify

```yaml
core/crates/keepclone-sync/src/ports.rs:
  Request says which phase carries a picture; Unreachable says whether
  the headers had come back; the bounds' figures and their default
  (target-agnostic, compiled for wasm too)
core/crates/keepclone-sync/src/http/native.rs:
  built from the figures (default = the old client's), connect bound
  on the client, the two phase bounds around send() and bytes(); a
  constructor a test uses to shorten them; the provider install stays
  first in default()
core/crates/keepclone-sync/src/http.rs:
  request() marks a blob PUT as an upload, a blob GET as a download,
  everything else as neither
core/crates/keepclone-sync/src/transfer.rs:
  the budget constant and its check in upload_owed and
  download_missing; fetch_blob puts off an address whose body stalled
core/crates/keepclone-sync/src/lib.rs:
  re-export what the port gained
core/crates/keepclone-sync/Cargo.toml:
  tokio (native target, feature time) for the adapter: a direct edge to
  a crate already in the graph with that feature, nothing new built;
  tokio as a dev-dependency (rt, macros, net, time) for the held tests
core/crates/keepclone-core/src/api.rs:
  build() marks its requests as carrying no picture
core/crates/keepclone-core/tests/live_support/mod.rs:
  its Request literal
Http fakes (FakeServer, the two Offline, CannedServer):
  only if the Unreachable shape change reaches them
tests (names the executor's):
  keepclone-sync: a held-response test on the adapter and on a pass,
  against a real TcpListener; a slow-upload test; the budget test and
  the stalled-download test in tests/attachments.rs over FakeServer
core/doc/architecture/sync.md:
  a trap under ADR-0042, beside "The native adapter needs a tokio
  runtime": the bounds, why by phase, why the upload's generous bound
  is the headers phase, the connect bound, a timeout is Unreachable and
  keeps nothing, and why an adapter without them freezes the app now
  and holds the one-pass guard for ever once the pass is parked. Binds
  http/native.rs and ports.rs. The tokio trap gains that the runtime's
  timer must be enabled. "How a status is classified" says a bound
  that expires is Unreachable
core/doc/architecture/attachments.md:
  "The transfer runs beside the flush": the budget, and a trap binding
  transfer.rs (a pass that ends Completed may leave pictures owed; the
  owed fields say so, not the outcome); the download answers gain the
  stalled body
core/doc/architecture/application-api.md:
  the "transfer ends" table gains a row: Completed at its budget with
  pictures still owed, failed no, offline no
core/doc/slices/sync/sync.md:
  "Where the cut runs": the request says what it carries, the adapter
  bounds it
the store, F099's 10-description.md ("Left by F101 and F098"):
  one bullet: the fetch adapter owes the same bounds, reading the kind
  off Request and the figures from the default beside the port; the
  headers phase ends when fetch() resolves, the body phase is the
  arrayBuffer() read
```

## Task Checklist

1. Baseline: run the core gate at the base and record it; write the
   held-response test and the budget test first and confirm both red
   (the held test needs an outer timeout of its own as its failure,
   since at the base it never returns).
2. Extend the port (`ports.rs`): the kind a request carries, the
   figures and their default, the failure that says whether headers
   came back. Update every `Request` construction and every `Http` fake.
3. `NativeHttp`: build the client with the connect bound; bound
   `send()` and `bytes()` by the request's kind; the short-bounds
   constructor. Tokio in `Cargo.toml` as above.
4. `http.rs`: mark blob PUT and GET; `api.rs`: mark nothing.
5. Prove on the adapter: a listener that accepts and never answers is
   `Unreachable` within the headers bound; a listener that reads an
   upload slower than the headers bound but within the upload bound is
   answered; a listener that sends headers then stalls the body is
   `Unreachable` with the headers seen.
6. Prove on a pass: a `SyncEngine` over the short-bounded `NativeHttp`
   pointed at a silent listener ends `sync_pass` with `Unreachable` in
   bounded time. Claim for the status: a pass the bound ended reads
   `is_offline`, `last_attempt_failed`, health `Blocked`; the existing
   `Unreachable` status tests in `keepclone-core/tests/application_sync.rs`
   carry the second half, and a session-level test is added only if the
   harness can reach a silent listener cheaply.
7. The budget in `transfer.rs`. Prove: more owed than the budget ends
   after the call that spent it, at least one picture moved; the next
   pass continues from what is left; the owed note stays in
   `notes_with_pictures_owed` until its last picture goes; the outcome
   is `Completed`. Red at the base.
8. The stalled download. Prove: an address whose body stalled is not
   asked for first by the next pass, and a download that got no
   headers puts nothing off.
9. Docs: the two traps, the tokio trap's timer sentence, the classified
   statuses, the attachments page, the application API's table, the
   slice page. Then F099's bullet in the store.
10. Run the gate; run the live attachment tests against a stack of
    your own once (`doc/toolbox.md`), and record the silent-listener
    timing in the log.

## Boundaries

```yaml
messages:     core/crates/keepclone-core/src/application/messages.rs is
              not touched: no Reply, Command, Status, Transfer or
              PassOutcome field or variant changes, so no binding is
              regenerated and mobile/ is not touched. If a step seems to
              need one, stop and report it: a message change takes the
              runs-alone slot
pass shape:   pass.rs, push.rs, fetch.rs, engine.rs's pass entry points
              keep their structure: no parking, no select loop, no
              cancellation, no change to the order of a pass's steps or
              the transfer's (free, uploads, downloads). That is
              F150/F151
the actor:    core/bindings/flutter/src/actor.rs is not touched; its
              runtime already enables the timer
the schedule: INTERVAL_MILLIS and schedule_over() in
              keepclone-core/src/application/sync.rs are not touched,
              nor the shell's mobile/lib/sync/sync_clock.dart
activity:     activity_of(), the latch and the trap "The activity is
              reported after the pass, not during it" are not touched
              (F151 and D022 own them)
record pass:  the pull's page loop is not budgeted; only its requests
              are bounded (see Risks)
exit windows: ADR-0021's desktop two-second close wait is the old
              client's and the shell's; not here
the records:  no ADR is edited (the bounds are a trap under ADR-0042,
              not a revision); the design note is not edited
frontend/:    read only
browser:      no fetch adapter is written; F099 is told
dependencies: no crate enters the graph; tokio becomes a direct
              dependency of keepclone-sync with a feature it already has
```

## Definition of done

```sh
cd core && cargo fmt --check                                  # clean
cd core && cargo clippy --all-targets -- -D warnings          # clean
cd core && cargo test                                         # all green
cd core && wasm-pack build bindings/wasm --release --target web   # builds: the port compiles for the browser
grep -n "Client::default()" core/crates/keepclone-sync/src/http/native.rs   # nothing
git diff --stat b4eb290 -- core/crates/keepclone-core/src/application/messages.rs core/bindings mobile   # empty
cairn context core/crates/keepclone-sync/src/http/native.rs   # lists the bounds trap
cairn context core/crates/keepclone-sync/src/transfer.rs      # lists the budget trap
cairn arch check                                              # clean
```

And recorded in `50-result.md`, each with its output:

- the held-response test and the budget test red at the base, green
  after;
- the time a pass against a silent listener took with the test's
  bounds;
- one run of the live attachment tests against a stack of your own
  (`doc/toolbox.md`, the live row), green.

## Risks

```yaml
timer_disabled:   a runtime built without the time driver panics at the
                  first bounded request. The actor and #[tokio::test]
                  enable it; a native shell or example that builds its
                  own runtime without enable_all would not. Shows as a
                  panic "timers are disabled" in the live run or the
                  Flutter example; the tokio trap says it
slow_link_upload: a 10 MiB picture on a link under about 85 kB/s never
                  finishes inside 2 min, and is the oldest pending row,
                  so every pass spends 2 min on it and nothing behind it
                  goes. The old client had the same limit. Not fixed
                  here: a bound that grows with the bytes is the shape,
                  and it wants the pass parked first (finding for F150)
record_pull:      a first sync pulls every page under one hold; each
                  page is bounded, the count is not (finding)
budget_in_tests:  a test whose fake advances the clock inside a pass
                  could now end a transfer early; none does today
                  (attachments.rs advances between passes). Shows as a
                  transfer test that moved fewer pictures than before
truncated_upload: a dropped PUT leaves the server a short body; the
                  backend refuses bytes whose hash is not the address,
                  so nothing partial is stored. Shows in the live run as
                  a pending row that uploads whole on the next pass
```
