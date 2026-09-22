# Give mobile/ a note's pictures: picker, grid and viewer

# Abstract

`F104` put a note's pictures in the core end to end — sealed, stored,
transferred, freed — and no shell can add one or show one: there is no
picker, no grid, no viewer, and nothing measures a picked picture.

# Context

Unit 10's shell half in `F100`; the core half is `F104`. Works against
`F110`'s interface; does not touch `api.rs`. Lands after `F112`, whose
card already packs the collage and reserves its boxes, and after `F115`,
which runs the transfer pass.

## Everything this unit needs already crosses the bridge

Checked at `5acb828` against the generated half and the typed
extensions in `mobile/lib/core/`. **No core change, no `api.rs` change,
no regeneration and no fixture move** — the whole unit is Dart.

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
  CardAttachment{hash, mime, isImage, width?, height?} — the collage's
  only inputs, so a box is reserved from the record and never from a
  byte (ADR-0034). is_image is the core's answer, not a prefix test a
  shell re-invents
Status.attachmentsNotOnDevice (u32):
  the account-wide count, on F109's typed Status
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
change at a time). **Two of the three are `F125`, which now lands before
this unit (2026-09-22)**: the per-picture delivery state and the event
that says a picture arrived. The mark below is therefore drawn, and the
criterion that names it is back under Acceptance Criteria.

```yaml
no per-picture delivery state:
  nothing says which of a note's pictures the account already holds,
  and nothing carries the `too_large` mark a 413 wrote — not on
  CardAttachment, not on Status. F125 puts both on the wire, with
  U012 behind it for what a refused picture is called; this unit draws
  the mark and invents no answer in Dart
no retry for a refused picture:
  Account::retry_refused_attachments is a facade method with no
  Command in front of it, so a 413 is permanent from a shell's side
no signal that bytes arrived:
  a transfer pass raises no NoteChanged and no per-hash event, so the
  only thing that moves is the account-wide
  Status.attachments_not_on_device. F125 raises the event, and this
  unit redraws the tile it names rather than every tile on screen
```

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
- **A tile says whether the account holds the picture yet, and whether
  it was refused as too large**, from the delivery state `F125` puts on
  each attachment and in the words the core supplies; no Dart code
  derives either. The tile that arrives is the one that redraws.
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
- `ADR-0014`, `ADR-0034`, `ADR-0035`
- `frontend/doc/architecture/attachment-grid.md`,
  `frontend/doc/architecture/attachments.md`;
  `frontend/lib/notes/presentation/attachments/`
- `U007`'s `50-result.md` — the callback panic, and bytes across the
  bridge
- `F125` — the per-picture delivery state and the arrival event this
  unit draws from; `U012` — what a refused picture is called
- `T048` — no retry for a refused picture; still open, and not this unit
