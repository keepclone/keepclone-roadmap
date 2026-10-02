# Say a stalled picture download as a stall, not as the device offline

# Abstract

`B144` bounds each phase of a request. A picture download whose headers
arrive and whose body then stalls past its bound is `AfterHeaders`,
which the engine turns into `BlobExchange::BodyLost`. It puts that
picture off, and ends the pass `Unreachable`. The status then says the
device is offline, `last_attempt_failed`, health `Blocked`, although
the server answered. The old client classified a stalled body the same
way. So this is not a regression; it is a status that says something
false.

# Context

Found in `B144`'s execution, 2026-09-26 (its Follow-up; `B144` is at
review).

```yaml
path:
  core/crates/keepclone-sync/src/ports.rs: Unreachable is BeforeHeaders
    or AfterHeaders
  core/crates/keepclone-sync/src/http.rs: AfterHeaders becomes
    BlobExchange::BodyLost for a blob call
  core/crates/keepclone-sync/src/transfer.rs: BodyLost on a GET puts the
    address off (FIRST_STALL_WAIT_MILLIS, doubling) and the pass ends
    Unreachable
status: an Unreachable ending sets is_offline and last_attempt_failed;
  health Blocked, calm until the 24 h window (ADR-0032 section 2)
why_not_fixed_there: no outcome says "a picture stalled" without a
  message change, which B144's boundaries excluded
```

What the person sees today, online, with one picture whose body the
server stops sending: the crossed-out cloud and "Offline …", while notes
sync normally on the record pass. Once the stall's put-off holds, later
passes skip that picture. The next pass that reaches the server then
clears the offline reading, so the false state lasts about one cadence
per stall. That is a guess from the put-off, not measured.

## Seen on a device, 2026-09-27

The device batch at dcb097b (emulator, B169's steps) reproduced it
without a server that stops sending: a fresh join owed 19 pictures on
a link shaped to 160 kbit/s, online throughout.

```yaml
seen: for the first minutes the sync screen read "Offline. Your
  changes are saved on this device." over "Last synced just now",
  "Nothing is waiting to go out." and "19 pictures are not on this
  device yet."
frame: B169-sync-screen-unreachable.png (the batch's frames, dcb097b)
tiles: the first filled about 4 minutes after the join, then about one
  every 80 s (B169-5-count-over-time.txt)
reading: "Last synced just now" says the record pass reached the
  server, and is_offline (application/sync.rs:103-105) is either
  pass's ending, so the offline reading is most likely the transfer
  pass's download ending BodyLost -> Unreachable, as above. Inferred
  from the screen, not traced in a log
why_it_stalls: every tile's own download (Command::AttachmentBytes,
  parked, one call each) went out at once beside the transfer pass's,
  so each body crawled past the 2-minute bound. That concurrency is a
  task of its own; this task is what the stall is said as
```

On a link that slow, then, "offline" is not one cadence per stall but
minutes of a false headline while the device is online and its notes
sync. Still v2.1: it needs a link far below an ordinary phone's
(`B166`'s "Why v2.1"), the sentence is calm, and nothing is lost.

## Open questions

- Does a stall need to reach health at all? A picture that cannot come
  down is the picture's to say (its tile, its viewer), as ADR-0032's
  2026-09-14 revision decided for a picture too large. One option is a
  transfer ending that sets neither `is_offline` nor
  `last_attempt_failed` and marks the picture stalled. The other is a
  new cause on the blocked axis with its own sentence.
- A stalled upload (`BodyLost` on a PUT) also ends `Unreachable`. Is
  it the same question? The upload's server may not have answered at
  all.

# Goal

A picture download that stalls after the server answered no longer
reads as this device being offline. The status and the sync screen
say what happened, in whichever place ADR-0032 decides.

# Acceptance Criteria

- The maintainer has chosen where a stall is said, and ADR-0032 has a
  revision entry if its table changes.
- A core test: a transfer pass whose only download stalls after the
  headers ends with the new outcome, and the status reads neither
  offline nor failed.
- If the shell gains a sentence or a mark, a widget test pins it.
- `core/doc/architecture/sync.md`'s bounds trap and
  `core/doc/architecture/attachments.md`'s download answers say how a
  stall is reported.
- A device check, the batch's reproduction: a fresh join owing many
  pictures on a shaped slow link does not read "Offline" while the
  record pass reaches the server.
- The core and mobile gates are clean; the bindings are regenerated if
  the message changed.

# Evidence

- `B144`'s `50-result.md`, Follow-up; its `30-plan.md` (the timeout is
  Unreachable, as the old client classified it)
- `core/crates/keepclone-sync/src/ports.rs`, `http.rs`, `transfer.rs`
  (at B144's tip)
- `doc/adr/0032-what-the-app-says-about-sync.md`: section 1, section 2,
  and the Revisions entry of 2026-09-14 (a picture's trouble is the
  picture's to say)
- Depends on `B144`: the stall outcome exists only once it lands
- The device batch at dcb097b (a debug build of main, emulator-5554,
  2026-09-27), B169 steps 2-5: 19 pictures owed at 160 kbit/s, online
  throughout; for the first minutes the headline read "Offline. Your
  changes are saved on this device." Frames in
  `{keepclone}/screenshots/dcb097b`:
  `B169-sync-screen-unreachable.png`, `B169-5-count-over-time.txt`
- `core/crates/keepclone-core/src/application/sync.rs:103-105` (at
  dcb097b): offline is either pass's last ending
