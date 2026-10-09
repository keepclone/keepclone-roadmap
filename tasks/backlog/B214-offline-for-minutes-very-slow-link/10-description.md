# Stop the app saying Offline for minutes while notes sync on a very slow link

# Abstract

Right after a phone joins an account over a very slow link, the sync
screen can read "Offline" for about two minutes while notes sync
normally. On a test link of 24 kbit/s with 19 pictures to fetch, one
picture request that got no answer within 10 seconds made the app say
"Offline", and it kept saying so until the next picture attempt ended
two minutes later. A person reads that their notes are not reaching the
server when they are; Google Keep shows such a picture as still loading
and does not say the app is offline while notes sync.

# Context

Found by `B149`'s reviewer in `B149`'s device check (its
`50-result.md`, "Device check", run `branch24`). `B149` is in progress
on `fix/B149-slow-download-says-offline` (tip `1b5101f1`); it keeps
this case out of its Boundaries.

```yaml
seen (emulator, link shaped to 24 kbit/s, 19 pictures of 389 KB owed
  after the join, B149's branch):
  - one transfer pass ended Unreachable 8 s after the notes arrived
  - then 4 transfer passes ended Completed, 2 minutes apart, each with
    one stalled download and nothing downloaded
  - the sync screen read "Offline" 6 times, until the first Completed
    transfer, about two minutes; then "Everything is synced" 28/28
  - every record pass completed: 103/103
cause, as B149's result reads it: a picture GET whose headers did not
  come within 10 s on the saturated link. Inferred from the timing,
  not traced in a log
```

## How it happens (read on the branch at `1b5101f1`)

A picture download whose status and headers do not arrive within the
10 s headers bound is `Unreachable::BeforeHeaders`, which the transfer
pass (the background pass that moves pictures) ends on as
`Unreachable`, and that ending stays in the status's transfer slot,
which `is_offline` reads beside the record pass's slot (the pass that
syncs notes), so the record passes completing every 5 s do not clear
it. The slot changes only when the next transfer pass ends, and on a
saturated link that pass spends the 120 s body bound on one stalled
download before its 30 s budget ends it `Completed`, so "Offline"
stands for about two minutes while notes sync.

```yaml
core/crates/keepclone-sync/src/ports.rs:
  90, 104-114: headers_for - a download's headers phase is the fixed
    10 s; only an upload's grows with its bytes
  92, 129-134: body_for - a download's body gets the picture bound,
    120 s
core/crates/keepclone-sync/src/http.rs:
  222-232: stop_or_response - BeforeHeaders -> Unreachable for every
    caller
core/crates/keepclone-sync/src/transfer.rs:
  827: downloaded - BlobExchange::Ended(ended) -> Downloaded::Ended
  728-748: download_step - Ended ends the pass with that outcome; a
    stalled body (B149) goes on to the budget check instead
  90: TRANSFER_BUDGET_MILLIS, 30 s, checked after each call
core/crates/keepclone-core/src/application/sync.rs:
  99-106: is_offline - either slot's Unreachable. "Either, not the
    newer": a transfer with nothing to send must not clear a record
    pass's offline on no evidence
  129-140: record_transfer - the transfer's slot, written when a
    transfer ends
  262-280: the next transfer is due 5 s after the last one started
core/doc/architecture/sync.md:
  295-315 ("How a status is classified"): Unreachable ends the pass as
    offline, a request bound that expired included; the one exception
    is a download whose body stalled after its headers (B149)
```

The same can happen later in a session, not only after a join: any
picture GET that gets no headers in 10 s sets the slot again. Inferred
from the code, not seen.

## Decided elsewhere

- **A picture's trouble is the picture's to say** (ADR-0032, revisions
  2026-09-14 and 2026-10-06; `U022`). `B149` builds it for a body that
  stalls after its headers. Nothing yet says it for a download that
  gets no headers at all, which today reads as a lost route by the
  rules in `sync.md`.

