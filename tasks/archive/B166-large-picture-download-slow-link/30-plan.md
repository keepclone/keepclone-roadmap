# B166 plan

## Open to veto

Prepared under a lead at main `5c730846`, with no maintainer in the
session, against main plus what `B149`'s plan says it adds. Each row is
the default taken; the task follows it unless the maintainer says
otherwise.

| # | Default taken | Why | The alternative |
| --- | --- | --- | --- |
| 1 | **A download's body is bounded by progress only**: it ends when no byte has arrived for the no-progress window, and has no whole-body bound | The Goal's "however slowly": nothing that keeps arriving is cut, at any size or cap. It needs no size, so no fallback when an answer carries no `Content-Length`. It is how Android's usual clients bound a download (OkHttp: a per-read timeout, no call timeout by default). A body that stops ends in the window whatever its size | **A whole-body bound grown from `Content-Length` at the 16 KiB/s floor, beside the progress bound.** Bounds a trickle, but cuts and throws away a picture on a link under the floor, where this lets it finish; needs a rule for an answer without a length |
| 2 | **The window is 30 s**, chosen, not measured | Long enough that a phone's radio handover or a few TCP retransmissions (backing off 1, 2, 4, 8 s) do not cut a picture that would resume; short enough that a dead connection costs the transfer half a minute, not the 2 minutes a stall costs today | 10 s (OkHttp's default read timeout), or the record body's 20 s |
| 3 | **One named figure in `RequestBounds`, `no_progress`**, for "a download's bytes stopped coming". Corrected at execution: `B164` landed first with `unacknowledged`, the kernel's limit on bytes *sent* (row 11), not a figure this task could reuse | One concept, one name | Reuse `unacknowledged` (row 11) |
| 4 | **A stall's put-off is the larger of today's wait and twice what the stall cost** (from sending the call to its end, on the engine's clock). Today's wait is unchanged: 4 min, doubling, up to an hour. Twice the cost may exceed the hour | A stall can now cost many minutes. "Twice the cost" keeps the stalling picture to at most a third of the transfer's time, the claim the doc already makes, for any cost. A stall that cost 30 s waits 4 min as today | Cap at the hour as well: a stall that cost 50 min would then take about half the time. Or leave the lengths alone: a long stall retried at once holds the transfer most of the time |
| 5 | **`picture` and `slowest_upload_bytes_per_second` keep their names and values**; `picture`'s doc says it is now the upload's floor only | The upload's bounds are `B164`'s and `B211`'s to change; a rename here touches their lines for no behaviour | Rename `picture` to say "upload" now |
| 6 | **No resume.** A download that stalls starts from zero on its next try | Resuming needs `Range` on the backend's blob `GET`, a change of the wire; nothing in this task needs it | `Range` resume, a task of its own (reported to the lead below) |
| 7 | **B166 rebases onto `B149` and lands after `F153`**; `depends_on` gains both | `B149` rewrites the arm that calls `put_off_stalled`; `F153` writes the stall's time inside `put_off_stalled`, whose length this task changes. Neither is a message change here, so the order is only the rebase's | Land before `F153` and let `F153` rebase (it is the larger change, in the message slot) |
| 8 | **Do not wait for `B178`.** Until it lands, a screen of many missing pictures on a very slow link fills its tiles later and closer together than today (Risks) | Pre-release; `B178` is in v2.1 and is what fixes the many-at-once case; this task is what lets even one large picture arrive | Hold this task until `B178` has landed |
| 9 | **No device gate.** The bounds are proved over real sockets on the host; the emulator step below is offered for the next batch, not required | The adapter is the same `reqwest` code on the phone; what a host cannot show is a real radio's pauses, which a shaped emulator link cannot show either | Make `B169`'s shaped-link batch an acceptance criterion |
| 10 | **Only a download's body is read chunk by chunk.** A record call's body and an upload's answer keep `bytes()` under their fixed bound | Those bodies are small and a stall there is a route problem, read as offline; the change belongs to the one phase that carries a picture | The progress bound on every body |
| 11 | *(execution)* **A field of its own, `no_progress` (30 s), beside `B164`'s `unacknowledged` (30 s)** | `unacknowledged` is the kernel's limit on bytes the device sent; a download's body that goes silent leaves nothing unacknowledged, so it never trips, and it is read on Android, Linux and Fuchsia only. The window is the adapter's timer and holds on every platform, the browser's included | Read `unacknowledged` as the window too: one figure fewer, but two mechanisms under one name, and a browser adapter that would read a figure documented as "nothing reads it" there |
| 12 | *(execution)* **`body_for` returns `BodyBound::{Whole, EachRead}`** rather than a second method | One call says how every body is bounded, so an adapter cannot read the window and forget the whole bound, or the reverse; the browser's adapter (F099) matches on the same enum | `no_progress_for(carries) -> Option<Duration>` beside `body_for` |
| 13 | *(execution)* **Saturating arithmetic in `put_off_stalled`** | The cost is now read from the clock; a clock that jumped would otherwise overflow `i64` and panic the core in a debug build | Plain arithmetic, as before |

## Held for the maintainer

None. No ADR records the bounds (`ADR-0014`, `ADR-0032` and `ADR-0038`
were read for them); the figures live in `ports.rs` and
`core/doc/architecture/sync.md`. Row 8 is the closest to a signal: in
the time between this task and `B178`, a fresh join owing many
pictures on a link as slow as `B169`'s may show its first picture later
than today, though every picture arrives sooner in total. It is
pre-release and undone by `B178`, so it is defaulted.

## Analysis

What a picture download does at main `5c730846`:

```yaml
http.rs:170-176: a blob GET is Carries::Download
ports.rs:129-134 body_for: Download -> picture (120 s), whole body
http/native.rs:54-71 exchange: headers within headers_for (10 s for a
  GET); then answer.bytes() under one tokio timeout of body_for;
  expiry or a read error -> Unreachable::AfterHeaders
http.rs: AfterHeaders on a blob call -> BlobExchange::BodyLost
transfer.rs:770-813 downloaded(): BodyLost -> put_off_stalled(address);
  shared by the transfer pass (download_step) and a drawing
  (download_answer, AttachmentBytes)
transfer.rs:833-856 put_off_stalled: FIRST_STALL_WAIT_MILLIS (4 min),
  then twice the last, up to LONGEST_STALL_WAIT_MILLIS (1 h), counted
  from the clock after the call; the call's own length is not read
transfer.rs:57-75: the figures' doc argues 4 min from the 2-min bound
```

So a 10 MiB picture under about 85 kB/s is cut at 2 minutes, every
time, and its bytes thrown away; at a 50 MiB cap the same happens
under about 440 kB/s. An upload's headers bound already grows with its
bytes (`ports.rs:99-127`); a download's does not.

What `B149`'s plan adds, assumed here and re-checked after it lands:

```yaml
downloaded()'s BodyLost arm: still puts the address off through
  put_off_stalled, and the transfer pass goes on to its next download
  or ends Completed (no Unreachable); a drawing's answer unchanged
put_off_stalled, FIRST/LONGEST_STALL_WAIT_MILLIS, end_picture_waits:
  untouched by B149 ("re-sizing the put-off is B166's")
docs: attachments.md's download paragraph and stall trap, and
  sync.md's "An expired bound is Unreachable" paragraph, say a stall
  is the picture's, not offline
```

What `F153`'s plan adds in the same function: `put_off_stalled` writes
the stall's time on its entry, and `end_picture_wait(address)` ends one
picture's wait. It changes no length (its Boundaries).

`reqwest` 0.13 (the workspace's) has `Response::chunk()` in its default
API; `bytes_stream()` is what needs the `stream` feature. So a progress
bound on a download needs no new dependency or feature. An upload's
progress needs a body wrapper and the feature: `B164`'s.

## Implementation Strategy

1. **The rule, beside the figures (`ports.rs`).** A download's body has
   no whole bound; it ends when no byte has arrived for the new
   no-progress figure (30 s in `default()`). The rule is stated in
   `RequestBounds` so the browser's adapter (F099: `reader.read()`
   under a timer, an `AbortController`) reads the same one. The
   signature is the executor's: a body bound that says "whole" or
   "each read", or a separate `no_progress_for(carries)`.
2. **The native adapter (`http/native.rs`).** For a download, the body
   is read with `chunk()` in a loop, each read within the window; a
   read that runs out or fails is `AfterHeaders`, as an expired body
   is today. The other bodies keep `bytes()` under their bound
   (row 10). Nothing is allocated up front from the answer's stated
   length.
3. **The put-off (`transfer.rs`).** `put_off_stalled` is given the
   call's `sent_at` (already in `downloaded()`'s scope) and waits the
   larger of today's wait and twice `now - sent_at` (row 4). The doc on
   `FIRST_STALL_WAIT_MILLIS`, `LONGEST_STALL_WAIT_MILLIS`,
   `put_off_stalled` and the comment in `download_start` stop arguing
   from a 2-minute bound.
