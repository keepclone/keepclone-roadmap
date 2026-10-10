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
own uploads first:  ADR-0014 §8; every download waits behind this
                    phone's uploads (B165, RFC010)
no pass:            offline, or the app in the background
```

RFC008 (accepted, option a) chose to tell the person and give the way
out: "true as far as the device knows". The words claim more than that:
they state what the other device did, as a present fact.

This fix stands on its own, whatever RFC010 answers. Under RFC010's
option a the phone asks sooner, but the four-minute wait and an offline
phone still leave the line wrong.

Google Keep shows no such line: it shows a picture once it can fetch
it, and never tells the person another device failed to upload.

**Affected tasks.** B165 (RFC010, option a) makes the phone ask again
sooner while its own uploads are owed, and tests that the picture
lands; what the sync screen says meanwhile, and when the line leaves,
is B225's alone.

# Open questions

- **Ask again, or say less.** Either the phone asks the server again
  before it shows the line (and drops the note when the answer is
  bytes), or the words say only what the phone knows ("The server did
  not have it when this phone last asked, at 14:02"), or both. The
  second changes the words RFC008 approved.
- **When to offer deleting.** The way out exists for a lost device. How
  sure the phone must be before it offers it (several answers, a time)
  is open; attachments.md says a count of waits is not the rule for the
  headline, which does not settle the offer.

# Goal

The sync screen never states that a picture was not uploaded while the
server holds it, beyond the time one request takes, and never points
the person at deleting such a picture.

# Acceptance Criteria

- A picture told "not stored", whose bytes then reach the account, is
  not named as not uploaded on the next status the phone reports after
  it could have asked, whatever this phone has to upload. A test on
  `FakeServer` with the manual clock, red at the base.
- What the sync screen says of a picture told "not stored" is true at
  the time it says it, in the words the open question settles; a
  widget test pins the words.
- `core/doc/architecture/attachments.md` and the sync screen's page
  under `mobile/doc/architecture/` say what the line claims and when it
  leaves.
- The core gate in `core/CLAUDE.md` and `fvm flutter analyze` are
  clean.

# Evidence

- Found while reworking RFC010 on 2026-10-10. The maintainer: "That is
  my bigger concern than the 28 min, because it is a false statement
  misleading the user. That must be fixed anyway."
- `B165`'s `10-description.md`, "RFC008 makes it worse"
- RFC008 (accepted, option a); `F153` (done), its `60-review.md`, R2
- `core/doc/architecture/attachments.md`, the not-stored list and the
  404 wait
