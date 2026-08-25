# Checked-item behaviour and indentation

# Abstract

Keep moves checked items and nests one level under a parent

# Context

`F008` shipped the toggle: a note carries `checkboxes` on its document root
and `checked` on each line, no node type was added, and every line keeps its
own rendering. `F009` shipped the handle: a line is dragged by a grip in its
gutter, vertically, among its own siblings. What both deliberately left out
is *order* and *nesting* - a ticked line stays where it is, and there is no
way to put one item under another.

Tested against Keep on 2026-08-21, that is the rest of the checklist:

```yaml
sinking:    a ticked item moves below the unticked ones
nesting:    one level, checkbox items only - a bulleted or ordinary line
            does not indent
gesture:    the drag handle moved sideways, not a key
what moves: the whole leading gutter, handle and box - not the text after
parent:     checking it checks every child; unchecking it unchecks them
child:      a ticked child sinks, and its parent is drawn above it there
            unchecked, while still standing in the unticked list above
hiding:     drops every indentation for good; showing the checkboxes again
            does not bring it back
```

Settled with the user on 2026-08-24, closing the three questions this task
carried:

```yaml
checked section: there is a collapsible "N checked items" header, and it is
                 in this task. The duplicated parent sits inside the
                 section, under the header, and collapsing takes it with the
                 lines it heads
ticked order:    the ticked lines keep the note's own line order among
                 themselves, and un-ticking a line returns it to the exact
                 place it held before it was ticked
hiding:          drops the indentation and the tick, and leaves every line
                 where the sinking put it - the order the reader last saw is
                 the order they keep
takeout:         `listContent` is flat. Indentation is in this task on
                 parity grounds alone, and `F017` has no stake in it
drag:            a ticked line has no handle - its place is the tick order's
                 to decide. An unticked line's drag stops at the boundary
```

## What the answers force

Three of the four are behaviour; together they decide the model, and the
decision is not free. Checked against the editor on 2026-08-24:

- **The view order has to be the document order.** AppFlowy's caret
  hit-test binary-searches the root's children on the assumption that their
  rects rise with document order (`selection/shared.dart`), and the
  selection service is not something an embedder can replace - ADR-0006
  keeps the editor. So sinking is a real move of nodes, not a rendering
  order over an unchanged document.
- **Nesting cannot be node depth.** A ticked child leaves its parent and
  lands among the checked lines, so it cannot be that parent's child in the
  tree. It becomes a flat `indent` attribute on a line that is always a
  child of the root - which is Keep's own model, and which also removes the
  gap that a heading and a quote cannot hold children at all.
- **The note needs a canonical order of its own.** "Its original position"
  has to survive the move, so each line carries an order rank, and the
  document is kept sorted by *unticked before ticked, then by rank*.
  `rankBetween` (`core/util/rank_between.dart`) already orders the notes
  list and orders lines here too.

None of it reaches the wire: `indent` and the rank are attributes inside
`content_json`, like `checkboxes` and `checked` before them (ADR-0001,
ADR-0011).

**Hiding amends a rule `F008` was accepted on.** `F008`'s criterion reads
"Turning the mode off leaves every line exactly as it was", which was true
when there was no nesting and no order to lose. Once there is, hiding drops
both and showing does not restore them - so the earlier rule holds for text
and formatting and stops holding for indentation and order. Naming it here
is the point: it is a change to a finished task's contract, and the place it
would otherwise be discovered is execution.

**It amends `F009`'s contract too.** A drag moved "a line among its own
siblings, taking anything nested under it along", which the tree gave for
free. With a flat indent a parent and its children are a *run* of siblings,
so the same sentence now costs arithmetic; and a ticked line, which had a
handle, no longer has one.

# Goal

Finish Keep's checklist behaviour: a ticked item sinks into a collapsible
checked section below the unticked ones, an item nests one level under a
parent by dragging its handle sideways, and checking a parent carries its
children with it.

# Acceptance Criteria

**Nesting**

- An item nests one level under a parent, and no deeper. A line with
  children cannot itself be indented, and the note's first line cannot.
- Nesting is done by dragging the item's handle sideways. What moves is the
  whole leading gutter - the handle and the box - and the text after them,
  as one row.
- The first movement of a drag decides whether it is a vertical drag or a
  horizontal one, and that choice holds for the rest of the gesture.
- Nesting exists only while the boxes are showing. Hiding them drops every
  indentation, and showing them again does not restore it. **This amends
  `F008`'s "turning the mode off leaves every line exactly as it was"**,
  which stays true of text and formatting.

**The checked section**

- A ticked item sinks below every unticked one. The ticked lines keep the
  note's own line order among themselves.
- Un-ticking a line puts it back in the exact place it held before it was
  ticked, among the unticked lines.
- A header stands above the ticked lines reading `N checked items` - `1
  checked item` for one - and collapsing it hides every ticked line and
  every duplicated parent. The header is absent while nothing is ticked.
- The collapsed state is the screen's and is not written to the note: it
  does not sync, it is not undoable, and reopening the note shows the
  section expanded.
- Checking a parent checks every child under it; unchecking a parent
  unchecks every child under it, wherever those children currently sit.
- A ticked child sinks, and its parent is drawn above it inside the section,
  unchecked, while that same parent still stands in the unticked list above.
  The parent is one line shown in two places, never two lines: the drawn one
  carries no handle, answers no tap, and is not part of the document.
- A ticked line carries no drag handle, and keeps its width so its box does
  not move. An unticked line's drag cannot cross into the ticked lines.

**Across the whole of it**

- Each of ticking, un-ticking, indenting, outdenting and dragging is one
  transaction, so one undo takes all of it back - the move included.
- An action that would change nothing writes nothing: no transaction, no
  snapshot.
- The indentation and the order survive closing and reopening the note, and
  reach another device in the note's ordinary snapshot. Nothing new crosses
  the wire: both are attributes inside `content_json`.
- Hiding the boxes leaves every line where the sinking put it.

# Evidence

- User test against Keep, 2026-08-21: the sinking, the one level, the
  sideways drag, what the indent moves, the check cascade in both
  directions, the parent shown twice, and the loss of indentation on hide
- User decisions, 2026-08-24: the checked-items header and where the
  duplicated parent sits in it, the ticked order and the un-tick return, what
  hiding does to the order, that a ticked line does not drag, and that a
  Takeout archive's `listContent` is flat
- `F008`'s `30-plan.md` - the model this builds on, and its boundary handing
  order and nesting here
- `F009`'s `50-result.md` - the drag this extends, and the axis lock and
  cross-scope rules it recorded as this task's
- ADR-0006, ADR-0007