4. **Docs**, listed under Files.

Rejected on the way:

- **Grow the body bound from `Content-Length` at a floor rate** (row 1's
  alternative). It cuts a slow picture under the floor and wastes its
  bytes, needs a fallback for an answer without a length (a proxy that
  compresses), and holds a dead connection for minutes without a
  progress bound beside it.
- **Size the body bound from the published cap** (`T048`'s
  `max_blob_bytes`). The adapter is built before the cap is read, so the
  cap would have to ride on every request; and a 100 kB picture would
  get a bound sized for the cap.
- **`reqwest`'s `ClientBuilder::read_timeout`.** It is client-wide, so it
  would bind every record call and an upload's wait for its status
  too, which this task does not change.
- **`bytes_stream()`.** Needs the `stream` feature for what `chunk()`
  already gives.

## Claims the tests must prove

The executor picks the mechanism and the mutation for each.

```yaml
adapter (keepclone-sync/tests/request_bounds.rs, real sockets, scaled
  figures as SHORT/GROWING are):
  N1: a download whose body arrives steadily, every gap shorter than
      the window, for longer in all than the fixed picture bound,
      completes with every byte. Red at the base.
  N2: a body that has been arriving for longer than the window and
      then stops ends AfterHeaders about one window after its last
      byte: the window runs from the last byte, not from the headers.
  N3: headers and then no body byte at all ends AfterHeaders within
      the window.
  N4: a body much larger than the scaled default cap, at the same
      steady rate, completes (AC3: nothing is sized for the cap).
  N5: a record call's stalled body and an upload's bounds behave as
      at the base: the existing tests for them pass unedited.
  N6: RequestBounds::default() gives a download no whole-body bound
      and a 30 s window; an upload's headers bound is as at the base.
transfer (keepclone-sync/tests/attachments.rs, FakeServer and the
  manual clock; a stall made to cost clock time inside the call):
  S1: a stall that cost more than half the first wait is not asked for
      again, by a pass or a drawing, until twice its cost has passed
      after the call, and is asked for once it has. Red at the base.
  S2: a stall that cost little waits FIRST_STALL_WAIT_MILLIS as today,
      and a repeated one doubles up to the hour: B144's stall tests
      keep their claims.
  S3: Sync now (end_picture_waits) ends a long stall's wait at once
      and keeps its length, so a stall after it waits at least as
      long again.
```

