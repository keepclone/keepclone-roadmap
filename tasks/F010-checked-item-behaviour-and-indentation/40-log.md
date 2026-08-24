# Log

## Baseline, before the first edit

Cut from `main` at `442ac00`. The plan's mechanical gate lines, run on the
untouched tree:

```text
fvm dart format .            Formatted 292 files (0 changed)
fvm flutter analyze          No issues found!
fvm flutter test             +1533: All tests passed
grep -rn TodoListBlockKeys frontend/lib/    (nothing)
grep -rn dimCheckedLines   frontend/lib/    4 hits: the wrapper, its call
                                            site, and two doc references
```

So every hit that follows is this branch's.

## What the plan said, and what turned out to be true instead

**The trap the plan named `rankBetween` refuses a pair in the wrong order
does not exist.** `rankBetween` refuses a bound ending in the alphabet's
lowest character and nothing else; handed two bounds the wrong way round it
answers a string that is not between them and says nothing. The fact is
worth the trap and the consequence is the plan's, so it is recorded under
its true claim — *The rank after a line is not the rank of the line after
it* — in `editor-screen.md`.

**A re-sort cannot be written as a chain of `moveNode` calls.**
`Transaction.add` reads every incoming path in the document as it stood
before the transaction and forwards it through the operations already in it,
so a position that only exists *after* those operations has no expression in
that space at all — worked through on paper for a two-move example, and the
second insertion's path came out as −1. `ChecklistView._sortInto` therefore
deletes through the ordinary door and adds the insertions untransformed, in
the list it walks alongside the transaction. That is a fact about the
package rather than about this task, so it is in `editor-screen.md` beside
the `moveNode` trap it belongs with.

**The plan's unit rule needed one sentence it did not have.** "The targets a
drop can resolve to are the slots between the unticked groups" is right for
an unindented line, and for a *nested* one it would forbid the only move
that line has: a nested line dragged out of a family leaves the lines around
it, so those become units of their own and it can be dropped between two
children of one parent. `ChecklistOrder.unitsFor` splits at the dragged line
for exactly that reason. Without it, dragging one child a few pixels would
jump it above its parent, which is not a gesture anybody would aim.

**A line nested under another node is not part of the note's order.** The
plan says "nothing nests", and nothing does under the checkbox mode — but a
document can still hold a tree (`Tab` on a desktop keyboard, an imported
note), the shipped `moveLine` handled one, and `F009`'s tests pin it. Rank
and level are about the root's children alone, so a nested line keeps
`F009`'s move among its own siblings and is ticked where it stands. The same
branch is what keeps `moveLine` outside the checkbox mode behaving as it did.

## What was left where it was, and why

**`note_editor_style_test.dart` gained nothing.** The plan gives it the
indent inset and which lines the drawn rows appear above. The file's own
contract is that none of it needs a widget tree — both `noteEditorStyle` and
`noteBlockComponentBuilders` take a `ThemeData` for that reason — and the
wrapper cannot be called without a `BuildContext`. The inset went to
`note_editor_screen_test.dart`, on a real screen; which rows appear above
which line is arithmetic and is in `checklist_order_test.dart`.

**The builders do not take the `CheckedSection`.** Nothing a block builds
needs the fold or the section: the gutter reads the tick off its own node,
and everything else the section decides is drawn by the wrapper. Passing it
in would have been a parameter with no reader.

**The dim on a lifted line is kept although nothing can reach it.** A ticked
line has no handle now, so no dimmed line can be lifted. It is one read of a
node the line already makes, and the trap it belongs to says as much.

## Two behaviours nobody has ruled on

Both are corners the criteria do not cover, and both are left as the model
answers them rather than special-cased:

- **Pressing return on a ticked line** puts a new unticked line inside the
  ticked run, and the document is out of its sorted order until the next
  command sorts it. Normalising it would need a `DocumentRule`, which the
  plan rejects for costing every tick two undo steps.
- **Unticking one child of a ticked parent** brings the child back nested
  under a parent that is still in the checked section, so it reads inset
  with nothing above it. Positional parentage says its parent is that line,
  and it is; the repair only fires when there is no parent at all.
