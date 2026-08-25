# Plan

# Analysis

Three things decide what a drop does today, and only the first two change.

```yaml
frontend/lib/notes/domain/checklist_order.dart:
  unitsFor(line):   builds the slots, out of the unticked run. An
                    unindented line and the run nested under it are one
                    unit; the dragged line always starts its own, and a
                    nested dragged line closes it so the line after it
                    cannot ride along. Result: the gaps inside a family
                    exist only while a member of that family is dragged,
                    and then only below it - the lines above have already
                    grouped.
  orphansIn(reading): the lines nested under nothing, in a given reading
                    order. The only indentation repair a move has.

frontend/lib/notes/domain/checklist_view.dart:
  moveLine(line, toIndex):
                    rebuilds the units, splices the dragged one into
                    `placed`, mints the ranks that are owed, re-ranks the
                    moved run, outdents whatever `orphansIn(placed)` finds,
                    and re-sorts the document - one transaction.
                    `toIndex == from` returns before any of it.

frontend/lib/notes/presentation/note_editor/line_reorder_{controller,drag}.dart:
                    geometry only. The controller asks
                    `ChecklistView.dragUnitsFor` once, at the grab,
                    measures a height per unit and turns the pointer into
                    a slot index; the value object turns that into which
                    line is drawn where. Neither knows what a unit is, so
                    both follow a widened slot list unchanged.
```

The existing checklist_view test *a nested line moves between two under the
same parent* asserts the behaviour this task reverses: it drags a nested
line past its last sibling and requires it to stay nested. That is the
user's second example, and its expectation flips.

# Implementation Strategy

**The slots widen in the domain, and the drop writes one more attribute.**
Nothing in the presentation layer learns about levels: it already asks for
a list of units and a slot index, and both keep their meaning.

```yaml
1. unitsFor: a line that heads no family in the unticked run aims at every
   gap, so every line becomes a unit of one. A line that heads one aims at
   the gaps between families, so the families group as they do now - the
   dragged one included, which is what carries its children along.
   "Heads a family" is read in the *unticked* run and not in `canonical`:
   the drag lives there, and a parent whose only child is ticked has no
   family in it.
2. indentAfterDrop(reading, unit): the rule, as a static beside
   `orphansIn` - the line after `unit`'s last line in `reading`, indented
   or not, and 0 when there is none. Pure arithmetic over a list of lines,
   which is what the whole file is.
3. moveLine: write that level on the dragged head in the same transaction,
   between the re-rank and the orphan repair.
```

Rejected on the way:

- **Deciding the level in `LineReorderDrag` and passing it to `moveLine`.**
  The drop would then carry two answers that can disagree, and the level
  would be untestable without a widget. The slot index already says
  everything the rule needs.
- **Dropping `orphansIn` now that the rule cannot produce an orphan.** It
  is also the repair for a document that arrived holding one, and it stays
  *after* the rule so it has the last word on a note that is already
  broken.
- **Making the level part of `_rerank`.** Ranks are order and `indent` is
  not; `F060` owns what happens to ranks and this task must not touch it.
- **Gating the finer aim on the note having any nesting.** A note with no
  indentation has one line per family already, so the two are the same
  list.

# Files to Modify

```yaml
frontend/lib/notes/domain/checklist_order.dart:
  unitsFor          the widened slots, and its doc comment - it currently
                    explains the closed-unit rule that goes away
  indentAfterDrop   new; the rule
frontend/lib/notes/domain/checklist_view.dart:
  moveLine          writes the level, and says so in its doc comment
frontend/test/notes/checklist_order_test.dart:
  'the units a drag moves among'   the widened slots, both branches
  new group                        the rule, over a list of lines
frontend/test/notes/checklist_view_test.dart:
  'what moving a group does'       the six examples, and the no-op drop
frontend/test/notes/note_line_reorder_test.dart:
  one end-to-end drag that nests a line by dropping it into a family
frontend/doc/architecture/editor-screen.md:
  'A checklist line is dragged by its handle' - what a unit is now, what a
  drop writes, and that the lifted row does not preview the level
```

# Task Checklist

1. Run the done gate before the first edit, so its lines have a baseline.
2. `ChecklistOrder.unitsFor`: a line heading no family in the unticked run
   makes every line a unit of one; otherwise families group. Rewrite the
   doc comment to say which of the two a drag gets and why.
3. `ChecklistOrder.indentAfterDrop`: the level the rule gives a run that
   now stands in a reading order.
