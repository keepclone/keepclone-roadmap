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
  Move down from a screen reader is not offered at all. What works is
  dragging "poles" up above "pegs".
why:
  keepclone-document's drag (editor/checklist.rs, drag; the table in
  core/doc/architecture/document.md): "the line takes the level of
  the unticked row below the gap, flat at the end". The gap after a
  family's last child has a flat row, or nothing, below it, so a drop
  there is flat. The shell draws only the gaps the core answers, and
  gapBelow in mobile/lib/notes/editor/drag/checklist_drag.dart
  declines that move rather than flattening.
```

The rule came from the old client (`F065`, "the position decides the
level"), where a sideways drag of the handle then set the level on
purpose. `mobile/` has the sideways step too, so dropping flat and
indenting may already reach the goal in two gestures — where the
indented line lands among its new siblings is the thing to check.

Keep takes the level from a sideways drag of the same handle; whether
it offers both levels in the gap after a family within one gesture is
unverified and wants a look on a handset.

Open:

- a second, nested landing for the gap after a family's last child
  (the core decides from a level the shell sends), or keeping one
  landing per gap and making drop-then-indent land last;
- whether `Move down` should then offer the move.

# Goal

A nested item can be put last among its siblings in one gesture, from
a finger and from a screen reader.

# Acceptance Criteria

- A drag of a nested item to below its last sibling can land nested,
  last in its family.
- `Move down` on a nested item that is not last moves it past its last
  sibling while staying nested.
- The core's rule, its doc table and a core test say which landing a
  gap offers; the shell draws only what the core answers.
- `cd core && cargo test` and `cargo clippy --all-targets -- -D warnings`
  are clean; `cd mobile && fvm flutter analyze` and `fvm flutter test`
  are clean.

# Evidence

- `F114`'s review — the finding
- `core/crates/keepclone-document/src/editor/checklist.rs` — `drag`, the
  level rule
- `core/doc/architecture/document.md` — the drag's table
- `mobile/lib/notes/editor/drag/checklist_drag.dart` — `gapBelow`
- `F065` — where the rule came from
