# Log

## The checkout, before the work

`fvm flutter analyze` reported 13 errors in a clean tree: this worktree's
gitignored `lib/_gen` predates `F014`'s `colour` field. `build_runner` first,
and the run itself printed `These options have been removed and were ignored:
--delete-conflicting-outputs` — the flag three files still name is gone from
the installed build_runner.

## Corrections to the plan

**The done gate's copy grep cannot pass, and could not before this task.**
`grep -rn "copy" frontend/lib/notes/presentation/notes_list/` was written to
return nothing; it matches `copyWith`, the `note_copy_notice` import and the
"Open copy" action on the conflict-copy notice, all of which predate the
task. What it meant is now an assertion instead: the widget test opens the
overflow, counts two entries and checks nothing there says Copy or
Duplicate.

**Nothing has to leave multi-select after an archive or a delete.** The prune
in `_emitVisibleNotes` takes the acted-on notes out of the selection as they
leave the view, and a selection pruned to empty is not a selection. Pinning
deliberately keeps it: the notes are still on screen, under the pinned
header, and the bar's control has become its opposite.

**The clear in `_switchTo` cannot be reached from the UI.** The selection bar
replaces the app bar, so there is no menu button, and the edge drag is off
while selecting — a view cannot be switched with a selection on. The clear
stays as defence, and what is tested is the unreachability, since that is the
property the user has.

**`LabelsScreen` shows "Label N notes" only for an account with no labels.**
Its app bar is a filter field exactly when there is something to filter
(`F051`), so the count the plan asked for is rarely on screen. Left as it is
— that shape was settled — but the count is not the reassurance it reads as
in the plan.

## Dead ends

- A first pass gave `NoteCard` a private `_card(...)` helper method to keep
  `build` short. `frontend/CLAUDE.md` rules that out ("small private `Widget`
  classes, not private methods returning a `Widget`"); the tree is inline
  again and the ordinary app bar became `_ListAppBar` instead, which is what
  made the swap one line.
- Two widget tests read `watchTrash().first` and `watchNotes(...).first`.
  Awaiting a drift stream in a widget test deadlocks against the fake clock —
  written down in `frontend/CLAUDE.md` and in `doc/architecture/testing.md` —
  and the deadlock did not fail those two tests: it leaked the guard and took
  19 tests in the file down with it, including ones this task never touched.
  Both now read through `getNote`.
- The merge case in `labels_screen_test.dart` first created "work" and
  "Work" to get two ids for one label. `LabelService.create` compares names
  case-insensitively (`T011`), so the second returns null; two distinct names
  merged after the fact is the setup that works.

## What was checked rather than assumed

The selection border is `Card.shape` with a `BorderSide`, on the claim that a
`Material` paints its shape's border inside the box it was given. Measured: a
selected card is exactly as tall as an unselected one, and a selected card
laid out in its predicted box does not overflow. The `Positioned.fill`
fallback the plan holds in reserve was not needed, and `NoteCardGeometry` is
untouched.
