# Leave a picture the account deleted out of the note, as ADR-0014 draws it

# Abstract

A picture whose bytes the account answers deleted (`BlobDeleted`) is
drawn as a broken-image glyph, "This image cannot be displayed", on the
card and in the editor. `ADR-0014` says that picture draws no tile at
all, and the old client packed the collage without it. A device that
never held the bytes, and asks after another device deleted the
picture, shows a broken picture nobody broke there.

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

## Open questions

- **Where the picture is left out.** (a) The shell: after a
  `BlobDeleted`, the note's plan is packed without the address, as the
  old client's read model did; the card changes height once, and the
  list's height prediction (`NoteCardMetrics`) has to hear of it.
  (b) The core: the card and the open note hand the shell only
  addresses that are not `deleted_on_account`, so the shell never
  measures one. (b) keeps the rule out of the shell and survives a
  restart for free, and adds a core half (components gain `core`);
  (a) is closest to the old client.
- Whether the viewer, open on a picture when its deletion is learnt,
  closes or steps to the next picture.

# Goal

A picture the account says is deleted draws no tile on a card or in
the editor, and the collage is packed without it, as ADR-0014 says.

# Acceptance Criteria

- A card and the editor whose note names a picture answered
  `BlobDeleted` draw no tile for it, no glyph and no "removed" mark;
  the remaining pictures are packed as if it were not named.
- A card's height after the picture leaves equals the height the list
  predicts for it (no measured-then-hidden gap).
- `BlobAddressMismatch` still draws the broken glyph.
- After a restart the deleted picture stays out without a fetch
  drawing it first.
- Widget tests (and core tests, if the core half is chosen) cover the
  above, seen red on today's code.
- `mobile/doc/architecture/pictures.md`'s table and the `_Broken`
  comment say what is drawn and why.
- The mobile gate in `CLAUDE.md` is clean (and the core's, with a core
  half).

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
