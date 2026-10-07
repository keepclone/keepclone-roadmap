# B097 log

## Assumptions, checked at ae5d984f

- `TrashView`'s only `NoteCard` is in `_TrashMasonryState.build`: held.
  `grep -rn "NoteCard(" mobile/lib` finds it at `trash_view.dart:221`
  and the other two in `masonry_section.dart`.
- `NoteCard` takes `onLongPressStart` and hangs it on its one
  `GestureDetector`: held (`note_card.dart:198`, `306-310`).

## Under a lead

The lead of v2.1 took over the status changes (no `roady task start`
or `roady task review` here) and the commit, which the lead made with
the maintainer's permission passed on. The two veto rows of
`30-plan.md` are the lead's decision of 2026-10-07: a long press does
nothing, claimed through the card's existing `onLongPressStart`.

## Red first

The new test "a long press held still and released opens nothing and
sends nothing" failed on the base before the change:
`Expected: no matching candidates / Actual: Found 1 widget with type
"NoteEditorScreen"`.
