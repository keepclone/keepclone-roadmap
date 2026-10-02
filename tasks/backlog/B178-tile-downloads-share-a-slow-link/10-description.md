# Bound how many picture downloads a screen sends at once, so the first tile fills soon on a slow link

# Abstract

Every tile that draws a picture this device does not hold sends its own
download (`Command::AttachmentBytes`, parked on one call), and the
actor spawns each parked call the moment it is taken. Nothing bounds how
many are out together. On a slow link a screen of tiles splits the
bandwidth so many ways that none finishes early: on the device batch at
dcb097b, 19 pictures at 160 kbit/s filled no tile for about 4 minutes,
and each body crawled towards its 2-minute bound.

# Context

`B169` took the downloads off the bridge's thread pool, which had
metered them by accident (an 8-core phone ran 8 at once). Its result
named the cost it could not measure (`downloads_unbounded`): "every
parked download now goes out at once where the pool used to meter
them; the emulator step is what would show a cost. A limit, if needed,
belongs in the core." Its plan said the same: "a limit belongs in the
core, not the bridge". The device batch is that emulator step.

```yaml
path, at dcb097b:
  mobile/lib/notes/pictures/blob_image.dart:50-51: each tile's _decoded
    awaits core.attachmentBytes(key)
  core/crates/keepclone-core/src/application/calls.rs:218-232: bytes()
    answers from the device or parks the GET, one parked call per ask
  core/crates/keepclone-core/src/account/attachments.rs:211-240:
    attachment_bytes_start also puts the address on what a transfer
    pass fetches, so the transfer pass may download the same picture
    beside the tile
  core/bindings/flutter/src/actor.rs:441: each parked call is
    spawn_local'd as it is taken; no count
seen (emulator, eth0 shaped with tc to 160 kbit/s, a fresh join owing
  9 + 6 pictures, 19 in all):
  - no tile for about 4 minutes after the join
  - then about one tile every 80 s, one at a time
  - keystrokes unaffected (B169's point held)
  - the headline read "Offline" for the first minutes: B149's, which
    is what a stall is said as; this task is why they stall
```

The figure one tile per 80 s after the first suggests many of the
concurrent bodies ran past the bound and were put off
(`FIRST_STALL_WAIT_MILLIS`), so the link was spent on bytes thrown
away. Inferred from the counts, not traced.

## Neighbours

- `B149`: the offline headline the stalls cause. Independent: a bound
  here shortens the false reading; it does not correct it.
- `B166`: the download's fixed body bound. A bounded number of
  concurrent downloads makes each one faster, so fewer reach that bound;
  `B166` is what keeps a large one from being cut off even alone.
- `B165`: the transfer pass's order of uploads before downloads, a
  different queue (the pass sends one call at a time already).

## Open questions

- The shape: a cap on parked downloads out at once (a small number, the
  rest queued in the order asked), or an order only (the most recently
  asked first, so the tile on screen now wins), or both.
- A tile scrolled off screen before its turn: drop the queued ask, or
  keep it for the transfer pass that already has the address.
- Whether a tile's GET and the transfer pass's GET of the same address
  can both be out, and whether one should wait on the other.
- Where the cap lives: the application's parked set (`calls.rs`) or
  the actor's spawn; `B169` says the core, and the application is the
  part a test drives without the bridge.

# Goal

On a slow link, a screen of pictures not yet on the device fills its
first tile about as soon as one picture's bytes can arrive, and the
others follow, rather than all of them sharing the link until the
bound cuts them.

# Acceptance Criteria

- A core test: with more tiles asking than the chosen bound, no more
  than that many downloads are out at once, and every ask is answered
  in the end (none dropped silently).
- A core test: the downloads queued behind the bound go out in the
  order the shape chose (the order is asserted, not incidental).
- Keystrokes and every other command still answer while the queue is
  long (`B169`'s property holds).
- `core/doc/architecture/attachments.md`'s download section says how
  many downloads go out at once and why.
- A device check, the batch's reproduction (a fresh join owing about 19
  pictures at 160 kbit/s): the first tile fills well before 4 minutes.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- The device batch at dcb097b (a debug build of main, emulator-5554,
  2026-09-27), B169 steps 2-5: a fresh join owed 19 pictures on `eth0`
  shaped to 160 kbit/s. No tile filled for about 4 minutes, then about
  one every 80 s; letters typed meanwhile showed at once and in order.
  Frames in `{keepclone}/screenshots/dcb097b`:
  `B169-4-typing-tiles-grey.png`, `B169-5-list-filling-1.png`,
  `B169-5-list-filling-2.png`, `B169-5-count-over-time.txt`
- `B169`'s `50-result.md` (`downloads_unbounded`) and `30-plan.md`
  ("unbounded concurrent downloads")
- `mobile/lib/notes/pictures/blob_image.dart:50-51`,
  `core/crates/keepclone-core/src/application/calls.rs:218-232`,
  `core/crates/keepclone-core/src/account/attachments.rs:211-240`,
  `core/bindings/flutter/src/actor.rs:441` (at dcb097b)
