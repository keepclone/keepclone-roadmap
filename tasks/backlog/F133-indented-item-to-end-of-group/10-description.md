# Let an indented checklist item be moved to the end of its group

# Abstract

In a checklist, an indented item cannot be dragged, or moved down from a
screen reader, to after the last item indented under the same parent:
dropped there, it comes out unindented. With "tent" holding "pegs" and
"poles", putting "pegs" last means dragging "poles" up above it instead.

# Context

```yaml
the person:
  has "tent" with "pegs" and "poles" under it, and wants "pegs" last.
  Dragging it below "poles" drops it flat, as a new top-level item;
  Move down from a screen reader is not offered on "pegs". What works
  is dragging "poles" up above "pegs", or dropping "pegs" flat and
  then indenting it.
why:
  keepclone-document's drag (editor/checklist.rs, drag; the table in
  core/doc/architecture/document.md, D11): "the line takes the level
  of the unticked row below the gap, flat at the end". The gap after
  a family's last nested row has a flat row, or nothing, below it, so
  a drop there is flat. gapBelow in
  mobile/lib/notes/editor/drag/checklist_drag.dart declines that move
  rather than flattening.
```

The rule came from the old client (`F065`, "the position decides the
level"; the maintainer settled there on 2026-08-25 that "the bottom of
a family is level zero"). A sideways drag of the handle then set the
level on purpose. `mobile/` has the sideways step too, and drop then
indent already reaches the goal in two gestures: `Indent` places a
line after the lines already under the item above, so it lands last.

Keep takes the level from a sideways drag of the same handle; whether
a sub-item dragged straight down past its group's last sub-item stays
a sub-item is unverified on a handset.

Decided (default, open to veto in `30-plan.md`):

- **One landing per gap; the gap below a family's last nested row
  keeps the dragged line's own level.** A nested line dropped there
  stays nested, last in that family; a flat line, with its family,
  lands flat, as today. Every other gap keeps the current rule. The
  `Drag { line, gap }` message does not change.
- **`Move down` follows the core.** It is offered on a nested row
  whose next sibling is its family's last, and puts it after that
  sibling, still nested. On the family's last nested row it stays not
  offered; `Outdent` is the move out.

# Open questions

- This reverses one of `F065`'s settled cases: `A`, `B` with `C` and
  `D` under it, `C` dragged below `D` lands under `B` after `D`, no
  longer flat. Taking a nested row out flat at a family's bottom then
  needs a drop and an `Outdent`. The alternative that keeps both in
  one gesture (a level chosen sideways during a vertical drag) breaks
  the drag's axis lock and changes a core message. Waiting on the
  lead; the plan is written for the default.

# Goal

A nested item can be put last among its siblings in one gesture, from
a finger and from a screen reader.

# Acceptance Criteria

- A nested item dragged into the gap below its family's last nested
  row lands nested, last in that family.
- A nested item dragged into the gap below another family's last
  nested row lands nested, last in that family.
- A flat item, with its family, dragged into that gap still lands
  flat; every other gap lands as before.
- `Move down` is offered on a nested item that is not its family's
  last, and moves it past its next sibling while staying nested, the
  last place included. On the last it is not offered.
- The core's rule, its doc table and D11, and a core test say which
  landing each gap gives; the shell draws only what the core answers.
- `cd core && cargo test` and `cargo clippy --all-targets -- -D warnings`
  are clean; `cd mobile && fvm flutter analyze` and `fvm flutter test`
  are clean.

# Evidence

- `F114`'s review — the finding
- `core/crates/keepclone-document/src/editor/checklist.rs` — `drag`, the
  level rule
- `core/doc/architecture/document.md` — the drag's table, and D11
- `mobile/lib/notes/editor/drag/checklist_drag.dart` — `gapBelow`
- `F065` — where the rule came from, and its six settled cases
