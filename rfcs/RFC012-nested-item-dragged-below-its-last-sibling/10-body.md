# Does a sub-item dragged below the last sub-item of its group stay a sub-item?

# Background

What the person sees today, on the phone and from a screen reader:

```text
tent
    pegs
    poles
rope
```

- Dragging "pegs" straight down into the gap below "poles" drops it
  flat: it lands as a top-level item between "poles" and "rope".
  While the finger holds it, the row is drawn at its sub-item level;
  the flat landing appears on release.
- Move down from a screen reader is not offered on "pegs" at all.
- To put "pegs" last in its group, the person drags "poles" up above
  it, or drops "pegs" flat and then taps Indent.

Why: the core's drag gives a dropped line the level of the unticked
row below its gap, and flat at the end (D11 in
`core/doc/architecture/document.md`; `editor/checklist.rs`, `drag`).
The gap below a group's last sub-item always has a top-level row, or
nothing, below it. The maintainer settled that on 2026-08-25 in F065:
"the bottom of a family is level zero", and "the lifted row shows
nothing of the level it will take". The mobile shell's `gapBelow` in
`drag/checklist_drag.dart` declines the move rather than flatten.

F133 was filed on 2026-09-22 from the reviews of F118, F114 and F120,
not by the maintainer. Its goal is exactly the case F065 settled the
other way, so the task cannot be prepared without reopening one of
the two sentences. The preparer wrote F133's plan for option a and
stopped; the plan holds unchanged if a is chosen.

# Discussion

The one criterion that decides it: which move should cost one gesture
at the bottom of a group, keeping a sub-item in its group (a) or
taking it out (today)? Options b and c buy both, at the price of the
second F065 sentence and a wider change.

- Keep's own gesture is a sideways move of the handle that sets the
  level during the drag; whether a sub-item dragged straight down
  past its last sibling stays a sub-item in Keep is unverified on a
  handset today. F133's plan asks the executor for that by-hand look
  and reports it in the result; it does not block the task.
- Under a, the picture the shell already draws (the row at its own
  level while held) becomes true for this gap. Under today's rule it
  is wrong there, for one round trip after release.
- Under a, a top-level item with sub-items dropped in that gap stays
  top-level, as today; nothing else in F065 changes.
- Option b changes the `Drag` message, so the core's flutter bindings
  are regenerated and the drag's axis lock (decided once per gesture)
  is broken; that is a core message task, not F133.

# Reviews

### user (agent) 2026-10-09

1. What changes for the person:
   - a: "pegs" dragged below "poles" lands where the held row already
     shows it, nested and last under "tent". Nothing moves on release.
     With a screen reader, Move down is now offered on "pegs". Taking a
     sub-item out to top level right after its group becomes a drop and
     an Outdent; a drop between two top-level items still flattens it
     in one gesture. Nothing is announced in any option; the row's
     place is the message.
   - b: the person moves the finger sideways while dragging to pick the
     level, and the held row shows the level it will take.
   - c: the person aims at the upper or lower half of one gap; a miss
     gives the other level.
   - today: the held row shows "pegs" nested, and on release it jumps
     flat. That is the one surprise in this gap, and a removes it.
2. Not under any option. a, b and c change only where a line sits and
   its level, both inside `content_json`; no text is written, and one
   undo puts a drag back (D11). Offline and on a second device the drag
   travels as an ordinary edit. Concurrent moves of one family stay
   whole (D19); a is a new landing for the same placement write, and
   F133's plan names a convergence test for it.
3. a: yes. The held row is drawn at its own level and lands at that
   level, so the screen is right before and after the drop. A drag has
   no failure message in any option, and needs none: a refused move is
   a row that does not move. On the group's last sub-item, Move down
   stays not offered and Outdent is the way out, which a screen reader
   lists beside it.
4. a asks nothing new: one rule, "it lands where it looks". The only
   cost is the reverse move needing Outdent, a control Keep also has.
   c asks for something Keep never asks: aiming at half a row, with
   two results in one gap. b asks nothing Keep does not, but is the
   bigger change. No option does anything behind the person's back;
   today's rule does, in this gap.
5. Keep sets the level with a sideways move during the drag and shows
   it on the held row, which is b. Whether a sub-item dragged straight
   down past its last sibling stays a sub-item in Keep is not checked
   on a handset, and F133's plan asks for that look. a differs from
   Keep in that the level cannot be changed mid-drag, but the sideways
   handle and Indent/Outdent still set it. Against today, a is the
   difference a person would want: what they hold is what they get,
   and keeping an item in its group is the common case for a packing
   or shopping list. a does not fail this perspective where b or c
   passes; b is closer to Keep at a far larger cost, and can come later
   without undoing a.
