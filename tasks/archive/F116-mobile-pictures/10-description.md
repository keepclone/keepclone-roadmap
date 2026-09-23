# Give mobile/ a note's pictures: picker, grid and viewer

# Abstract

`F104` put a note's pictures in the core end to end — sealed, stored,
transferred, freed — and no shell can add one or show one: there is no
picker, no grid, no viewer, and nothing measures a picked picture.

# Context

Unit 10's shell half in `F100`; the core half is `F104`. Works against
`F110`'s interface; does not touch `api.rs`. Lands after `F112`, whose
card already packs the collage and reserves its boxes, after `F115`,
which runs the transfer pass, after `F125`, which says per picture what
the account holds, and after `B070`, without which an open editor under
SwiftKey draws neither a moved mark nor a second device's picture until
the caret moves (`30-plan.md`, D14).

## Everything this unit needs already crosses the bridge

Checked at `5acb828` against the generated half and the typed
extensions in `mobile/lib/core/`, and `F125`'s additions against its
branch at `5381ba7` (2026-09-23). **No core change, no `api.rs` change,
no regeneration, no fixture move and no edit under `mobile/lib/core/`**
— the whole unit is Dart. `F125` landed its message change with its
own regeneration, and the seam re-exports the generated package hiding
only `RustLib` and `ExternalLibrary`, so its new types are already in
reach.

```yaml
Operation::AttachPicture{bytes, width, height, mime}:
  an edit of the note, not a command — it puts an entry on the record
  and takes an undo step. Sent through the existing
  CoreEditor.edit(noteId:, operation:, view:)
Operation::RemoveAttachment{hash}:
  an edit too, for the same reason
Command::AttachmentBytes{hash} -> Reply::Bytes{bytes}:
  CoreEditor.attachmentBytes(hash), already written. It reads, may
  download, changes nothing — and asking also puts the address on what
  the next transfer pass fetches
Command::TransferPass -> Reply::TransferFinished{transfer}:
  CoreSync.transferPass(), already written. F115 owns the timer that
  sends it; this unit sends no pass of its own
Card.attachments / Note.attachments: List<CardAttachment>
  CardAttachment{hash, mime, isImage, width?, height?, delivery} — the
  first five are the collage's only inputs, so a box is reserved from
  the record and never from a byte (ADR-0034). is_image is the core's
  answer, not a prefix test a shell re-invents
CardAttachment.delivery: Delivery.{delivered, owed, tooLarge}:
  F125's. Whether this device still owes the account the picture's
  bytes, and whether the account refused them with a 413. Read from the
  blob table on every answer. A typed state and no words: wording is
  the shell's (core/doc/architecture/application-api.md)
CoreEvent.attachmentsArrived{hashes}:
  F125's. One per transfer pass that downloaded something, naming
  exactly the hashes it landed; none for a pass that downloaded
  nothing. It reaches Dart on BridgeCoreClient.events, which already
  streams every CoreEvent, and a test raises it through
  FakeCoreClient.raise
Status.attachmentsNotOnDevice (u32):
  the account-wide count, on F109's typed Status
Status.accountState:
  read with Delivery.owed for "waiting for space" (F125's V3: there is
  no fourth variant, and the shell joins the two)
Failure.pictureTooLarge{sizeBytes, limitBytes},
Failure.pictureTooManyPixels{pixels, limitPixels},
Failure.pictureUnreadable{reason},
Failure.blobNotYetStored{hash}, Failure.blobDeleted{hash},
Failure.blobAddressMismatch{expected, actual}:
  the refusals, typed and already generated
```

The byte cap (10 MiB less the envelope), the pixel cap (2^26), the type
sniffed from the leading bytes and the address stay rules in Rust,
because "a rule a shell could get wrong is a rule written twice". A
bounded copy is what a shell's picker asks the platform for.

## What the core does not answer, and what follows

Three gaps, found while preparing this task. None is closed here; each
is a core change and therefore its own task (`F100`'s rule: one message
change at a time). **Two of the three are answered by `F125`**, which
lands before this unit. Re-read on 2026-09-23 against what it
delivered:

