# Let a screen reader move a card in the manual order

# Abstract

Under the manual order, a card can only be moved by a drag. A person
using a screen reader cannot do that. A checklist item's handle already
offers "Move up" and "Move down" as screen reader actions; a card
offers nothing.

# Context

Found while executing `F119` (its `50-result.md`, Follow-up): "A screen
reader has no way to reorder a card (the checklist has move-up/down
actions on its handle; a card has none). Not in F119's criteria."

```yaml
mobile/lib/notes/list/widgets/note_card.dart     the card; no custom
  semantics actions
mobile/lib/notes/list/notes_list_screen.dart     _offersDrag, _move:
  one MoveNote naming the neighbours
frontend/lib/notes/presentation/note_editor/widgets/note_drag_handle.dart:97-111
  the old client's checklist handle actions; its card had none
```

The old client did not have this for cards, so it is new to the
product (v4). What Google Keep offers to TalkBack for reordering was not
checked.

# Goal

A person using a screen reader can move a card up or down in the manual
order.

# Acceptance Criteria

- Under the manual order, a card offers screen reader actions to move
  it one place earlier or later in its section; each sends one
  `MoveNote` naming the neighbours, as a drop does.
- The actions are absent under any other sort and in the trash.
- Widget tests cover both actions and their absence.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F119`'s `50-result.md`, Follow-up
- `frontend/lib/notes/presentation/note_editor/widgets/note_drag_handle.dart:97-111`