No test in `keepclone-core`: no application code changes, and
`B149`'s tests there cover how a stall reads.

## Files to Modify

```yaml
core/crates/keepclone-sync/src/ports.rs:
  the no-progress figure and its doc; the download's body rule
  (body_for or beside it); docs of Carries::Download, `picture`
  (now the upload's floor only), RequestBounds and default()
core/crates/keepclone-sync/src/http/native.rs:
  exchange: a download's body read chunk by chunk within the window;
  its doc
core/crates/keepclone-sync/src/transfer.rs:
  put_off_stalled (sent_at, twice the cost) and its call in
  downloaded(); docs of FIRST_STALL_WAIT_MILLIS,
  LONGEST_STALL_WAIT_MILLIS, put_off_stalled; the comment in
  download_start about "a picture bound of the link"
core/crates/keepclone-sync/tests/request_bounds.rs:
  N1-N6; SHORT and GROWING gain the new field
core/crates/keepclone-sync/tests/attachments.rs:
  S1, S3; the comments at about :1074 and :1104 that cite the
  picture's whole bound
core/doc/architecture/sync.md:
  "Every request is bounded by phase": the table (a GET's body is the
  window, not 2 min), the "An upload's bound grows" paragraph's last
  sentences, the "connect bound covers a new connection only"
  paragraph (a download on a dead connection now ends in the window;
  the "not built" stays for uploads), the browser sentence
core/doc/architecture/attachments.md:
  the download answers paragraph (how a body is bounded); "A stalled
  download's put-off has to outlast the stall": what a stall costs,
  the twice-the-cost rule, the counted_after_the_call row
mobile/doc/architecture/sync.md:
  about :225, "a stall can hold it for two minutes"
```

