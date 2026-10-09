# Stop a slow picture upload making the app say it is offline

# Abstract

On a slow link, a picture upload that runs past the time the app allows
it is cut off, and the sync screen then says "Offline" while notes keep
syncing. A 4 MiB photo on a 100 kbit/s uplink needs about 5.5 minutes
and is cut after about 4; the next try starts at once on the same
photo, so "Offline" stays for as long as the app is open on that link.
A person reads that their notes are not reaching the server when they
are.

# Context

Found in `B149`'s preparation (its `30-plan.md`, veto row 3 and
"Finding to file"). `B149` makes a stalled picture *download* stop
reading as offline and leaves uploads as they are on purpose: an upload
cut before the server's status has no proof the server was reached.
This task is the upload side of the same false headline.

## How it happens (read at main `4fcbb59f`)

The core waits for an upload's status for the larger of 2 minutes and
its bytes at 16 KiB/s; an upload cut before the status comes back is
`Unreachable::BeforeHeaders`, which the transfer pass ends on as
`Unreachable`, the same ending as no route at all. The status reads
offline while either the record pass or the transfer pass last ended
`Unreachable`, so the record pass reaching the server every 5 s does not
clear it, and the next transfer starts on the same picture at once.

```yaml
core/crates/keepclone-sync/src/ports.rs:
  93, 104-125: headers_for - an upload's headers phase is
    max(picture 120 s, bytes / 16 KiB/s); 4 MiB -> 256 s, 10 MiB -> 640 s
core/crates/keepclone-sync/src/http.rs:
  221-232: stop_or_response - BeforeHeaders -> PassOutcome::Unreachable
  for every caller; AfterHeaders on a blob call -> BlobExchange::BodyLost
core/crates/keepclone-sync/src/transfer.rs:
  641-660: record_upload - Ended(Unreachable) passes on; BodyLost (the
    status came, the body did not) also ends Unreachable
core/crates/keepclone-core/src/application/sync.rs:
  104-106: is_offline - either slot's Unreachable
  129-140: record_transfer - writes the transfer's slot
  279: the next transfer is due 5 s after the last one started, so at
    once after a long upload; uploads go first, oldest first, with no
    wait after a cut, so the same picture is tried again
core/doc/architecture/sync.md:
  302-305 ("How a status is classified"): Unreachable ends the pass as
    offline, a bound that expired included
  1325-1345 (the bounds trap): a link slower than 16 KiB/s is
    Unreachable within the grown bound
core/doc/architecture/attachments.md:
  433-457: the upload answers table - "a bound that expired is
    unreachable"
```

What a person sees, inferred from the code, not seen on a device: the
first try uploads quietly; once it is cut, the sync screen reads
"Offline. Your changes are saved on this device." with the crossed-out
cloud, and stays so while each next try runs and is cut. Notes typed
meanwhile sync on the record pass. On a link that is merely busy, not
below the floor (several pictures downloading at once beside the
upload, as in `B169`'s batch), the same can happen to a picture that
would have finished alone.

A second, rarer path: a `PUT` whose status came and whose body was lost
(`BlobExchange::BodyLost`) also ends `Unreachable`, though the server
answered. `B149`'s row 3 leaves it unchanged.

## What Google Keep does

Keep shows a picture in its note at once and uploads it in the
background; one slow upload does not make it say the app is offline.

## Decided elsewhere

- **A picture's trouble is the picture's to say** (ADR-0032,
  revisions 2026-09-14 and 2026-10-06). For downloads the maintainer
  settled that a stall reaches no health (`U022`); `B149` builds it.
  Nothing yet says the same for an upload.

# Open questions

- **How the core tells a slow upload from a dead route.** Shapes seen:
  - a no-progress bound, nothing accepted by the socket for some
    seconds, as `B164` proposes for a dead pooled connection: a cut
    with progress is slow, a cut without is the route. Needs
    `reqwest`'s `stream` feature and a body wrapper; the browser's
    `fetch` reports no upload progress.
  - the adapter says whether the connection was made and bytes went
    out (a third `Unreachable` case). Changes the port and both
    adapters; the browser cannot tell connect from headers.
  - the status lets a record pass that reached the server after the
    transfer's `Unreachable` clear the offline it set. Changes the
    "either slot" rule in `application/sync.rs`, which exists so a
    transfer with nothing to send cannot clear a record pass's offline.
  - a cut upload puts its picture off, as `B144`'s stall does for a
    download, so the next pass does not start on it at once.
- **The lost body after a `PUT`'s status**: fold it in, since the
  server answered (`B149`'s row 3 alternative), or leave it.
- **What says the slow picture instead**: `F153`'s open question on
  uploads (a retry glyph on the tile, or *Sync now* alone).

# Goal

A picture upload cut off by its time limit while the server is
reachable no longer makes the app say it is offline, or that the last
sync failed. The picture stays owed and goes up later. An upload to a
route that is really gone still reads offline.

# Acceptance Criteria

- A core test: after a record pass that completed, a transfer whose
  upload is cut by its bound while the server is reachable leaves the
  status reading neither `is_offline` nor `last_attempt_failed`, the
  picture still owed. Red at the base.
- A core test: an upload to a server that cannot be reached at all
  still reads offline.
- A record pass that ended `Unreachable` still reads offline, whatever
  the transfer did.
- `core/doc/architecture/sync.md` ("How a status is classified", the
  bounds trap) and `attachments.md` (the upload answers table) say how
  a cut upload is reported; ADR-0032's `built_note` names nothing this
  task builds as unbuilt.
- On the emulator, a picture uploaded on a link shaped below 16 KiB/s
  (`tc` under `adb root`, as in `B169`'s batch) does not read "Offline"
  while notes sync.
- The core gates are clean.

# Evidence

- `B149`'s `30-plan.md`: "Open to veto" row 3 and "Finding to file"
- `core/crates/keepclone-sync/src/ports.rs:93, 104-125`,
  `http.rs:221-232`, `transfer.rs:641-660`,
  `core/crates/keepclone-core/src/application/sync.rs:104-106,
  129-140, 279` (at `4fcbb59f`)
- `core/doc/architecture/sync.md:302-305, 1325-1345`,
  `core/doc/architecture/attachments.md:433-457` (at `4fcbb59f`)
- `doc/adr/0032-what-the-app-says-about-sync.md`: revisions 2026-09-14
  and 2026-10-06
- Depends on `B149`: it sets how a picture's stall reaches the status;
  this task applies the same rule to uploads and must not undo it

## Related

- `B149`: the download side of the same false "Offline"
- `F153`: what the sync screen and the picture's tile say about a
  missing picture, including a picture that failed to go up
- `B144` (done): the bounds and the stall's put-off for downloads
- `B164`: a no-progress bound for uploads on a dead connection, one of
  the shapes above

## Where it should go

Placed in no milestone. By its subject it is v2.1's ("sync on a slow
link"), but v2.1's scope is closed: a found task enters only if it
loses data or blocks a task already there, and this does neither.
Proposed: v2.1, beside `B149` and `F153`, if the maintainer admits it,
since it is the same guarantee; otherwise the next milestone that takes
sync on a slow link.
