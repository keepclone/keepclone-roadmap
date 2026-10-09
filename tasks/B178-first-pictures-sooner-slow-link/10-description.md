# Show the first pictures sooner on a slow link

# Abstract

When a phone shows a screen of pictures it does not have yet, it asks
for every one of them at once, so on a slow link they share it and no
picture appears until nearly all are done. Example (arithmetic): 19
pictures of 389 KB at 160 kbit/s take about 20 s each alone, so the
first could show after 20 s; shared 19 ways, the first shows after
about 6 minutes, and before `B166` most are cut at 2 minutes and
thrown away (`B169`'s run saw no picture for about 4 minutes). The
person looks at grey boxes for minutes on a fresh join, or when they
open a note whose pictures this phone never had.

# Context

`B169` took the downloads off the bridge's thread pool, which had
metered them by accident (an 8-core phone ran 8 at once). Its result
named the cost it could not measure (`downloads_unbounded`): "every
parked download now goes out at once where the pool used to meter
them; the emulator step is what would show a cost. A limit, if needed,
belongs in the core." `core/doc/architecture/bindings.md` says the
same: "Nothing here limits how many downloads are out at once ... a
limit, if one is needed, belongs in the core."

```yaml
path, at 58f8009c:
  mobile/lib/notes/pictures/blob_image.dart:50-51: each surface's load
    awaits core.attachmentBytes(key); a card tile, the editor and the
    viewer are three keys (ResizeImage per box width), so three asks
  core/crates/keepclone-core/src/application/calls.rs:220-234 bytes():
    answers from the device or parks the GET, one parked call per ask;
    take_call (185-198) hands every parked call out at once
  core/crates/keepclone-core/src/account/attachments.rs:220-235
    attachment_bytes_start: the request and its sent_at are made when
    the person's screen asks, and the address is marked wanted
  core/crates/keepclone-sync/src/transfer.rs:449-469, 760-768: the
    transfer's own download, one at a time, fetches what a drawing
    asked for first, so it may fetch the same picture beside the tile
  core/bindings/flutter/src/actor.rs:438-450: each call is
    spawn_local'd as it is taken; no count
seen (B169, emulator, eth0 shaped with tc to 160 kbit/s, a fresh join
  owing 19 pictures of 389 KB):
  - no tile for about 4 minutes after the join
  - then about one tile every 80 s, one at a time
  - keystrokes unaffected (B169's point held)
```

Whether `B169`'s shaping slowed the app's traffic at all is open:
`D048` found that with Wi-Fi on the emulator routes the app over
`wlan0`, and `eth0`'s shaping then counts no packet. The case for this
task does not rest on that run: N downloads sharing a link each get
about a 1/N share, so the first finishes at about N times one alone.

**Google Keep.** Keep's server reads each picture and serves small
copies (`core/doc/architecture/attachments.md`, "Bytes are not pixels"),
so a Keep tile costs kilobytes. Here the server never reads a picture
(ADR-0001), so every tile costs the whole picture, up to 2560 pixels
across: the order the tiles' downloads go in matters more than it does
in Keep.

Decided (preparation under a lead, 2026-10-09; open to veto, the
plan's "Open to veto"):

- **Decided: a cap and an order.** At most 2 of the downloads the
  screen asks for are out at once; the rest wait in the application,
  and the one asked for last goes next.
- **Decided: an ask that has left the screen stays queued.** The shell
  has no way to say so, and on a phone the full copy downloads that
  picture anyway (ADR-0014 §8). When its turn comes, it is answered
  from this device if the bytes landed meanwhile, without a download.
- **Decided: one download per picture.** An ask is not sent while a
  download of the same picture is out for another ask; and while any
  ask is queued or out, the transfer pass downloads nothing (its
  uploads go on): ADR-0014 §8 already puts the transfer's downloads
  "behind ... anything a drawing is waiting on".
- **Decided: the cap lives in the application's parked calls**
  (`calls.rs`): the core, as `B169` asked, and the part a test drives
  without the bridge.

## Neighbours

- `B166` (ready, lands first): takes away a download's 2-minute whole
  bound. Until this task lands, a screen of many missing pictures on a
  slow link then shows its first picture even later (`B166`'s Risks).
- `B165` (backlog, held by RFC010): turns between the transfer's
  uploads and downloads. A drawing's download is not the transfer's,
  so this task is the same whatever RFC010 answers.
- `F153` (in progress): a tap on a missing picture's tile asks again;
  that ask, being the latest, goes first here.
- `B149` (done): the offline headline a stall used to cause.
- `D048` (backlog): the toolbox's slow-link step; the device check
  below follows its findings.

# Goal

On a slow link, a screen of pictures not yet on the device fills its
first tile about as soon as one or two pictures' bytes can arrive, the
tiles the person asked for last first, and the others follow, rather
than all of them sharing the link until nearly all are done.

# Acceptance Criteria

- No more than 2 of the downloads a screen asks for are out at once,
  however many it asks for, and every ask is answered in the end: none
  is dropped or left waiting.
- The ask made last goes out next.
- An ask whose picture landed on this device before its turn is
  answered with those bytes and sends no download; no picture is
  downloaded twice at once for two asks.
- While an ask is queued or out, the transfer pass starts no picture
  download; once none is, it downloads as before.
- A failed or stalled download is put off and reported as today, its
  time counted from when it went out, not from when it was asked for.
- Keystrokes and every other command still answer while the queue is
  long (`B169`'s property holds).
- `core/doc/architecture/attachments.md` says how many downloads go
  out at once, in what order, and why; `bindings.md` and
  `application-api.md` no longer say nothing limits them.
- A device check: a fresh join owing about 19 pictures of about
  389 KB, the downlink shaped to 160 kbit/s as `D048` found it has to
  be: the first tile fills within 2 minutes, and before the base
  build's first tile on the same setup.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- The device batch at dcb097b (a debug build of main, emulator-5554,
  2026-09-27), `B169` steps 2-5: a fresh join owed 19 pictures on
  `eth0` shaped to 160 kbit/s. No tile filled for about 4 minutes,
  then about one every 80 s; letters typed meanwhile showed at once
  and in order. Frames in `B169`'s `artifacts-dcb097b/`:
  `B169-4-typing-tiles-grey.png`, `B169-5-list-filling-1.png`,
  `B169-5-list-filling-2.png`, `B169-5-count-over-time.txt`
- `B169`'s `50-result.md` (`downloads_unbounded`) and `30-plan.md`
  ("unbounded concurrent downloads")
- `B149`'s `50-result.md`, "Device check" (2026-10-09): at 160 kbit/s
  on `wlan0`, one transfer download of 389 KB took about 33 s
- `D048`'s description: the route is `wlan0` with Wi-Fi on, and a
  download needs an ingress policer
- `core/doc/architecture/bindings.md`, "A parked command holds no
  thread while it waits" (at 58f8009c)
