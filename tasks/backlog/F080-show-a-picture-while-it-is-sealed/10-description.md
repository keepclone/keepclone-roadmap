# Show a picture on the note while it is still being sealed

# Abstract

Keep draws a picked picture at once; this draws it when the seal lands

# Context

`F072` attaches a picked picture in three steps - describe the bytes, seal
them through `BlobService`, put the reference on the note - and the editor's
collage draws it only when the third has committed. On a phone that is a few
hundred milliseconds for one picture and several seconds for a multi-picture
pick, during which the editor shows nothing at all in answer to the tap.

Keep does not behave that way: pictures appear in the note the moment they
are chosen, and adding three and closing the note immediately works.

**The reason F072 does not do this** is that the tile's identity is its blob
address, which does not exist until the seal finishes.
`AttachmentGridPlan` and `AttachmentTilePlan` are both built on
`NoteAttachment`, and `ADR-0031`'s exact-height test sits on that geometry,
shared with the card. Drawing an entry that has no address means changing
what the plan takes - and the card must go on taking exactly what it takes
today.

The maintainer named the progress indicator as belonging with this, rather
than as a third task: a tile that appears at once is what makes a progress
indicator meaningful, and a progress indicator is what a slow multi-picture
pick still needs after the tile appears.

# Goal

Make a picked picture appear on the note as soon as it is picked, and say
something useful while several of them are still being sealed.

# Acceptance Criteria

- A picture picked in the editor occupies its tile immediately, at the same
  box it will occupy once sealed.
- The picture does not visibly flicker or blank when the seal completes and
  the tile changes over to the stored blob.
- A pick of several pictures says that work is still outstanding, and stops
  saying it when the last one lands.
- A card in the list draws only what the record holds, and its predicted
  height stays exactly the laid-out height (`ADR-0031`).
- A pending picture that never seals - the app closed, a refusal - leaves no
  tile behind.

# Open Questions

- **What `AttachmentGridPlan` takes** so that an entry with no blob address
  can be planned without loosening what the card passes it.
- **Where the picked bytes live** until the seal lands, and whether the
  session keeps them afterwards so the changeover does not re-decode.
- **What the progress is drawn as** - over the grid, in the bar, or on the
  pending tiles themselves.

# Evidence

- `F072` - the task that introduces the pick, and the preparation session on
  2026-09-11 that decided this is separate
- `F070` - `attachment_grid_plan.dart`, `attachment_tile.dart` and the
  geometry the card shares
- `doc/adr/0031-the-notes-list-computes-its-own-layout.md` - the exactness
  this must not cost