4. `ChecklistView.moveLine`: write that level on the dragged head, in the
   transaction the move already is, before the orphan repair.
5. Tests, as claims:
   - a childless line aims at the gaps inside another family; a nested one
     does too; a family head does not
   - the six examples in `10-description.md`, each as one move
   - a drop back into its own slot writes no transaction, and leaves a
     level the sideways drag put there alone
   - a family lands flat, keeps its children and their levels, and no line
     comes out two levels deep
   - a drop still cannot cross into the ticked lines
   - one drag on the real widget nests a line it was dropped into a family
6. `editor-screen.md`: the three paragraphs named above.
7. Run the done gate.

# Boundaries

```yaml
must_not_touch:
  the sideways drag:
    LineReorderDrag.sidewaysAt / indentAfter, ChecklistView.setIndent,
    ChecklistOrder.canIndent / canOutdent, NoteLineGutter.indentStep.
    That gesture is how a level is set without moving, and it is not what
    the user reported. `canIndent` in particular must not gate a drop: it
    is asked about the note as it stands, and a drop is about the note it
    would leave.
  the preview:
    the lifted row keeps the column it was grabbed in, and no gap, shadow
    or transform tells the reader what level the drop will write. Settled
    with the user; the axis lock stays literal.
  the ticked run:
    sorted / sortedIf / groupOf / drawnParentFor / headsTheCheckedSection,
    and the rule that a ticked line has no handle. A drop still stops at
    the boundary.
  the ranks:
    rankBetween, _rerank and _mintRanks keep their behaviour. Rank growth
    is `F060`'s.
  the geometry:
    line_reorder_controller.dart and line_reorder_drag.dart need no
    change and must not acquire one - a level is not geometry, and their
    measure-once rule is what keeps the gap from flickering.
  the wire:
    no new attribute, no schema change, no migration. `indent` already
    rides inside `content_json` (ADR-0001, ADR-0007).
  ADR-0007:
    still holds - a flat indent, positional parentage, one level. This
    task changes when the attribute is written, not what it means.
  checkboxes off:
    ChecklistView._moveAmongSiblings is the drag of a note with no order
    to it, and stays as it is.
scope:
  one level of nesting remains the maximum, everywhere, including any
  document that arrives holding more.
```

# Definition of done

```sh
cd frontend && fvm dart format .            # nothing left to reformat
cd frontend && fvm flutter analyze          # no issues
cd frontend && fvm flutter test             # all green
cairn arch check                            # no new slice crossing

# the rule exists, and is named the same thing in all three places
grep -n "indentAfterDrop" \
  frontend/lib/notes/domain/checklist_order.dart \
  frontend/lib/notes/domain/checklist_view.dart \
  frontend/test/notes/checklist_order_test.dart

# the drag section says what a drop writes now
grep -n "indentAfterDrop\|the level a drop" \
  frontend/doc/architecture/editor-screen.md

# and it no longer claims the old contract
grep -n "one nested line be dropped between two others" \
  frontend/doc/architecture/editor-screen.md   # returns nothing
```

By hand, on a connected device, once the gate is green: the first and the
last of the six examples, dragged with a finger. Not part of the gate -
`frontend/tool/golden_path_check.py` does not cover the editor's drag - but
the drag feel is the one thing a widget test cannot report.

# Risks

```yaml
- risk: a widened slot list makes a drag of a childless line as fine as the
        note is long, so more units sit outside the viewport unmeasured.
  shows: the gap lands one slot off after an auto-scroll, or does not open
         at all far from the grab.
  note:  `_centresFrom` already ends its run at the first unmeasured unit
         and `targetAt` already places an unmeasured one by its index; both
         stay as they are.
- risk: the orphan repair reads the nodes' current attributes, not the
        level this task is about to write into the same transaction.
  shows: a document that already holds a leading indented line comes out
         flat where the rule said 1.
  note:  intended - the repair runs last and wins. Worth a test only if
         the executor finds a reachable case.
- risk: an existing test asserts the behaviour being reversed.
  shows: 'a nested line moves between two under the same parent' fails.
  note:  rewrite it to the new contract; do not delete it.
- risk: writing an attribute on a node the same transaction deletes and
        re-inserts.
  shows: the level, or a rank, missing after the move.
  note:  the shipped code already does exactly this for ranks and for the
         orphan outdent, so the order is proven; keep the new write in the
         same place in the sequence.
```
