# Log — F052

## The generated code had to be rebuilt, though not for this change

The plan says no `build_runner` run is needed, and that is right about the
getters — freezed generates nothing for them. It was still needed here: this
worktree's `lib/_gen` predated `F054` and still declared `List<Note> notes`
on `NotesListState`, so nothing compiled until it was regenerated. `_gen/` is
gitignored, so this is per-checkout state rather than anything the change
carries. Worth knowing before reading a first test failure as a bug in the
work.

## Two existing tests reached the list through `GridView`

`_gridPosition` and the end-of-scroll assertion both found the scroll view by
`find.byType(GridView)`, which the sliver swap deletes. Both now go through
`CustomScrollView`, and the helper is `_listPosition` — the list is not a
grid any more, it is a scroll view of grids.

## The nothing-pinned padding is asserted, not eyeballed

The plan asks for the unsectioned path to be checked by eye against the
current build, the padding having moved from `GridView` onto a
`SliverPadding`. It is asserted instead — the first card's top against the
viewport's, in `a list with nothing pinned shows no headers` — which needs no
device and fails on the frame it regresses. The end-of-scroll test already
held the bottom edge to the same number.

## A file outside the plan's list changed

`frontend/doc/architecture/notes-list.md` carried sections under **What this
leaves for later**, which this task makes false. It now describes what
landed — the sliver shape, the if-and-only-if rule for the headers, and the
two index spaces — and the bullet is gone. The boundary naming four files is
about the implementation surface; a document describing the list as unbuilt
is the kind of drift the same pass is supposed to close.
