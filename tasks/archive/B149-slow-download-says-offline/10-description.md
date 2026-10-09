# Stop a stalled picture download making the app say it is offline

# Abstract

When a picture download starts but its data stops arriving in time, the
app reports the device as offline, though the server answered and notes
keep syncing. On a test device with 19 pictures to fetch over a slow
link, the sync screen read "Offline" for minutes while it was online
throughout. The old client said the same, so it is not a regression, but
the status says something false.

# Context

Found in `B144`'s execution, 2026-09-26 (its Follow-up; `B144` is
done).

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

## Decided

- **A stall reaches no health** (ADR-0032's revision of 2026-10-06,
  with `U022`, the maintainer's). A stall ends neither offline nor
  failed. The picture keeps its mark, the stall's put-off that `B144`
  built, and the sync screen's picture line and the picture's tile say
  it in plain words. This task is the core's half: the transfer pass's
  ending and the status reading neither offline nor failed. The words,
  the notes listed, what the status carries about a stalled picture and
  the retry from the note are `F153`'s, which depends on this task.
- **A stalled upload stays as it is** (the preparer's default, open to
  veto in `30-plan.md`). An upload that runs out of time is cut before
  any status comes back, so nothing says the server answered; the core
  cannot tell it from a dead route. A lost answer body after a `PUT`'s
  status is rare and leaves the row owed. Both still end `Unreachable`.
- **Google Keep** shows a picture that has not come down yet as a
  placeholder in its note, and says nothing about the whole app being
  offline because one picture is slow. This task brings the headline
  in line with that: a stall is the picture's to say.

# Goal

A picture download that stalls after the server answered no longer
reads as this device being offline, or as a failed sync. The picture
stays owed and put off, as `B144` made it.

# Acceptance Criteria

- A transfer pass whose download stalls after the headers ends
  `Completed`, the picture still owed and put off; the status read
  after it says neither `is_offline` nor `last_attempt_failed`, and
  its health is `Healthy` where nothing else holds it back.
- The same stall after the record pass found the server unreachable
  leaves the status offline: the record pass's ending is not cleared.
- A drawing's own download of a stalled picture answers as it does
  today, and what a lost body on a blob `PUT` or `DELETE` does is
  unchanged.
- `core/doc/architecture/sync.md`, `attachments.md` and
  `application-api.md` say how a stall is reported, and ADR-0032's
  `built_note` and its index row no longer name a stall as offline.
- On the emulator, a fresh join owing many pictures on a link shaped
  slow (`B169`'s batch) does not read "Offline" while the record pass
  reaches the server.
- The core gates are clean. No message, binding or migration change.

# Evidence

- `B144`'s `50-result.md`, Follow-up; its `30-plan.md` (the timeout is
  Unreachable, as the old client classified it)
- `core/crates/keepclone-sync/src/ports.rs`, `http.rs`, `transfer.rs`
  (at B144's tip)
- `doc/adr/0032-what-the-app-says-about-sync.md`: section 1, section 2,
  and the Revisions entries of 2026-09-14 (a picture's trouble is the
  picture's to say) and 2026-10-06 (a missing picture is said on the
  screen and the tile, in plain words), with the `built_note` naming
  "a stall still reads as offline" as unbuilt; `U022`'s `50-result.md`
- Depends on `B144`: the stall outcome exists only once it lands
- The device batch at dcb097b (a debug build of main, emulator-5554,
  2026-09-27), B169 steps 2-5: 19 pictures owed at 160 kbit/s, online
  throughout; for the first minutes the headline read "Offline. Your
  changes are saved on this device." Frames in
  `B169`'s `artifacts-dcb097b/`:
  `B169-sync-screen-unreachable.png`, `B169-5-count-over-time.txt`
- `core/crates/keepclone-core/src/application/sync.rs:103-105` (at
  dcb097b): offline is either pass's last ending
