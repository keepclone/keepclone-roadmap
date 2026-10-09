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
taking it out (today)? Option b and c buy both, at the price of the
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
