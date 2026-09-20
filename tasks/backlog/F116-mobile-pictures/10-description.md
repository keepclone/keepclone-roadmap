# Give mobile/ a note's pictures: picker, grid and viewer

# Abstract

`F104` put a note's pictures in the core end to end — sealed, stored,
transferred, freed — and no shell can add one or show one: there is no
picker, no grid, no viewer, and nothing measures a picked picture.

# Context

Unit 10's shell half in `F100`; the core half is `F104`. Works against
`F110`'s interface; does not touch `api.rs`. Runs beside `F111`, `F112`,
`F113` and `F115`.

What the core already offers (`core/crates/keepclone-core/src/account/
attachments.rs`, and the page `core/doc/architecture/attachments.md`):

```text
attach_picture(note_id, bytes, width, height, mime) -> AttachmentRef
attachment_bytes(address) -> Vec<u8>
remove_attachment(note_id, address) -> Edit
transfer_pass() -> TransferOutcome
retry_refused_attachments()
attachments_not_on_device() -> usize
```

`F108` gives the command that shape. The byte cap, the pixel cap, the
type sniffed from the leading bytes and the address stay rules in Rust,
because "a rule a shell could get wrong is a rule written twice". A
bounded copy is what a shell's picker asks the platform for.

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
message-shaped. One implementation covers Android and iOS, and the
browser's is about twenty lines, so it is written twice in total. Cost
accepted: the core trusts its own shell's numbers, and a wrong one
distorts the layout of the person's own note and nothing else.

## What this unit draws

```yaml
the picker:     gallery and camera, asking the platform for a bounded
                copy; frontend/lib/notes/presentation/note_editor/
                attach_pictures.dart and widgets/add_to_note_sheet.dart
                are the reference
the grid:       the collage above the title, on the card and in the
                editor. Keep's row rule, every tile a SizedBox, the
                states of a tile, the mark while a picture is not on the
                server, one decode keyed on the address, and a picture
                that arrives later evicting its key —
                frontend/doc/architecture/attachment-grid.md has all of
                it, and attachment_grid_plan.dart, attachment_grid_view
                .dart, attachment_tile.dart, blob_image.dart,
                attachment_watch.dart, upload_badge.dart are the code
the viewer:     full screen, and the delete that asks first
                (attachment_viewer.dart)
the card:       F112 reserves the space the Card's attachment plan
                describes; this unit fills those tiles
```

## Open questions

- Whether a picked picture crosses the bridge as bytes and what that
  costs: `U007` measured 8 MB at about 30 ms each way, which is fine for
  the 10 MB cap but is not free.
- What the grid shows while a picture is on the account but not on this
  device (`attachments_not_on_device`), and whether the shell drives
  `transfer_pass` or `F109`'s schedule does.
- Whether the camera is in this unit or waits: Keep has it, and it is a
  permission and a plugin more.

# Goal

A person adds a picture to a note from the gallery or the camera, sees it
in the grid on the card and in the editor, opens it full screen, and
deletes it — with the caps, the sniffing and the addressing all in the
core.

# Acceptance Criteria

- A picture picked on a device is attached through `attach_picture`,
  appears in the editor's grid and on the card, and survives a sync pass
  to a second device.
- A picked picture is measured with the platform's decoder and attached
  with its `width`, `height` and `mime` as plain data; no callback
  crosses the bridge, and a picture the decoder cannot read is refused
  in words a person can act on rather than throwing.
- The grid matches `frontend/doc/architecture/attachment-grid.md`: Keep's
  row rule, the tile states, the mark for a picture not yet on the
  server, one decode per address, and eviction when a picture arrives.
- A picture too large, or of a type the core refuses, says so in words a
  person can act on; the refusal comes from the core's typed variants.
- The viewer opens full screen and asks before deleting.
- Widget tests cover the grid, the tile states and the viewer against the
  hand-written fake, with no core library present.
- Checked by hand on a device against a stack of the branch: attach,
  sync, view on the second device, delete.
- `cd mobile && fvm flutter analyze` clean, `fvm flutter test` green,
  `cairn arch check` clean.
- `mobile/doc/` describes the attachment surface; nothing under
  `frontend/` is edited.

# Evidence

- `F104`'s `50-result.md` and `core/doc/architecture/attachments.md`,
  including its four traps
- `core/crates/keepclone-core/src/image.rs` — what the measurement is
  and is not; `F108` turns it into fields on the attach command
- `ADR-0014`, `ADR-0034`, `ADR-0035`
- `frontend/doc/architecture/attachment-grid.md`,
  `frontend/doc/architecture/attachments.md`;
  `frontend/lib/notes/presentation/attachments/`
- `U007`'s `50-result.md` — the callback panic, and bytes across the
  bridge
