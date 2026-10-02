# Say on the sync screen that pictures are waiting to go out

# Abstract

While a picture is owed (attached here and not yet uploaded), its tile
shows "Not uploaded yet", but the sync screen says "Nothing is waiting
to go out." The sentence reads only queued record rows, and the core's
status names no note with an owed picture. The core gains the list of
notes holding an owed picture, and the sync screen lists them, each with
"Open note", so the person can find the picture, delete or change it,
or wait and look again.

# Context

## What was seen

Device check of 2026-09-24, build `044e912`, F116 step 6: the stack
was stopped, a picture was attached, and its tile showed the mark. The
sync screen said nothing about the picture.

## What the code does now

- Shell: `outboundImpact` (`mobile/lib/sync/sync_words.dart`) reads
  `Status.queued` only. The screen says how many pictures are not on
  this device yet (the download side), and nothing about the upload
  side. `F135`'s set-aside section lists the notes holding a picture
  refused as too large, each with "Open note".
- Core: `Status` (`application/messages.rs`) has `has_undelivered_work`,
  a bool that includes owed uploads, and `notes_with_pictures_too_large`
  (`F139`'s entries). Nothing names a note with an owed picture.
- The blob tables do not know which note names an address: `blobs` is
  keyed by address alone, and one address can be named by several notes
  or by none. What a note names lives only in its document.

## The maintainer's answer (2026-09-24)

- **No count.** ADR-0032 r2026-09-16's "a bool and not a count" stays:
  a count would re-render the status once per picture. The screen says
  no "n pictures".
- **Which pictures, by note.** A picture id means nothing to the person,
  so the sync screen lists the notes carrying pictures not yet uploaded.
  From there they open the note, see the picture (its tile wears the
  mark), and delete or change it, or wait and check again.
- "Pictures owed" is acceptable wording.

## ADR-0032 is not revised

The status gains a list of note ids, compared by value like every field
on it (§7). Two owed pictures in one note and three are the same entry,
so the list changes only when a note gains its first owed picture or
loses its last: an attach here, a transfer pass (one command and one
comparison, however many pictures it sends), a removal, or a pull that
takes the picture off the note. Trash and restore do not change it,
since a trashed note's picture still goes up and stays listed. The list
moves no axis: not health, the ladder, the badge or the headline. That
is r2026-09-16's rule, kept.

## Not covered elsewhere

`F135` names notes with too-large pictures; a too-large picture is not
owed and is not in this list. `F144` is storage on a full account.
`T048` checks the server's limit before sealing. `B100` counts a
refused transfer as a failed attempt. `T040` owns what the status
costs per writing command.

# Goal

While a picture made here is waiting to be uploaded, the sync screen
lists the note it is on, with a way into it, and "Nothing is waiting to
go out." is said only when no row is queued and no note is listed.

# Acceptance Criteria

- Core: `Status.notes_with_pictures_owed` lists, in note-id order, the
  notes (trashed ones included) naming a picture this device sealed and
  the account has neither stored nor refused. Core tests pin: a note
  joins on attach; it leaves when a transfer pass uploads its last owed
  picture, and stays while one of its two is still owed; a note holding
  only a too-large picture is not in it; a picture removed from its note
  before it went up takes the note out; a trashed note stays in it.
  Attaching to a second note while a first is listed raises
  `StatusChanged`, and health, loudness, severity, remedy and `queued`
  do not move for it. With no owed picture, building the status decodes
  no note for this list.
- Shell: while the list is non-empty the sync screen shows a section
  "Pictures waiting to go out" with one card per note ("Note · <id
  head>", "Not uploaded yet.", "Open note"); while the account is full
  the card's line reads "Not uploaded yet, waiting for room."; the
  summary does not say "Nothing is waiting to go out."; no text on the
  screen says a number of owed pictures. Widget tests over the fake core
  pin these, that "Open note" pushes that note's editor, and that the
  headline is the same with and without the list.
- `core/doc/architecture/application-api.md` (the status) and
  `mobile/doc/architecture/sync.md` (the sync screen) describe the list
  and the section. ADR-0032 is unchanged.
- The core gate, the binding regeneration check and the mobile gate in
  the plan are clean.

# Evidence

- Device check of 2026-09-24, a debug build of main at `044e912`, by
  the maintainer on a Galaxy S23: `F116` step 6 (stop the stack, attach
  a picture, start the stack) passed; the tile showed the cloud icon,
  and the sync screen said nothing about the picture waiting to go
  out. `F116`'s result records it
- The maintainer's answer to the first preparation, 2026-09-24
- `mobile/lib/sync/sync_words.dart`, `outboundImpact`;
  `mobile/lib/sync/sync_screen.dart`, `_Summary`;
  `mobile/lib/sync/widgets/set_aside_card.dart`, `PicturesTooLargeCard`
- `core/crates/keepclone-core/src/application/status.rs`, `status_over`
- `core/crates/keepclone-core/src/account/attachments.rs`,
  `notes_with_refused_attachments`
- `core/crates/keepclone-sync/src/blobs.rs`, `undelivered`, `pending`
- `core/doc/architecture/application-api.md`, "The count of pictures
  not on this device reads the open note from the kept copy"
- `doc/adr/0032-what-the-app-says-about-sync.md`, revision 2026-09-16
