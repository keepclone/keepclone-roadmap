# Leave a picture the account deleted out of the note, as ADR-0014 draws it

# Abstract

A picture whose bytes the account answers deleted (`BlobDeleted`) is
drawn as a broken-image glyph, "This image cannot be displayed", on the
card and in the editor. `ADR-0014` says that picture draws no tile at
all, and the old client packed the collage without it. A device that
never held the bytes, and asks after another device deleted the
picture, shows a broken picture nobody broke there. The core stops
handing that picture to the card and the editor; the shell draws a
`BlobDeleted` load as the placeholder for the moment before the list
drops it.

# Context

Found in `F117`'s execution (its `50-result.md`, Findings to file, 2).
The old client had the behaviour, so version 1 keeps it (v2.0).

```yaml
the record, at 0607bb0f:
  doc/adr/0014-attachments-as-content-addressed-blobs.md:366-383
    "What a device draws":
      the account says "deleted"        nothing - the tile is not drawn
      the bytes are not the picture's   a broken glyph
    "Nothing in a note, a card or the editor says that a picture was
     removed."
the shell, at 0607bb0f:
  mobile/lib/notes/pictures/blob_image.dart:70-86
    drawsBroken: CoreRefused(BlobDeleted | BlobAddressMismatch) -> true
  mobile/lib/notes/pictures/attachment_tile.dart:102, 163-198
    _Broken: Icons.broken_image_outlined, "This image cannot be
    displayed"; its comment: "A glyph rather than a gap, because the
    note still names the picture."
  mobile/lib/notes/pictures/attachment_viewer.dart:305 the same glyph
  mobile/doc/architecture/pictures.md:140
    | blobDeleted, blobAddressMismatch | broken_image_outlined, ... |
the old client (read-only reference):
  frontend/doc/architecture/attachment-grid.md:115-154
    "the account has said it is deleted | no tile: the collage is
     packed without it"; "A deleted picture is left out, never measured
     and then hidden": the answer is remembered, the read model drops
     the entry and emits again, so the plan is packed from the shorter
     list and the card's predicted height stays exact. No glyph and no
     "removed" mark: it would tell the user about something they did
     not do here, and the edit that removed the picture is on its way
the core, at 0607bb0f:
  core/doc/architecture/attachments.md:87, 104-107
    blobs.state deleted_on_account survives a restart, "so a tile a
    device removed does not flicker back on every launch"
  core/crates/keepclone-core/src/account/attachments.rs:247 reads it
```

`BlobAddressMismatch` keeps its glyph: ADR-0014 draws "the bytes are
not the picture's" as a broken glyph; it is a server or a build being
wrong, logged severe.

## Settled in preparation (default taken, vetoable)

- **The core leaves the picture out.** `Card.attachments` and the
  editor's `Note.attachments` omit an address this device holds no
  bytes for and knows `deleted_on_account`; the shell draws what it is
  handed. No message-shape change. The shell route is closed on a
  phone: the transfer pass downloads every picture and learns a
  deletion without raising any event, and a shell-held set would
  re-measure after every launch. `30-plan.md` has the comparison.
- **The viewer steps, as for any shortened list**: open on the picture
  when it goes, it shows the one in its place and counts one fewer; it
  closes when none is left (`attachment_viewer.dart`, unchanged).
- A device that holds the bytes keeps drawing the picture until the
  edit that removed it arrives (ADR-0014's first row).

# Goal

A picture the account says is deleted draws no tile on a card or in
the editor, and the collage is packed without it, as ADR-0014 says.

# Acceptance Criteria

- On a device without its bytes, a card and the open note whose note
  names a picture the account answered deleted list the others only:
  no tile, no glyph, no "removed" mark, packed as if it were not named.
- Learning the deletion — by a transfer pass, an upload's 410 or a
  drawing's fetch — rebuilds the cards naming it and reports the open
  note changed.
- After a restart the picture stays out with no download sent first.
- A device holding the bytes still lists the picture.
- The note's own attachment list is unchanged: a later edit or copy
  names what the record named.
- A tile or viewer page whose load answers `BlobDeleted` draws the
  placeholder and logs nothing severe; `BlobAddressMismatch` still
  draws the broken glyph and logs severe.
- A card re-emitted one picture shorter draws at the height
  `NoteCardMetrics` predicts; the viewer on it counts one fewer.
- Core and widget tests cover the above, seen red on today's code.
- `mobile/doc/architecture/pictures.md`, the `_Broken` comments and
  `core/doc/architecture/attachments.md` say what is drawn and why.
- The mobile and core gates in `CLAUDE.md` and `cairn arch check` are
  clean.

# Evidence

- `F117`'s `50-result.md`, Findings to file, 2
- `doc/adr/0014-attachments-as-content-addressed-blobs.md:366-383`
- `mobile/lib/notes/pictures/attachment_tile.dart:163-198`,
  `blob_image.dart:70-86`, `attachment_viewer.dart:305`
- `mobile/doc/architecture/pictures.md:140`
- `frontend/doc/architecture/attachment-grid.md:115-154`
- `core/doc/architecture/attachments.md:87, 104-107`
- Neighbour, not a duplicate: `B110` colours the placeholder and the
  broken tile; the glyph stays for `BlobAddressMismatch`
