# Say on the sync screen whether everything is here, and let a person retry a missing picture

# Abstract

Online, with nothing left to send and 19 pictures not downloaded yet,
the sync screen's headline says "Everything is synced", so a person who
opens a note and finds a grey box where a picture should be has no
reason why and nothing to do. The screen should answer two questions in
order, "is what I made here on the server?" and "does this device have
everything?", and say "synced" only when both hold. Where pictures are
missing it says why in plain words and names their notes, and a picture
that failed can be retried from its note.

# Context

Decided with the maintainer on 2026-10-06, answering `U020` and `U022`;
recorded in ADR-0032's 2026-10-06 revision. The person's two use cases
set the order:

```yaml
"I typed something, is it safe?":   1. upload, 2. download
"I want to look something up here": 1. download, 2. upload
one_button: the core's order already serves both - notes first, then
  picture uploads before picture downloads, the picture on screen
  first (keepclone-sync/src/transfer.rs:1-16) - so one Sync now, not
  an upload button and a download button
```

What a person sees today (read at main b9304ba4):

```text
SC  sync screen, online, nothing to send, pictures not downloaded
  ✓ Everything is synced                    <- sync_words.dart:254-265
    19 pictures are not on this device yet. <- no reason, no next step
                                [ Sync now ] <- does not touch pictures (B114)
  in the note: a flat grey box, no words (attachment_tile.dart:166-186)
```

