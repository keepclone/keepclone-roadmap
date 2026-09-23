# Order notes by hand: drag a card into a new position

# Abstract

The manual sort has no way to order anything: a card cannot be dragged to a new position.

# Context

Split from `F112` on 2026-09-21. `frontend/` (`F026`) drags a card over
the masonry's own hit-testing. A long press selects the card, and moving
past the touch slop turns the press into a drag that ends the selection.
A copy of the card floats on the overlay while its slot stays empty. The
other cards in its section slide aside. The drop is kept inside the
card's own section, and it names the card's neighbours. Keep has the
same shape: long-press, the card lifts, the others make room, and the
drop reorders, under its one order, with pinned and unpinned apart.

The core already has the command: `MoveNote { note_id,
previous_note_id, next_note_id }` names the neighbours by id, and the
core computes the rank between them (ADR-0015). `core_notes.dart`'s
`moveNote` already sends it, and `ViewSort.manual` answers pinned-first,
then rank. **The rank is not checked against its bounds**: neighbours
whose ranks are out of order give a rank that is not between them, and
nothing refuses it. So the neighbours a drop names must come from the
card's own section, with `null` at that section's ends — never a card
from across the pinned boundary.

A shell unit: Dart only, in `mobile/`, against `F110`'s fakes, with no
rule state in Dart (`F100`, "Leading a set of these tasks"). The drag
should feel like the checklist's once `F132` has landed (flat, solid,
an animated gap). The two share no code.

# Goal

With the manual sort chosen, a card dragged to a new place stays there, on this device and the others.

# Acceptance Criteria

1. In the Notes view under the manual sort, a long press followed by a
   move lifts the card. Its slot draws nothing, the other cards in its
   section slide aside, and the drop sends exactly one `MoveNote`. The
   neighbours it names come from that section, with `null` at the
   section's ends. Widget-tested at the head and the tail of both
   sections, and after an edge auto-scroll.
2. A drop back onto the card's own slot sends nothing. A drag never
   crosses the pinned boundary: over the other section, it aims at the
   nearest slot in its own section, and no pinned state is written.
3. Under any other sort, and in the archive or a label view, a long
   press selects and nothing drags.
4. The drag ends the selection. A long press without a move still
   selects.
5. A dropped card stays where it was let go until the core's answer is
   drawn. A refused move puts it back and says so in one sentence. A
   changed range raised mid-drag moves no card under the finger and is
   drawn after the drop.
6. No rank exists in Dart and no new message crosses the bridge.
7. `cd mobile && fvm flutter analyze` is clean and
   `cd mobile && fvm flutter test` is green with no core library present.

# Evidence

- `F112`'s `50-result.md`: `insertionIndexAt` was left out of the port for `F119`
- `F118`'s `50-result.md` and `mobile/doc/architecture/notes-list.md`,
  "A card's long press is one recognizer"
- `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart`,
  `layout/note_reorder_drag.dart`, `widgets/settling_card.dart`, read-only
- `core/crates/keepclone-core/src/application/messages.rs` (`MoveNote`),
  `core/doc/architecture/application-api.md` (the manual order)