```yaml
no per-picture delivery state:      answered by F125
  CardAttachment.delivery, on a card and a note alike. The core
  supplies the typed state and no sentence, so the words are this
  unit's (below). What a refused picture is called was U012's question;
  ADR-0032's 2026-09-14 revision answers it, and F125 recorded it
no retry for a refused picture:     by design (maintainer, 2026-09-23)
  a 413 is permanent: the mark stays, F135 lists the note, and the
  person removes or replaces the picture. T048 is re-scoped to refuse
  a picture against the server's published limit before sealing it
no signal that bytes arrived:       answered by F125
  one AttachmentsArrived{hashes} per pass, and a tile keyed on a hash
  among them asks again. A download moves no delivery, so nothing else
  is raised for it
```

**The mark does not move on the arrival event.** An upload or a 413
lands no bytes on this device; it changes a picture's delivery, and
`F125` says so the way it says any other change: `ViewChanged` for the
card and, when an editor holds the note open, `NoteChanged { Remote }`.
The mark is redrawn from the card or the note that comes back, and the
arrival event only makes a placeholder ask for its bytes again. One
exception is accepted, `F125`'s: an upload the account answers deleted
(410) moves the card from `Owed` to `Delivered` and marks no open note,
so an editor holding that note keeps the old mark until the edit that
removed the picture arrives on the next pass.

## The words are this unit's: the old client's

`ADR-0032` says a refused picture on the picture, in its viewer and on
the sync screen, off the health axis. The core names the state; this
unit says it, in the words `frontend/` shipped (`F077`):

```yaml
Delivery.delivered:  no mark, no caption
Delivery.owed:
  tile:    a cloud-upload badge, labelled "Not uploaded yet"
  viewer:  no caption; the mark is enough, and it goes a moment later
Delivery.owed, Status.accountState == full:
  tile:    the same badge, labelled "Not uploaded yet, waiting for
           space"
  viewer:  "Waiting for space on your account."
Delivery.tooLarge:   # wins over a full account
  tile:    a red "!" badge, labelled "Too large to upload"
  viewer:  "Too large for this server. Delete it from the note."
```

From `frontend/lib/notes/presentation/attachments/upload_badge.dart`
(`:120-122`, `:168`, and `:24-35` for too large winning) and
`attachment_viewer.dart` (`:291-295`).

**Not this unit's:** `Status.notesWithPicturesTooLarge` is what the sync
screen's card lists ("1 picture is too large for this server. Delete it
from its note."), and that card is `F135`'s. Nothing here reads it.

## Decided: this shell measures, before it calls

The shell measures a picked picture with the platform's decoder and
hands the bytes over with `width`, `height` and `mime` as plain data;
the core never calls back into a shell. The core enforces both caps from
those numbers and sniffs the type itself, and a picture arriving from
another device already carries its dimensions in the note, so this unit
measures only on attach.

Why: Flutter's decoder knows every format the device produces — HEIC
above all — and applies the camera's orientation tag; no callback means
no failing-callback-becomes-a-panic path (`U007`), and the command stays
message-shaped. Cost accepted: the core trusts its own shell's numbers,
and a wrong one distorts the layout of the person's own note and nothing
else.

## What this unit draws

```yaml
the picker:     gallery and camera, asking the platform for a bounded
                copy; frontend/lib/notes/data/device_image_source.dart
                and presentation/note_editor/widgets/add_to_note_sheet
                .dart are the reference
the grid:       the collage — full-bleed above the title in the editor,
                and at the top of the card. Keep's row rule, every tile
                a SizedBox, the states of a tile, one decode keyed on
                the address, and a picture that arrives later evicting
                its key. frontend/doc/architecture/attachment-grid.md
                has all of it; attachment_grid_view.dart,
                attachment_tile.dart and blob_image.dart are the code
the viewer:     full screen, swipe between a note's pictures, zoom, and
                the delete that asks first (attachment_viewer.dart)
the card:       F112 already packs the rows and reserves the boxes
                (AttachmentBoxPlan, ReservedAttachmentBoxes); this unit
                fills those tiles and moves the card's height by nothing
```

## Closed in preparation, 2026-09-22

The three questions this page carried are answered in `30-plan.md`,
where each is a default marked open to veto:

- **Bytes across the bridge**: taken. A bounded copy is about a
  megabyte, and `U007` measured 8 MB at ~30 ms each way.
- **A picture on the account but not on this device**: the reserved box,
  flat, never a spinner. Asking for the bytes enqueues the download, and
  `F125`'s arrival event is what makes that tile ask again.