No other file. Nothing under `core/bindings`, `mobile/lib`, `backend/`,
`keepclone-core`, `keepclone-storage`; no `Cargo.toml`, `messages.rs`
or migration. `blobs.rs` and `application-api.md` are not touched
(the executor greps `application-api.md` for a sentence that says a
download's body has 2 minutes; none was found at `5c730846`).

## Task Checklist

1. Once `B149` and `F153` have landed, rebase onto main and check the
   assumptions below; log any that broke.
2. Write N1 and S1 and see them red at the base.
3. The rule in `ports.rs` and the read in `native.rs`; N1-N6 green.
4. The put-off in `transfer.rs`; S1-S3 green, `B144`'s stall tests
   unedited and green.
5. Docs as listed; grep `core/doc`, `mobile/doc`, `doc/` and the
   `keepclone-sync` comments for "2 minutes", "two minutes", "picture
   bound", "picture's whole bound" and "85 kB" where they speak of a
   download, and fix what is false.
6. The product checks below.

## Boundaries

- **An upload's bounds do not change**: `headers_for`, `upload_at_floor`,
  `slowest_upload_bytes_per_second`, `picture`'s value, the growing
  tests. `B164` and `B211` own them.
- **A record call's bounds do not change**: `connect`, `headers`,
  `body` and the `bytes()` read for `Carries::Nothing` and an upload's
  answer (row 10).
- **`Unreachable` keeps its two cases, and `http.rs`'s reading of them
  stays**: `AfterHeaders` on a blob call is `BodyLost`.
- **`B149`'s reading of a stall stays**: how a stall ends the pass and
  what a drawing is answered.
- **`F153`'s stall time and one-picture retry stay**, and
  `end_picture_waits` still ends every wait and keeps its length.
- **`FIRST_STALL_WAIT_MILLIS` and `LONGEST_STALL_WAIT_MILLIS` keep their
  values**; only the twice-the-cost floor is added (row 4).
- **The 404's wait stays**: `wait_longer`, `wanted_blobs`, ADR-0014 §6.
- **`TRANSFER_BUDGET_MILLIS`, the transfer's order and how many
  downloads go at once are not touched** (`B165`, `B178`).
- **No new dependency or `reqwest` feature**; `pool_idle_timeout` and
  the client's settings are `B164`'s.
- **No message, binding, migration or `Status` field**; nothing in
  `keepclone-core`.
- **Nothing allocated from the answer's stated length.**
- No ADR changes.

## Definition of done

Product checks the paths imply (`doc/toolbox.md`):

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo build --target wasm32-unknown-unknown -p keepclone-wasm
cd core && cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm -- -D warnings
```

The two wasm lines because `ports.rs` compiles for the browser. The
live attachments tests (`doc/toolbox.md`, the `live_attachments` row)
against a stack of the executor's own (`WEB_PORT=… docker compose -p
<project> up --build -d`), because they drive the native adapter
against the real backend's blob `GET`. Not run: the mobile gates and
the binding's regeneration, since nothing under `mobile/lib` or
`core/bindings` changes.

**Device.** The task finishes without a phone and without the emulator
(row 9). What the host measures: N1-N6 over local sockets, with the
figures scaled down as `request_bounds.rs` already does, and the
default figures by arithmetic (N6). What only a shaped link shows,
offered for the lead's next emulator batch (`B169`'s steps, `eth0`
shaped with `tc` under `adb root`): one note with one picture of about
10 MiB, a fresh join on a link shaped to about 400 kbit/s (50 kB/s,
under the 85 kB/s that cuts it today), and the picture arriving after
about 3.5 minutes rather than never.

Assumptions about the tree, to check before the first edit (main
`5c730846` plus `B149` and `F153` as their plans describe):

- `Carries::Download` is set only for a blob `GET` (`http.rs:175`), and
  `body_for` is called only in `http/native.rs`.
- `RequestBounds` is built as a struct literal only in `ports.rs`'s
  `default()` and `tests/request_bounds.rs` (`SHORT`, `GROWING`).
- `put_off_stalled` is called only from `downloaded()`'s `BodyLost`
  arm, with the call's `sent_at` in scope, after `B149` as before.
- `B149` left `put_off_stalled`'s lengths and both stall figures as
  they were; `F153` added a time to the stall's entry and changed no
  length.
- `FakeServer::on_each_stall` runs inside the stalled call, so a test
  can make a stall cost time on the manual clock (as
  `the_put_off_for_a_stall_runs_from_when_the_call_gave_up` does).
- The only places that argue from a download's 2-minute bound are
  `transfer.rs:57-75` and `:568-570`, `attachments.md:597-622`,
  `sync.md:1279-1367`, `mobile/doc/architecture/sync.md:225` and the
  test comments at `attachments.rs:1074, 1104`.

## Risks

- **Many pictures at once on a very slow link arrive later, together**
  (row 8). Today a cut at 2 minutes throws away some of the
  downloads that share the link, which by accident lets the others
  finish; with nothing cut, all share it until all are nearly done.
  At `B169`'s 160 kbit/s with 19 pictures the first tile may come
  later than its 4 minutes, while the last comes sooner. `B178` is the
  fix. What would show it: `B169`'s batch.
- **A long download holds the one transfer in flight.** A picture
  attached meanwhile, the only copy, waits for it to end before it
  goes up: about 8.5 minutes for 10 MiB at 20 KiB/s, about 43 at a
  50 MiB cap. Today the same download is cut at 2 minutes and never
  arrives. The transfer's order is `B165`'s.
- **Leaving the app cuts a long download**, as it cuts an upload
  (`Background` cancels the parked pass), and the next try starts from
  zero (row 6). A person who leaves more often than the picture takes
  never gets it; today they never get it either. `B167` names the
  same for uploads.
- **A real radio pauses longer than 30 s** inside a download that
  would have resumed. It is cut and put off 4 minutes or more.
  Chosen, not measured; a phone that shows stalls on an ordinary link
  is what would show it.
- **A server that sends a byte every 29 s holds the transfer
  indefinitely.** Not a case this project's own server has; the
  person's server can withhold a picture anyway.
- **`chunk()` holds bytes back** until a buffer fills, so a slow body
  reads as silent. N1 is what would show it.

## Shared with other tasks

```yaml
B149 (in progress; B166 rebases onto it):
  transfer.rs: downloaded()'s BodyLost arm (B149 its ending, B166 the
    sent_at it hands put_off_stalled)
  attachments.md: the download paragraph and the stall trap (B149 how
    a stall is said, B166 how a body is bounded and what a stall costs)
  sync.md: the bounds trap (B149 "An expired bound is Unreachable",
    B166 the table and the download sentences)
  tests/attachments.rs: B144's stall tests (B149 adjusts their ending,
    B166 adds S1, S3 beside them)
