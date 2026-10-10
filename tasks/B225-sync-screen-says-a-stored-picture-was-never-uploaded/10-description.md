# Stop the sync screen saying a picture was never uploaded once it is on the server

# Abstract

The sync screen tells a person that a picture "was not uploaded by the
device that added it" and that deleting it is the way out. It says so
on the strength of the server's answer the last time this phone asked,
which can be minutes old. A person who believes it deletes, from every
device, a picture that is safe on the server.

Example: on the laptop a picture is added to a note. The phone pulls
the note before the laptop has sent the picture and is told "not
stored". A minute later the picture is on the server. The phone keeps
saying it was never uploaded until it asks again: up to four minutes
later, and for as long as its own uploads go first (B165).

# Context

What the phone knows (read on main at `6f0ea8a6`, not run):

```yaml
core/crates/keepclone-sync/src/engine.rs:
  answered_not_stored: true while the picture's 404 wait has grown and
                       no download of it stalled; in memory
  said_of:             names the notes of every such picture in
                       BlobsNotOnDevice.notes_not_stored
core/crates/keepclone-core/src/application/status.rs:
  notes_with_pictures_not_stored, trashed_notes_with_pictures_not_stored
mobile/lib/sync/sync_words.dart:
  178  "Not uploaded by the device that added it. If that device is gone,
        delete the picture in the note."
  185  the same, for a note in the trash
core/doc/architecture/attachments.md:
  "A 404 is 'not yet'": the wait doubles from two seconds to four
  minutes; the mark leaves only when the bytes land or the account
  answers deleted
```

So the mark is the last answer, not the present state. It stays wrong
after the picture reaches the server for as long as this phone does not
ask again:

```yaml
the 404 wait:       up to four minutes once it has doubled
own uploads first:  ADR-0014 §8; every transfer download waits behind
                    this phone's uploads (B165, RFC010)
no pass:            offline, or the app in the background
```

RFC008 (accepted, option a) chose to tell the person and give the way
out, on the rationale "a device says only what it knows". The words
claim more than that: they state what the other device did, as a
present fact.

**What already asks at once.** A picture a screen draws is fetched by
that drawing, on a call of its own beside the transfer, and the 404
wait does not hold it back: only a stall does (`transfer.rs`,
`want_download`). A tile whose load failed is evicted from Flutter's
image cache, so a tile built anew asks again
(`mobile/doc/architecture/pictures.md`, "A failed image load stays in
the cache"). So the way out the card names, "Open note", then the
picture's tile, then the viewer's Delete, already asks the server
before the person can delete. Neither is pinned for this case.

Google Keep shows no such line: it shows a picture once it can fetch
it, and never tells the person another device failed to upload.

Decided (preparation under a lead, 2026-10-10; each is a row in
`30-plan.md`, "Open to veto"):

- Decided: **say less.** The card says only what this phone was told,
  with no claim about the other device: "Not on the server when this
  phone last asked." It keeps RFC008's way out: "If the device that
  added it is gone, delete the picture in the note." The trashed card
  keeps its own way out after the same first sentence. No age is
  shown.
- Decided: **deleting stays offered as RFC008 has it**, with no count
  of answers and no time first. What keeps it safe is that the way to
  Delete asks the server again first (above); this task pins that.
- Decided: **when the phone asks, and when a note leaves the list, do
  not change.** That is the transfer's (B165) and the drawing's, as
  today.

**Affected tasks.** B165 owns when the phone asks again; B225 owns the
words. The line between them is in `30-plan.md`, "Boundaries".

# Goal

The sync screen never states that a picture was not uploaded; it says
only what the server answered when this phone last asked. The way to
delete such a picture asks the server again before the person can
delete it, so a picture already on the server is drawn instead.

# Acceptance Criteria

- The sync screen's card for a note whose picture the server answered
  "not stored" says what the phone was told and when ("when this phone
  last asked"), and nothing about what the other device did; the
  trashed note's card the same. A test pins both sentences.
- Opening such a note asks the server again for the picture, though
  an earlier load of it failed in this process, though its 404 wait
  has not run out, and whatever this phone has to upload. When the
  bytes are there, the picture is drawn and the note leaves the
  not-stored list.
- `core/doc/architecture/attachments.md`, `application-api.md`, the
  `Status` field's doc and `mobile/doc/architecture/sync.md` say what
  the line claims and that the way to Delete asks again. No sentence
  in code or docs states as a fact that the other device has not
  uploaded the picture.
- `cargo clippy` and `fvm flutter analyze` are clean, the core and
  mobile tests pass, and regenerating the binding changes nothing.

# Evidence

- Found while reworking RFC010 on 2026-10-10. The maintainer: "That is
  my bigger concern than the 28 min, because it is a false statement
  misleading the user. That must be fixed anyway."
- RFC008 (accepted, option a), its answer's rationale; `F153` (done),
  its `60-review.md`, R2, and its frames f and g
- `core/doc/architecture/attachments.md`, "A picture never stored
  keeps "synced" off for good"; `mobile/doc/architecture/sync.md`, "A
  picture not on this device yet says why, and where it is"
- At `6f0ea8a6`: `transfer.rs` `want_download`, `download_start`,
  `downloaded`; `keepclone-core` `application/calls.rs` `bytes`,
  `start_drawing`; `mobile/lib/notes/pictures/attachment_tile.dart`
