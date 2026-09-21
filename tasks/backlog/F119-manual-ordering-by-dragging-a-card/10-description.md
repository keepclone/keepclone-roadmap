# Order notes by hand: drag a card into a new position

# Abstract

The manual sort has no way to order anything: a card cannot be dragged to a new position.

# Context

Split from `F112` on 2026-09-21. `frontend/`'s `note_reorder_drag` runs over the masonry's own hit-testing: the dragged card is left unpainted, the anchor is captured once, and the drop names its neighbours. The shell holds no rank — `MoveNote(previous, next)` is the whole command, and the order that comes back is the core's.

A shell unit: Dart only, in `mobile/`, against `F110`'s fakes, with no
rule state in Dart (`F100`, "Leading a set of these tasks").

# Goal

With the manual sort chosen, a card dragged to a new place stays there, on this device and the others.

# Acceptance Criteria

- A drag over `MasonryLayout` is widget-tested: the anchor is captured once, the dragged card is not painted in place, the drop sends one `MoveNote` naming the right neighbours, at both ends of a section and across a scroll.
- A refused move puts the card back and says so; a changed range arriving mid-drag does not move the card under the finger.
- No rank string exists in Dart.
- No new message crosses the bridge.
- `cd mobile && fvm flutter analyze` is clean and `cd mobile && fvm flutter test`
  is green with no core library present; `cairn arch check` names nothing
  under `mobile/`.

# Evidence

- `F112`'s `30-plan.md`, the split and the seams it leaves
- `frontend/lib`, the presentation being ported, read-only
- `core/doc/architecture/application-api.md`