`B114` (done) has since made *Sync now* try every picture. `B149`
(ready) makes a stalled download stop reading as offline; until this
task lands, that state reads "Everything is synced" over the picture
line (`B149`'s veto row 4).

The loop to prevent: "I see pictures are missing, I tap Sync now, it
finishes, it still says pictures are missing, I tap again, still the
same - why, and what can I do?"

**Google Keep** shows a picture that has not come down yet as a
placeholder on its tile and offers a retry on tap; it has no sync
screen and never lists missing pictures on one. The tile half here is
Keep's. The sync screen is this app's own surface (ADR-0032 §6), and
lists notes, never pictures, as the maintainer decided below.

## Decisions (2026-10-06, the maintainer's)

```yaml
two_questions: the screen answers "is what I made here on the server?"
  first and "does this device have everything?" second; no surface
  says or shows "synced" unless both are yes
the_tap_is_never_refused: Sync now tries every picture now, a stalled
  one included, every time it is tapped; the waits that protect a
  slow link (4 min doubling to 1 h after a stall) govern the automatic
  retries only (U022: A; built by B114)
proof_the_tap_was_honoured: while pictures move, a count that goes
  down ("Downloading pictures: 7 of 19"); after a failed try, "tried
  just now"
reason_in_plain_words: e.g. "The connection stopped while they were
  downloading." - no stall, bound, pass or row
what_helps: "They will download when the connection is better", so the
  person knows the app keeps trying and need not keep tapping
where_to_look: the notes holding a missing picture, each a tap away to
  the note; no list of pictures on the sync screen
one_picture: a picture whose download failed shows a retry glyph on its
  grey box in the note; a tap tries that picture now, ahead of the
  others. A plain grey box (an ordinary short wait) stays without words
the_button: Sync now shows busy while something is moving (the same
  signal that pulses the app-bar icon), not on every 5 s pass, which
  would flicker; a tap in the short window of an empty pass joins it,
  as built (U020: the core unchanged)
hidden: the 5 s schedule, the 2-minute bound, the doubling waits, the
  word "stalled", rows and passes
```

## Decided in preparation (defaults open to veto, `30-plan.md`)

```yaml
words_and_glyph: the headline over missing pictures is "Your changes
  are on the server. Some pictures are not on this device yet." under
  the cloud with a down arrow, not pulsing; the maintainer picks the
  final words from frames a widget test draws
never_arrives: a picture the account deleted and this device holds no
  bytes for (B172, landing first), and one whose bytes did not match
  (this task), is counted nowhere and holds no headline: the tile says
  it, as ADR-0032 r2026-10-06 says. A picture the account answers
  "not stored yet" stays counted (RFC008, option a): a 404 cannot be
  told from a picture on its way (ADR-0014 §6)
not_stored_says_so: RFC008's answer folds in what a lost or refused
  upload needs, since no other option reaches the lost device: the
  status names the pictures the account answered "not stored", and
  the sync screen says for their notes that the device that added the
  picture has not uploaded it, and that deleting the picture in the
  note is the way out if that device is gone; the maintainer picks the
  words from frames with the others
status_adds: the notes holding a picture not on this device, the
  pictures whose download stalled, and when the latest stall was - ids
  and one instant, no moving counter (ADR-0032 §7)
retry_message: a new command naming the picture ends that picture's
  wait; the tile then asks for its bytes as it always does, at once
uploads: no retry glyph; the tile keeps "Not uploaded yet" and Sync
  now is the retry; a slow upload reading offline is B211's
```

## Affected tasks

```yaml
B114:  done. Sync now runs the picture transfer and ends every
       picture's wait; this task's "tried just now" and the count rest
       on it
B149:  ready. A stall marks the picture instead of reading as offline;
       this task's reason line rests on that mark. This task rebases
       onto it
B166:  a download gets time while data arrives; without it a retry on a
       slow link cannot succeed, and the loop above stays
B178:  fewer downloads at once; the stalls the app causes itself
B172:  ready. Leaves a deleted picture out of the count; lands before
       this task, whose headline and list of notes need that meaning.
       This task rebases onto it
B211:  a slow upload says offline; untouched here
B148:  the badge; question 1 only, unchanged by this task
```

# Goal

A person who opens the sync screen can tell whether everything they made
is on the server and whether this device has everything; where a
picture is missing they see why, what helps and which notes hold it, and
they can try it again from the note. A picture the server has never
received says so, with the way out for one that will never come.

# Acceptance Criteria

- No surface says "Everything is synced" or shows the check while a
  picture that can still arrive is not on this device; with none
  missing it does, as before.
- A picture that can never arrive (deleted on the account and not held
  here, as `B172` makes the count say, or bytes that did not match) is
  not counted as missing, holds the headline off nothing, and names no
  note on the sync screen.
- The sync screen lists the notes holding a picture not on this device;
  a tap opens the note.
- A picture the account answered "not stored" stays counted and keeps
  the headline off (a host test pins it); the sync screen's line for
  its note says the device that added it has not uploaded it, and that
  deleting the picture in the note is the way out if that device is
  gone; its grey tile in the note opens the viewer, whose Delete
  removes it (RFC008).
- After a failed download, the picture line says the reason, what
  helps and when the picture was last tried ("Tried just now" after a
  try); while pictures download, the count falls.
- A picture whose download failed shows a retry glyph on its tile in
  the note; a tap sends a request for that picture at once, whatever
  its wait, while the automatic schedule's waits stand for the others.
  Once its bytes land, every tile of that picture draws it, the card
  behind the editor included.
- The Sync now button shows busy while the status reports activity and
  from a tap until its record pass ends, never because a scheduled pass is in
  flight.
- ADR-0032's `built_note`, `mobile/doc/architecture/sync.md`,
  `mobile/doc/architecture/pictures.md`,
  `core/doc/architecture/application-api.md` and
  `core/doc/architecture/attachments.md` say what is built;
  `attachments.md` names under its own heading that a picture never
  stored keeps "synced" off for good, and why (RFC008).
- The core and mobile gates are clean; frames of the new sync-screen
  states and the retry tile are drawn for the maintainer to pick the
  words; an emulator step on a link shaped slow (as B169's batch)
  shows the flow from first screen to retry.

# Evidence

- ADR-0032, Revisions, 2026-10-06
- `U020`, `U022` (answered 2026-10-06)
- `mobile/lib/sync/sync_words.dart:256-271` (the headline reads
  question 1 only), `mobile/lib/sync/sync_screen.dart:143,159` (the
  picture line), `mobile/lib/notes/pictures/attachment_tile.dart:167-187`
  (the placeholder), at `2c8dc2aa`
- `core/crates/keepclone-sync/src/transfer.rs:1-16` (the order)
- `B149`'s "Seen on a device, 2026-09-27": 19 pictures at 160 kbit/s
- Depends on `B172` (the count's meaning) and `B149` (the stall's
  mark); both ready, both land first
