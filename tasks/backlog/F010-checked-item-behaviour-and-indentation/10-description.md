# Checked-item behaviour and indentation

# Abstract

Keep moves checked items and nests one level under a parent

# Context

`F008` shipped the toggle: a note carries `checkboxes` on its document root
and `checked` on each line, no node type was added, and every line keeps its
own rendering. What it deliberately left out is everything about *order* and
*nesting* - a ticked line stays where it is, and there is no way to put one
item under another.

Tested against Keep on 2026-08-21, that is the rest of the checklist:

```yaml
sinking:    a ticked item moves below the unticked ones
nesting:    one level, checkbox items only — a bulleted or ordinary line
            does not indent
gesture:    the drag handle moved sideways, not a key
what moves: the whole leading gutter, handle and box — not the text after
parent:     checking it checks every child; unchecking it unchecks them
child:      a ticked child sinks, and its parent is drawn above it there
            unchecked, while still standing in the unticked list above
hiding:     drops every indentation for good; showing the checkboxes again
            does not bring it back
```

Two of those reach outside this task.

**The gesture is `F009`'s handle.** Nesting is that handle dragged sideways
rather than a key, so this task cannot land before the handle exists. It is
recorded as a dependency now; it was not before.

**Hiding amends a rule `F008` was accepted on.** `F008`'s criterion reads
"Turning the mode off leaves every line exactly as it was", which was true
when there was no nesting to lose. Once there is, hiding drops it and
showing does not restore it - so the earlier rule holds for text and
formatting and stops holding for indentation. Naming it here is the point:
it is a change to a finished task's contract, and the place it would
otherwise be discovered is execution.

Indentation was already argued for beyond parity - that Keep's export
carries it, so `F017` cannot round-trip a list without it. That claim is
still unverified and is one of the open questions below.

# Goal

Finish Keep's checklist behaviour: a ticked item sinks below the unticked
ones, an item nests one level under a parent by dragging its handle
sideways, and checking a parent carries its children with it.

# Acceptance Criteria

- A ticked item sinks below the unticked ones.
- An item nests one level under a parent, and no deeper. Only a line
  carrying a checkbox nests; a bulleted or ordinary line does not.
- Nesting is done by dragging the item's handle sideways. What moves is the
  whole leading gutter - the handle and the box - not the text after them.
- Checking a parent checks every child under it; unchecking a parent
  unchecks every child under it.
- A ticked child sinks, and its parent is drawn above it unchecked while
  that same parent still stands in the unticked list above. The parent is
  one line shown in two places, never two lines.
- Hiding the checkboxes drops every indentation, and showing them again
  does not restore it. **This amends `F008`'s "turning the mode off leaves
  every line exactly as it was"**, which stays true of text and formatting
  and stops being true of indentation.
- Nesting survives closing and reopening the note, and reaches another
  device in the note's ordinary snapshot.

# Evidence

- User test against Keep, 2026-08-21: the sinking, the one level, the
  sideways drag, what the indent moves, the check cascade in both
  directions, the parent shown twice, and the loss of indentation on hide
- `F008`'s `30-plan.md` - the model this builds on, and its boundary
  handing order and nesting here
- ADR-0007

# Open questions

Preparation answers these, which is why `ai_confidence` is 3.

**1. Is there a collapsible "N checked items" header?**

This task has claimed a "collapsible checked section" since it was written,
and the 2026-08-21 test did not cover it. If there is one, preparation has
to say whether the duplicated parent sits inside it or above it, and what
collapsing does to that parent.

**2. Does Keep's export carry the nesting?**

The original argument for indentation was that it does, and that `F017`
cannot round-trip a list without it. Nobody has checked a Takeout archive.
If it does not, indentation is parity only - which does not remove it from
this task, but does remove `F017`'s stake in it.

**3. In what order do the ticked items sit?**

The order they were ticked in, or the order they had before? Not covered by
the test.
