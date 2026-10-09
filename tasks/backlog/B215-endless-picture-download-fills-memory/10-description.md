# Stop a picture download that never ends from filling the phone's memory

# Abstract

The app keeps every byte of a picture download in memory and, since
B166, reads it for as long as bytes keep coming, with no limit on how
many. A broken server or proxy that answers one picture with an endless
body (at 6 MB/s, 1 GB in about three minutes) fills the phone's memory
until Android kills the app, and the next sync asks for the same
picture again. The server's own per-picture size limit, which the app
already reads, is never applied to what comes back.

# Context

Found in `B166`'s review, 2026-10-09 (its `60-review.md`, "Noticed":
"A body that never ends now grows memory with no limit ... Not
filed"). Read on `fix/B166-large-picture-download-slow-link` at
`9148b6e7`, over main `e5d8095f`.

```yaml
core/crates/keepclone-sync/src/http/native.rs (B166):
  123-135  read_body: Whole(bound) -> bytes() under one timeout;
           EachRead(window) -> read_while_moving
  140-149  read_while_moving: chunk() under the 30 s window, each piece
           appended to one Vec; the loop ends only when the body ends
core/crates/keepclone-sync/src/ports.rs (B166):
  51       BodyBound::{Whole, EachRead}: a duration only, no byte count
  93       no_progress: 30 s
  171      body_for(Download) -> EachRead(no_progress)
core/crates/keepclone-sync/src/limits.rs (main):
  38       max_blob_bytes(): the server's cap, read once a session from
           GET /server/info and kept in the account's meta table
core/crates/keepclone-sync/src/wire.rs:27
           DEFAULT_MAX_BLOB_BYTES: 10 MiB, before any read
core/doc/architecture/attachments.md, "limits" (main 196-224): the cap
  is used to refuse a picture before it is sealed, and for nothing on
  the way back
```

What a download's body does at B166's tip (its review, "On paper"):

```yaml
endless body, fast:     appended until the process runs out of memory;
                        nothing counts the bytes
a byte every 29 s:      each read answers inside the window; held for
                        ever (B166's plan, Risks: accepted)
no Content-Length:      read whole until the connection closes
a large Content-Length: not allocated up front (read_while_moving's
                        doc), so the declared length costs nothing
```

Before `B166` the same body was cut at 2 minutes, which bounded the
bytes to what the link carried in that time. That was by accident and
already loose: at 50 Mbit/s, 2 minutes is about 750 MB. `B166` removed
the time bound on purpose (its plan, row 1), so a byte count is the
bound left to add, not the time bound to restore.

## Who sees it

Not this project's own server: it stores and returns a blob verbatim,
and refuses one over its cap at upload (ADR-0014). The cases are a
server or a TLS-terminating proxy the operator runs that misbehaves,
and a hostile host (`doc/security.md`, "Three adversaries"), which can
already withhold a picture but should not be able to end the app. The
person sees the app close during a sync, and close again at the next
open while the same address is owed.

## Why not v2.1

v2.1's scope is closed: a task found while working it enters only if it
loses data or blocks a task already there.

- **It does not lose data.** An edit is sent to the core as it is made,
  not batched (`mobile/doc/architecture/editor.md`, "not batched"), and
  a commit is the operating system's once written: "An app that is
  killed, a tab that closes and a process that crashes still lose
  nothing" (`core/doc/architecture/storage.md:130-133`). An app Android
  kills loses at most the one operation crossing the bridge at that
  moment. What it costs is the app closing under the person, again and
  again while the server misbehaves.
- **It blocks no v2.1 task.** `B166` lands without it; `B178` (how many
  downloads at once) would multiply the bytes held but does not need
  this to land.

Proposed: `v2.2`, before `F099`. The browser's adapter matches on the
same `BodyBound` (B166's review, "browser"), and a tab dies the same
way; a byte count in the port before that adapter is written means it
is written once. Failing that, `v5`.

## Neighbours

- `B166` (in progress, about to land): the progress-only body bound
  this caps. This task lands after it.
- `B195` (backlog, v2.1): a picture over the cap is answered with a
  reset instead of "too large", on upload. Same cap, the other
  direction; not changed here.
- `B194` (backlog, v2.1): a cap of 2 GiB or more breaks uploads on the
  server. A cap that large, read here, would make the device's bound
  as large; that is an argument for a ceiling of the device's own
  (open question 1).

# Open questions

1. **Which number caps a body.**
   - The cap the server publishes, `max_blob_bytes`, carried on the
     download's request (`B166`'s plan rejected a cap-sized *time*
     bound because the adapter is built before the cap is read; a byte
     count on the request has no such problem). But an operator who
     lowers the cap leaves stored pictures above it (`B195`'s context),
     and those would then never download.
   - A fixed ceiling of the device's own in `RequestBounds`, well above
     any cap a phone can hold a picture at. Simple, but a number chosen
     rather than read, and it does not stop a server publishing more.
   - Both: the larger of the published cap and the default, under a
     fixed ceiling.
2. **What a body over the bound ends as.** Bytes over the cap cannot be
   the blob the server took, so the nearest outcome is "bytes that do
   not hash": kept nowhere, the address refused for the rest of the
   process (`attachments.md`, the download answers). Or a stall
   (`Unreachable::AfterHeaders`), put off and asked again. Or an
   outcome of its own the status can say.
3. **Record bodies too?** A record call's body is read whole under 20 s
   with no byte count either. Bounded by time it is the same accident
   the picture had before `B166`. In scope, or a line under Noticed.

A body that trickles a byte every 29 s still holds the transfer for
ever once its memory is bounded. `B166` accepted that (its plan,
Risks); it is not this task's.

# Goal

No answer a server sends can make the app hold more of one picture's
body in memory than a bound the device knows before reading it; a body
past that bound is dropped and the transfer goes on.

# Acceptance Criteria

- A download whose body keeps coming past the bound, steadily and with
  no `Content-Length`, ends within the bound's bytes plus one read, and
  the transfer pass goes on to its next picture. Red at `B166`'s tip.
- A download whose `Content-Length` states more than the bound is ended
  before its body is read.
- A picture at the bound, arriving steadily on a slow link, still
  completes: `B166`'s tests pass unedited.
- What the address is then (refused, put off, or said) is the answer to
  open question 2, shown by a test on the engine's fake server.
- `core/doc/architecture/sync.md`'s bounds section and
  `attachments.md`'s download answers and "limits" say how a body is
  bounded in bytes.
- The core gate in `core/CLAUDE.md` is clean, and the core still builds
  for the browser.

# Evidence

- `B166`'s `60-review.md`, "On paper" (a byte every 29 s; no
  Content-Length read whole) and "Noticed" (memory with no limit)
- `B166`'s `30-plan.md`, "Open to veto" row 1 (no whole-body bound,
  chosen), "Rejected on the way"
  ("Size the body bound from the published cap"), Risks (a byte every
  29 s, accepted)
- `git diff e5d8095f..9148b6e7 -- core/crates/keepclone-sync/src/http/native.rs core/crates/keepclone-sync/src/ports.rs`
- `core/crates/keepclone-sync/src/limits.rs:38`, `wire.rs:27`,
  `core/doc/architecture/attachments.md:196-224` at main `e5d8095f`
- `core/doc/architecture/storage.md:130-133` and
  `mobile/doc/architecture/editor.md` ("not batched"): a killed app
  loses no committed edit
- Not measured: how fast a phone's memory fills, and at what size
  Android ends the app
