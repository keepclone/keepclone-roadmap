# Fill the pictures on screen before the ones below it

# Abstract

On a slow link, the notes list seems to fetch pictures for tiles just
below the screen before the visible ones, so a person sees the top row,
then a grey screen for about 136 s, then the bottom row before the
middle. With `B178` (160 kbit/s, 19 pictures of 389 KB) the first tile
came sooner (74 s against 76 s, 68 s against 187 s), but all six
visible tiles took 305 s against 264 s without it. Google Keep fills
what is on screen first; here the person waits longest for exactly
what they are looking at.

# Context

`B178` caps a screen's picture downloads at 2 at once and sends the
ask made last first (its plan's veto row 2). The reason for that
order: no ask is ever withdrawn (row 3), so the newest ask is the
screen the person is on now, an opened note's picture, or `F153`'s
tap to try a picture again.

```yaml
code, at B178's tip 1b191318:
  core/crates/keepclone-core/src/application/calls.rs:
    DRAWINGS_OUT_AT_ONCE (2); next_drawing picks the largest parked
    id, the ask made last (the .rev() at line 273)
  core/doc/architecture/attachments.md: "A drawing's downloads go two
    at a time, the last asked first" (line 797)
code, at main 7b99aff9:
  mobile/lib/notes/list/notes_list_screen.dart:1142: the list is a
    CustomScrollView with no cacheExtent, so Flutter's default
    (250 logical pixels) builds tiles below the visible area too
  mobile/lib/notes/list/masonry_section.dart:157: a SliverGrid builds
    its tiles in index order, top to bottom
  mobile/doc/architecture/pictures.md:154: a tile's load asks the
    account at once
seen (B178's 50-result.md and 60-review.md; frames in B178's
  artifacts-3d437a91/, branch-t240s.png, branch2-t180s.png):
  - both branch runs: top row first, then nothing new on screen for
    about 136 s (run 1: 84 s to 220 s) while 2-3 connections stayed
    busy, then the bottom row before the middle one
  - 6 of 6 visible tiles: 305 s on the branch, 264 s on the base
    (first pair); the base's first tile varied from 76 s to 187 s
  - 3-4 connections on the branch against 10 on the base: the cap
    holds on the device
inferred (the reviewer), not measured:
  - the tiles in the cache extent ask after the visible tiles, so
    "last asked first" sends them ahead of the visible ones
```

**Google Keep.** Keep fills the pictures on screen first. Its server
sends small copies, so a tile costs kilobytes; here every tile costs
the whole picture (ADR-0001, `attachments.md` "Bytes are not
pixels"), so the order matters more than in Keep.

**Placement.** v2.1's scope is closed to a task that loses no data and
blocks no task there. This one loses nothing and blocks nothing:
`B178` lands without it. So it is filed outside every milestone, with
v4 ("finish the surfaces that make the app pleasant") proposed, after
`B178`. The case for v2.1 instead: `B178`, a v2.1 task, made the
visible screen fill later as a whole; if the maintainer reads that
as a regression of `B178`, it belongs beside it. That is the
maintainer's call on `B178`'s review signal.

# Open questions

1. **Is the inference true?** Measure first (Goal 1). If off-screen
   tiles do not go first, the 136 s gap has another cause (the
   editor's and the viewer's widths are separate asks; the policer
   shared the link unevenly on the base too), and this task is
   rewritten or cancelled.
2. **Which order?** If the measurement confirms it:

| Option | What changes | Cost |
| --- | --- | --- |
| a. Keep the ask made last first | Nothing | The visible screen fills after the tiles just below it: 305 s against 264 s on one pair. A tap or an opened note still goes first |
| b. The ask made first goes first | `next_drawing` takes the smallest id; `B178`'s order test turns round | An opened note's picture, or `F153`'s tap, waits behind every queued list ask: up to minutes on a slow link (about 20 s a picture at 160 kbit/s, two at a time). After a scroll, what was scrolled past goes first, since no ask is withdrawn |
| c. The shell tells the core which tiles are on screen | A new `Command` (a message change and a binding regeneration), a shell change that reports the tiles in view as the list scrolls, and an order in `calls.rs` that puts those first | The most work, in core and mobile, and again for the web shell (v2.2). The only option that matches Keep after a scroll as well |

   Recommendation, before the measurement: **c** if the inference
   holds, since a and b each fail one case a person sees often
   (the first screen, or opening a note). b is cheap enough to try
   first on the device if the maintainer wants a number before
   paying for c.

# Goal

1. Measure on the device whether tiles below the screen get their
   downloads before the visible tiles: log each ask with the tile's
   index and whether it is in view at the time of the ask, and the
   order the core sends the downloads, on `B178`'s setup (160 kbit/s
   on `wlan0` and `eth0`, `D048`; a fresh join owing 19 pictures of
   389 KB).
2. If they do, take the order the maintainer chooses, so the tiles in
   view fill before the tiles below them, while an opened note's
   picture and a tap to try again still go before the list's.

# Acceptance Criteria

- The measurement is recorded in this task: the ask order against
  each tile's position, and the download order, from one device run.
- If the inference holds and an option is chosen: a host test drives
  the core with asks in the order a list makes them (in view, then
  below) and shows the tiles in view going out first; it is red
  under `B178`'s order.
- A host test shows an opened note's picture (an ask after the list's)
  going out before the queued list asks, unless the maintainer
  chooses b.
- On the device, same setup: all visible tiles fill before any tile
  below the screen, and no later than `B178`'s 305 s; the first tile
  no later than `B178`'s (74 s, 68 s).
- `core/doc/architecture/attachments.md` ("A drawing's downloads go
  two at a time") and `mobile/doc/architecture/pictures.md` say the
  order and why.

# Evidence

- `B178`'s `60-review.md`, "Device evidence" and "Signal".
- `B178`'s `50-result.md`, "Device check" table.
- Frames: `B178`'s `artifacts-3d437a91/branch-t240s.png`,
  `branch2-t180s.png`.
- One pair of runs, and the base varied widely between its two runs:
  the 305 s against 264 s is a single comparison, not a measured
  difference.