# Open questions

- **Is the cause the one inferred?** A probe that logs which
  `Unreachable` case ended that transfer (connect, or headers) on the
  same 24 kbit/s run settles it before any shape is chosen.
- **Where the fix lies.** Shapes seen:
  - *How a no-headers ending on a picture GET is classified.* The
    transfer puts that picture off and goes on, as `B149` does for a
    stall, and does not end `Unreachable`. A route that is really gone
    then reads offline from the record pass alone, within its next
    run. A drawing's answer (the tile's own GET) stays as it is. Cost:
    the transfer can no longer tell the status the route is gone.
  - *How long the transfer's slot keeps it.* A record pass that
    completed after the transfer's `Unreachable` clears the offline the
    transfer set. Changes the "either slot" rule in `application/sync.rs`;
    the reason it exists (an empty transfer must not clear a record
    pass's offline) is one-way and may stay. This is also one of
    `B211`'s shapes: one change may answer both, so the two may be
    prepared together, or one made to depend on the other.
  - *Elsewhere: the link's load.* Fewer downloads out at once (`B178`)
    or a no-progress bound on a download's body (`B166`, 30 s in its
    plan) make the headers come sooner and the next transfer end sooner.
    Each shortens the false "Offline"; neither stops a late answer from
    saying it.
- **Whether a download's 10 s headers bound is right on a saturated
  link.** Raising it delays a real offline reading on a transfer.

# Goal

While notes sync, a picture download that gets no answer in time does
not make the sync screen say "Offline". A device whose route to the
server is really gone still reads "Offline" as soon as a sync of notes
fails to reach the server.

# Acceptance Criteria

- A core test: after a transfer whose picture `GET` got no headers in
  time, a record pass that completes leaves the status reading not
  `is_offline`. Red at `B149`'s tip.
- A core test: a record pass that ends `Unreachable` still reads
  offline, whatever the transfer did.
- A core test: `B149`'s stall tests and an empty transfer after an
  unreachable record pass read as they do at `B149`'s tip.
- `core/doc/architecture/sync.md` ("How a status is classified", the
  bounds trap) and `attachments.md` say how a picture download with no
  answer in time is reported; ADR-0032's `built_note` names nothing
  this task builds as unbuilt.
- On the emulator, `B149`'s device check run again (24 kbit/s, 19
  pictures owed after the join): no "Offline" reading while every
  record pass completes.
- The core gates are clean.

# Evidence

- `B149`'s `50-result.md`: "Device check", the `branch24` row and the
  third point of "What it shows"
- On `fix/B149-slow-download-says-offline` at `1b5101f1`:
  `core/crates/keepclone-sync/src/ports.rs:90-92, 104-134`,
  `http.rs:222-232`, `transfer.rs:90, 728-748, 827`,
  `core/crates/keepclone-core/src/application/sync.rs:99-106, 129-140,
  262-280`, `core/doc/architecture/sync.md:295-315`
- `doc/adr/0032-what-the-app-says-about-sync.md`: revisions 2026-09-14
  and 2026-10-06
- Depends on `B149`: it sets how a picture's stall reaches the status
  and builds the code this changes; this task must not undo it

## Related

- `B211`: a slow picture upload says "Offline"; the same false
  headline, and one shape in common
- `B178`: many downloads at once saturate a slow link, which is what
  delays the headers here
- `B166`: a no-progress bound on a download's body, which shortens the
  120 s that keeps "Offline" up
- `F153`: what the sync screen and a picture's tile say about a picture
  not yet here
- `B144` (done): the request bounds and the stall's put-off

## Where it should go

Placed in no milestone. v2.1's goal names "sync on a slow or dropped
link ... ending in a state the person can act on", but its scope is
closed to found tasks that neither lose data nor block one already
there, and this does neither. Proposed: v2.1, beside `B211`, if the
maintainer reads a false "Offline" for minutes as that goal; otherwise
v4.