F153 (ready, message slot; B166 lands after it):
  transfer.rs put_off_stalled (F153 writes the stall's time, B166 its
    length); attachments.md's stall trap, last paragraph
B172 (in progress): blobs.rs not_on_device, calls.rs. B166 touches
  neither; no order
B164 (being prepared): ports.rs (RequestBounds' fields and docs),
  http/native.rs exchange, tests/request_bounds.rs, sync.md's
  "connect bound covers a new connection only". Shared: the
  no-progress figure (row 3). Default order: B166 first, since it
  needs no new reqwest feature; B164 then reuses the figure for
  uploads and takes the remaining "not built" sentence. If B164 lands
  first with a figure of its own, B166 reuses it rather than adding a
  second
B211 (no milestone): the upload floor's doc in ports.rs and the bounds
  trap; B166 changes no upload path
B165, B178 (backlog): the transfer's order and how many downloads go
  at once; untouched. B178 is the fix for the first risk
B167 (backlog): a cut on leaving the app; untouched
```

## Finding for the lead (not filed)

A download that dies late starts again from zero, because the blob
`GET` has no `Range`. On a link that drops more often than a large
picture takes, that picture never arrives. Resuming needs the backend
to answer `Range` on `/attachment/blobs/{hash}` (the bytes stay opaque,
ADR-0001 holds) and the core to keep partial bytes. Same family as
`B167`.
