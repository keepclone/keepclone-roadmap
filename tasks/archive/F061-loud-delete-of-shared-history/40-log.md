# Log

## Baseline, before the first edit

The tree at `main` (19bb2ce), on branch `feat/F061-loud-delete-of-shared-history`.

```text
fvm dart format .              nothing to change (git status clean afterwards)
fvm dart run build_runner build  wrote 94 outputs, tree still clean
fvm flutter analyze            No issues found! (ran in 3.0s)
fvm flutter test               01:06 +1392: All tests passed!

grep liveDependentsByAncestor lib/            nothing
grep -l NoteForkEdge notes/domain notes/data  nothing
grep -c "required int historyDependents"      0
grep forkedFromRecordId lib/notes/presentation/  nothing
grep customSelect|customStatement lib/        nothing
grep watchCopyMarks|copyCause trash/          nothing
grep "dangles, benignly" ADR-0027             line 174, present
cairn adr for trash_confirmations.dart        ADR-0013, ADR-0022, ADR-0033
cairn adr check                               no findings
cairn arch check                               no findings
```

Every line whose expectation is "nothing" already said nothing, and the two
that have to move — the `historyDependents` count and ADR-0027's sentence —
read 0 and present. No line contradicted its own expectation, so the gate is
measuring this change rather than the tree.

## The dialog did not scroll, and the plan assumed it did

The Risks entry on the added paragraph reads *"guard: AlertDialog scrolls
its content; check the longest sentence at the largest text scale the app
supports."* The first half is not true. `AlertDialog` puts its content in a
`Flexible` and scrolls nothing unless it is built with `scrollable: true`;
what is left over is clipped, and a clipped `Text` reports no overflow, so
nothing fails and nothing is visible.

Measured on a 320x480 screen with the longest of the four questions —
empty-trash with several dependents — the paragraph needed 540 logical
pixels and was painted into 184 **at default text scale**, so about two
thirds of it was gone, including every word about what the delete costs. At
2x it was painted into 40.

`_confirm` now passes `scrollable: true`, which is what the guard assumed,
and the claim is a test rather than a note: the longest question is
measured against its own intrinsic height at twice the text size on that
screen, and the Cancel button is checked to still be on it.

The card was measured the same way at 1x, 1.5x, 2x and 3x in a 180x220
tile and overflows at none of them — the `Expanded` preview gives way,
which is what ADR-0031's neighbour rule says the fixed tile buys.

## Two small departures from the plan, both deliberate

**`binds` grew three paths rather than one.** The plan names
`trash_confirmations.dart`; `fork_lineage.dart` and `note_fork_edge.dart`
went in beside it. They are the same category as the entries already there
— `fork_origin.dart`, `note_copy_cause.dart`, `note_copy_mark.dart` are the
domain types of this decision, and these two are the walk over the pointer
§4 is about. A reader opening either of them should be shown ADR-0027, and
the trap alone would not do that.

**`TrashState.historyDependents` is `required` with `const {}` at its one
construction site**, not a freezed `@Default`. The plan says "defaulting
empty", which this is; `@Default` appears nowhere in `frontend/lib`, and
the three fields beside it are all `required` — as is `copyMarks` on
`NotesListState`, the same shape one screen over.