- **The camera**: in this unit. Keep has it, `image_picker` gives it,
  and on Android it needs no manifest permission.

# Goal

A person adds a picture to a note from the gallery or the camera, sees
it in the grid on the card and in the editor, opens it full screen, and
deletes it — with the caps, the sniffing and the addressing all in the
core.

# Acceptance Criteria

- A picture picked on a device is attached through
  `Operation::AttachPicture`, appears in the editor's grid and on the
  card, and reaches a second device after a transfer pass.
- A picked picture is measured with the platform's decoder and attached
  with its `width`, `height` and `mime` as plain data; no callback
  crosses the bridge, and a picture the decoder cannot read is refused
  in words a person can act on rather than throwing.
- The grid matches `frontend/doc/architecture/attachment-grid.md`: Keep's
  row rule, the tile states, one decode per address, and eviction when a
  picture arrives.
- **A tile says whether the account holds the picture yet, whether it
  waits for space, and whether it was refused as too large**, from
  `CardAttachment.delivery` (`F125`), joined with `Status.accountState
  == full` for the waiting case only. It uses the old client's words,
  which this unit owns: the tile's labels "Not uploaded yet", "Not
  uploaded yet, waiting for space" and "Too large to upload"; the
  viewer's captions "Waiting for space on your account." and "Too large
  for this server. Delete it from the note.". No Dart code derives a
  delivery any other way.
- The mark redraws when the core says the card or the open note moved
  (`ViewChanged`, `NoteChanged { Remote }`), in an editor whose keyboard
  holds a word open too, without writing into the field. Bytes arriving
  (`AttachmentsArrived`) make only the tiles whose hashes it names ask
  again.
- A picture too large, or of a type the core refuses, says so in words a
  person can act on; the refusal comes from the core's typed variants,
  and no Dart code re-derives a cap, an address or a media type.
- The card is exactly as tall before a picture's bytes arrive as after,
  and `F112`'s height prediction is unchanged.
- The viewer opens full screen, swipes between a note's pictures, and
  asks before deleting; a read-only note offers no deletion.
- Widget tests cover the grid, the tile states, the viewer, the picker's
  refusals and both cap refusals against the hand-written fake, with no
  core library present.
- Checked by hand on a device against a stack of the branch: attach from
  the gallery and from the camera, sync, view on the second device,
  delete.
- `cd mobile && fvm flutter analyze` clean, `fvm flutter test` green,
  `cairn arch check` adds no finding.
- `mobile/doc/` describes the picture surface and its slice; nothing
  under `frontend/` is edited.

# Evidence

- `F104`'s `50-result.md` and `core/doc/architecture/attachments.md`,
  including its five traps
- `core/crates/keepclone-core/src/image.rs` — `MAX_PLAINTEXT_BYTES`,
  `MAX_PIXELS = 1 << 26`, `sniff_media_type`; HEIC and AVIF are
  deliberately not sniffed
- `core/crates/keepclone-core/src/account/attachments.rs` — the check
  order (size, sniffed type, zero dimension, pixel count), and that
  asking for bytes enqueues the download
- `ADR-0014`, `ADR-0032`, `ADR-0034`, `ADR-0035`
- `frontend/doc/architecture/attachment-grid.md`,
  `frontend/doc/architecture/attachments.md`;
  `frontend/lib/notes/presentation/attachments/`
- `U007`'s `50-result.md` — the callback panic, and bytes across the
  bridge
- `F125` (branch at `5381ba7`): `Delivery`, `AttachmentsArrived {
  hashes }`, and `core/doc/architecture/application-api.md`'s card and
  event sections. What a refused picture is called was `U012`'s
  question, answered by `ADR-0032`'s 2026-09-14 revision and recorded in
  `F125`'s "Decided here"
- `frontend/lib/notes/presentation/attachments/upload_badge.dart`,
  `attachment_viewer.dart`: the words
- `B070` (on `main` at `cfd1ad4`): the reconcile that no longer waits
  for a composition to end
- `mobile/lib/main.dart:196` and `sync/widgets/sync_status_action.dart:
  65-67`: `SyncRunning` is inside `home`, so a pushed route is not under
  `SyncPresenceScope`
- `T048` — re-scoped 2026-09-23: no retry; the core refuses against the
  server's published limit. Not this unit
