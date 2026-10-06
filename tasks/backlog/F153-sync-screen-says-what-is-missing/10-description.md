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

The loop to prevent: "I see pictures are missing, I tap Sync now, it
finishes, it still says pictures are missing, I tap again, still the
same - why, and what can I do?"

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

## Open questions

- **Words and glyph.** The headline and the app-bar glyph when what was
  made here is on the server and pictures are missing: which sentence,
  and which glyph (not the check). To be picked from a rendering.
- **A picture that can never arrive** (deleted by the account, `B172`;
  bytes that do not match, the tile's `_Broken`): it must not hold the
  headline off "synced" forever. Said on its tile only, as a picture too
  large already is (ADR-0032 r2026-09-14)?
- **What the core adds to the status**: the notes holding a picture not
  on this device (today only `attachments_not_on_device`, a count), and
  which pictures failed and when they were last tried. Each must keep the
  status a value compared by value (ADR-0032 §7): ids, a time of the last
  try, no moving counter. The download progress ("7 of 19") is the
  count the status already carries, falling.
- **The one-picture retry's message**: a new command naming the picture,
  or `AttachmentBytes` marked as asked by the person.
- **Uploads**: a picture that failed to go up (wait 2 s up to 4 min) -
  the same retry glyph on its tile, or Sync now alone?

## Affected tasks

```yaml
B114:  Sync now runs the picture transfer and ends every picture's
       wait; this task's "tried just now" and the count rest on it
B149:  a stall marks the picture instead of reading as offline; this
       task's reason line rests on that mark
B166:  a download gets time while data arrives; without it a retry on a
       slow link cannot succeed, and the loop above stays
B178:  fewer downloads at once; the stalls the app causes itself
B172:  a deleted picture counted as still to come (the open question)
B148:  the badge; question 1 only, unchanged by this task
```

# Goal

A person who opens the sync screen can tell whether everything they made
is on the server and whether this device has everything; where a
picture is missing they see why, what helps and which notes hold it, and
they can try it again from the note.

# Acceptance Criteria

- No surface says "Everything is synced" or shows the check while a
  picture that can still arrive is not on this device. Widget tests on
  the fakes: online, nothing owed, pictures not on device -> not
  "Everything is synced"; the same with none -> "Everything is synced".
- The sync screen lists the notes holding a picture not on this device;
  a tap opens the note.
- The picture line says the reason and the next step after a failed try,
  and "tried just now" (or the time) after a try; while pictures
  download, the count falls.
- A picture whose download failed shows a retry glyph in its note; a tap
  sends a request for that picture at once, whatever its wait. A core
  test: a picture inside its stall wait, the person's retry -> a request
  goes out; the automatic schedule still waits.
- The Sync now button shows busy while the status reports activity, not
  while an empty pass is in flight.
- ADR-0032, `mobile/doc/architecture/sync.md` and
  `core/doc/architecture/attachments.md` say what is built.
- The core and mobile gates are clean; an emulator step on a link shaped
  slow (as B169's batch) shows the flow above from first screen to retry.

# Evidence

- ADR-0032, Revisions, 2026-10-06
- `U020`, `U022` (answered 2026-10-06)
- `mobile/lib/sync/sync_words.dart:254-265` (the headline reads
  question 1 only), `mobile/lib/sync/sync_screen.dart:122` (the picture
  line), `mobile/lib/notes/pictures/attachment_tile.dart:166-186` (the
  placeholder)
- `core/crates/keepclone-sync/src/transfer.rs:1-16` (the order)
- `B149`'s "Seen on a device, 2026-09-27": 19 pictures at 160 kbit/s
