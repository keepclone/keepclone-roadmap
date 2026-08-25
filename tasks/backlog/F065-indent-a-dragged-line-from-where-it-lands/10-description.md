# Indent a dragged line from where it lands

# Abstract

A drop cannot aim inside a family, and never changes a level.

# Context

`F009` gave a checklist line a drag handle and `F010` gave it one level of
nesting. What they left is a drag that moves **families** and touches
indentation only to repair it: `ChecklistOrder.unitsFor` groups an
unindented line with the run nested under it, `ChecklistView.moveLine`
reorders those units and rewrites their ranks, and the only `indent` a drop
writes is the outdent of a line that landed with nothing above it to belong
to.

Two things follow, and the user hit both in the shipped app:

- **The gaps inside a family are not drop targets.** With `A` carrying a
  child `B`, the pair is one unit, so a third line has nowhere to aim
  between them. Dragging `C` between `A` and `B` cannot be expressed.
- **A line keeps the level it had, wherever it lands.** A nested line
  dragged to the end of the note stays nested and silently adopts whatever
  unindented line now stands above it as its parent - parentage is
  positional, so nothing had to be rewritten for the note to read
  differently than the user aimed for.

Keep does neither. Its rule was recorded during `F009` - *"a child dragged
past the end of its scope lands at root indentation"* - as belonging to the
task that introduced indentation, and `F010` shipped the family model
without it. This is that rule, in both directions: a drop into a nested run
nests, and a drop out of one flattens.

The horizontal gesture is not in question. Dragging the handle sideways
stays the way a line's level is set deliberately; this is about the level a
*vertical* drop implies, which today is "whatever it was".

# Goal

**The position decides the level.** One rule, which every example below
follows:

```yaml
after a drop, the dragged line's indent is:
  1: when the line immediately below it is indented
  0: otherwise - including the end of the unticked run
```

And the slots a drag can aim at widen to match:

```yaml
dragged line carries nothing under it:  every gap in the unticked run,
                                        the gaps inside a family included
dragged line heads a family:            only the gaps between families -
                                        landing inside one would nest two
                                        levels, which the model has no room
                                        for
```

Unchanged: the ticked run is still off limits to a drop, a family still
travels as one run and keeps its children's levels, the caret still keeps
its line, and the move is still one transaction and so one undo.

# Acceptance Criteria

The user's own cases, all in checkbox mode. Every one of them is the rule
above and nothing else.

```yaml
- drag: C, into the gap between A and B
  before: |
    A
      B
    C
  after: |
    A
      C
      B

- drag: B, into the gap below C
  before: |
    A
      B
    C
  after: |
    A
    C
    B

- drag: C, into the gap between A and B
  before: |
    A
    B
      C
      D
  after: |
    A
    C
    B
      D

- drag: C, into the gap between B and D
  before: |
    A
    C
    B
      D
  after: |
    A
    B
      C
      D

- drag: C, into the gap below D
  before: |
    A
    C
    B
      D
  after: |
    A
    B
      D
    C

- drag: C, into the gap below D
  before: |
    A
    B
      C
      D
  after: |
    A
    B
      D
    C
```

Behaviour that has to survive:

- A drop that lands where the line already was, at the level it already
  had, writes nothing.
- A dragged family lands at level zero, takes its children with it, and
  cannot be aimed inside another family.
- A drop still cannot cross into the ticked lines, and a ticked line still
  has no handle.
- No line ends up nested under nothing, and none ends up two levels deep.
- The level and the order survive closing and reopening the note, and reach
  another device in the note's ordinary snapshot - both are attributes
  inside `content_json`, so nothing new crosses the wire.
- `frontend/doc/architecture/editor-screen.md`'s "A checklist line is
  dragged by its handle" describes what ships, including what a drop now
  writes.

# Evidence

- User report against the shipped app, 2026-08-25, with seven worked
  before/after examples - the Acceptance Criteria are those examples
- `F009`'s `10-description.md` - Keep's cross-scope rule, recorded there as
  the indentation task's to own
- `F010` - the family model that shipped instead, and its "no drag changes
  a line's parent or its indentation" contract, which this amends
- `frontend/lib/notes/domain/checklist_order.dart` (`unitsFor`,
  `orphansIn`) and `checklist_view.dart` (`moveLine`) - where the two
  behaviours live
- ADR-0007 - the four attributes, the sink, and why the indent is flat

# Open Questions

1. **The gap between a family's last child and the next unindented line.**
   No example lands there. The rule above reads it as level zero - the run
   below it is not nested - which matches "unless placed at the bottom",
   read as the bottom of *that* run. Confirm against Keep.
2. **Does the lifted row show the level it would take?** A vertical drag
   currently holds its column by design (the axis lock), so a row that
   slides one indent step in when it crosses into a family would be the
   drag's answer moving it, not the finger. Showing it makes the auto-indent
   visible before the drop; hiding it keeps the axis lock literal.
   Recommendation: show it.
3. **Does the gap open inside the family, or below it?** With per-line
   slots the preview can open a gap between a parent and its child, which
   is the honest picture of where the line would land, and something the
   note has never drawn before.
4. **Is the widened slot set worth offering when nothing can be nested?**
   A note with no indentation at all has one line per family already, so
   nothing changes for it; the question is only whether the finer aim
   should be gated on the note having any nesting.
