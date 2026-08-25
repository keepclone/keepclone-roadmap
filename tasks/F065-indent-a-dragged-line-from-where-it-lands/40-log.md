# Log

## Baseline, before the first edit

The done gate on `main`, so a hit is attributable:

```text
fvm dart format .      Formatted 308 files (0 changed)
fvm flutter analyze    No issues found!
fvm flutter test       All tests passed!  (1803)
cairn arch check       no findings
```

Nothing in the tree contradicted its own gate line, so the plan's mechanical
expectations were sound going in.

## A family had to be kept out of the rule, not only out of the slots

The plan gives one rule — the head takes the level of the line below the
whole run — and leaves a dragged family flat by way of the slots it is
offered, which stop between families and so put an unindented head below it.
That holds for every note the app can build itself, and **not** for one where
the first unticked line is nested.

That note is reachable without a fork or a foreign document: tick a parent
(the child sinks with it), then untick the child on its own. The child comes
back unticked and still nested, above every other unticked line, while its
parent stays in the checked section. `unitsFor` then hands a family drag the
units `[[child], [head, its children]]`, and dropping the family into the
first slot puts that nested line immediately below the run — so the rule read
1 off it, and the head came out nested under nothing with its own children at
two levels. `orphansIn` did not catch it: it reads the attributes the nodes
still carry, and the head's pending level is not among them.

So `indentAfterDrop` answers 0 for a unit that carries children, and says
why. It is the Acceptance Criteria's "a dragged family lands at level zero"
and "no line ends up nested under nothing, and none ends up two levels deep"
stated where they can be checked, rather than left to follow from the slot
list. The plan's own risk entry — "worth a test only if the executor finds a
reachable case" — is the case; it is a test.

## A doc comment outside the boundary was corrected, and no code with it

The Boundaries say `line_reorder_drag.dart` needs no change and must not
acquire one, for a reason about geometry: a level is not geometry, and the
measure-once rule is what keeps the gap from flickering. Its class doc opened
with "**A unit is a family, not a line**", which this task makes false for
most drags. The comment was rewritten and nothing else in the file was
touched — no field, no method, no measurement. Keeping a confidently wrong
doc to honour a boundary about behaviour seemed the worse of the two.

## What the six examples cost to write down

`toIndex` counts the units the dragged line is *not* in, so none of the six
examples reads off the note as a position. Each test names the gap it aims at
in a comment beside the index; the assertions are written in the same
two-space notation the description's examples use, so a reader can put the
test and the record side by side without translating either.
