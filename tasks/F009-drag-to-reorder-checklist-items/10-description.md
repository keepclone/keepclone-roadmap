# Drag to reorder checklist items

# Abstract

Keep shows a drag handle per checkbox line

# Context

Keep shows a drag handle beside each checkbox line. Reordering rewrites node
order inside the document, so it needs no rank strings and no wire change -
it is one more local edit that syncs as the whole note. It was deferred out
of v1 deliberately: the toggle is the feature, the handle is the polish.

`F008` shipped the toggle and left the gutter half built. The box rides in
the block's `actionTrailingBuilder` slot; the slot beside it, which `F008`
recorded as "where `F009`'s drag handle goes", is hover-gated by a
`MouseRegion` and is therefore invisible on a phone. **So the handle joins
the box in the same slot**, and the two become one leading gutter - the
thing `F010` later indents sideways.

Settled with the user on 2026-08-23:

```yaml
gesture:     the handle, grabbed and dragged; the row itself does not drag
feedback:    the row lifts and follows the finger, and the lines it passes
             move aside, so the gap that opens is the slot it lands in
scope:       a line moves among its own siblings, and takes anything nested
             under it along; nothing here changes nesting
read-only:   the boxes stay, the handles go, the gutter keeps its width
caret:       stays with the line it was in, whatever the move did to paths
reach:       auto-scroll at the note's edges, and Move up / Move down for a
             screen reader, which cannot drag at all
```

**Nesting is `F010`'s, entirely.** Keep's cross-scope rules - a child dragged
past the end of its scope lands at root indentation, a parent folds its
children into the lifted row and unfolds them on drop - were described by the
user in the same session and belong to the task that introduces indentation.
This task moves a line among the siblings it already has.

# Goal

With checkboxes shown, every boxed line carries a drag handle in front of its
box, and can be dragged to a new position among its siblings.

# Acceptance Criteria

- **On a note this device may write, every line that carries a box carries
  a handle**, in the same gutter, ahead of the box. A node with no delta -
  a divider, an image - carries neither.
- **A note this device may not write shows no handles** - one in the trash,
  one frozen by sync - and its boxes still sit in the column an editable
  note's do: the handle's width is reserved.
- **Dragging a handle moves that line among its own siblings**, and takes
  anything nested under it along. No drag changes a line's parent, its
  depth, or its block type.
- **The dragged line lifts and follows the finger**, and the lines it passes
  move aside, so the gap that opens is the slot it will land in.
- **A drag held at the top or bottom edge scrolls the note**, and the target
  follows the note moving under a finger that is not moving.
- **The handle answers a screen reader** with a label and with `Move up` and
  `Move down`, each moving the line one slot and each absent at the end it
  cannot move towards.
- **The caret keeps its line.** Wherever it was before the move, it is in the
  same line at the same offset afterwards - including when that line is the
  one that moved.
- **A drop that would not move the line writes nothing** - no transaction, no
  snapshot.
- **A move is one transaction**, so one undo puts the order back.
- **Nothing new crosses the wire.** The order is node order inside the
  document, so it round-trips through `content_json` like any other edit: no
  rank string, no schema change, no field a blind server could read.

# Evidence

- ADR-0007 - checklists are a view over one content model
- `F008`'s `30-plan.md` and `50-result.md` - the model this builds on, the
  gutter it half built, and the hover-gated slot it reserved for this task
- User decisions, 2026-08-23: the drag feel, the sibling scope, the
  read-only gutter, the caret, and what rides along
- `F010` - the nesting this deliberately leaves alone, and the gesture it
  needs to exist first
