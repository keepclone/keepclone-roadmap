# F133 — plan

## Waiting on the lead (signal)

One question is not defaulted, because the default reverses a case the
maintainer settled in `F065` (2026-08-25, "the bottom of a family is
level zero"; D11 in `core/doc/architecture/document.md`, `# maintainer`).
The plan below is written for the recommended answer, so nothing in it
changes if the lead or the maintainer confirms it.

```yaml
question: >-
  In the gap below a family's last nested row, which level does a
  dragged nested line take?
A (recommended): >-
  Its own. A nested line stays nested, last in the family above the
  gap; a flat line stays flat. One landing per gap, no message change.
  Cost: F065's case "A / B (C, D); C dragged below D lands flat" now
  lands nested, after D; taking a nested row out flat at a family's
  bottom becomes a drop and an Outdent (today putting it last is a
  drop and an Indent).
B: >-
  Both, chosen sideways during the vertical drag (as Keep may do).
  Keeps every F065 case in one gesture. Breaks the axis lock (V8,
  decided once per gesture) and F065's "the lifted row shows nothing
  of the level it will take"; Drag gains a level, so the bindings are
  regenerated and every shell aims a second dimension.
C: >-
  Two stacked drop targets in that one gap, upper nested, lower flat.
  Vertical only, but the gap count or the message changes, the hand
  previews a level, and the targets are half a row high.
why A: >-
  The task's Goal asks for exactly the case F065 settled the other way,
  so some reversal is the point of the task; A reverses only that, and
  the shell already draws a dropped row at its own level until the
  answer comes, so A also makes that picture right.
```

## Open to veto

| # | Question | Default | Why |
| --- | --- | --- | --- |
| 1 | Does the own-level rule hold for any family's bottom gap, or only the dragged row's own family? | Any family's | One rule a reader can state; "only your own family" makes the same gap land differently by where the row came from |
| 2 | The gap at the very end of the note when the last row is nested | Same rule: a nested line stays nested, last in the last family | It is the same gap shape; F065's reversed case is exactly this one |
| 3 | A flat line with no family dropped at a family's bottom gap | Flat, as today | Own level; Indent then nests it last in one more gesture |
| 4 | Where a nested landing at a family's bottom goes in the data | Under the line the row above the gap is placed under, right after that row | Mirrors the existing nested landing ("under the line the row below is placed under, right before it"); the data may nest deeper than the view |
| 5 | `Move down` on a family's last nested row | Still not offered | `Outdent` already puts it flat right after its family; one control per move |
| 6 | The playground's drop preview (`core/playground/www/app.js`, `gapAt`) | Updated to the new rule in this task | It mirrors the core's level rule in JS; left alone it previews the old level |
| 7 | Keep's own behaviour in this gap | Not blocking; a by-hand look on a handset, reported in the result | No handset with Keep in reach of preparation; a different Keep answer goes back to the lead, it does not change the plan on its own |
| 8 | The drop's picture on mobile | No change | It already draws the row at its own level until the answer replaces it |

## Components and seams

```yaml
components:   core (keepclone-document, its doc, the playground) and
              mobile (the screen reader's Move down)
core message: unchanged. Operation::Drag { line, gap } keeps its shape;
              no flutter_rust_bridge regeneration, nothing under
              mobile/packages/keepclone_core changes
native lib:   the core's rule changes behaviour, so a device check needs
              the library rebuilt with cargo ndk (doc/toolbox.md); the
              host tests do not
```

## Analysis

```yaml
core, drag:   core/crates/keepclone-document/src/editor/checklist.rs,
              `drag`. The landing is chosen by one match on
              `below.and_then(|below| body.parent(below))`: a nested row
              below the gap gives a nested landing right before it;
              anything else (a flat row, or no row) gives a flat landing
              right after the family of the row above. The dragged
              line's own level is never read for the landing.
core, doc:    core/doc/architecture/document.md, "The drag:
              drag(line, gap)" — the table's `level (4.2)` row, the
              `a nested landing` row and the before/after example; the
              decisions list's D11 lines. The doc comment on `drag`
              repeats the table.
core, tests:  core/crates/keepclone-document/tests/checklist.rs holds the
              level cases (`a_family_dropped_after_the_last_nested_item_
              of_the_last_family_stays_flat`, `a_nested_line_dropped_
              past_the_last_item_comes_out_flat_at_the_end`, …). None
              read by name as the case this task changes; the suite says.
mobile:       mobile/lib/notes/editor/drag/checklist_drag.dart, `gapBelow`,
              returns null for a nested row whose next sibling is the
              last, "where the drop would make it flat". Its one caller
              is `_handle` in note_checklist_body.dart, which offers
              `Move down` only where gapBelow answers.
              mobile/test/notes/editor/drag/checklist_drag_test.dart,
              "a nested row moves among its siblings only", pins that
              null.
mobile, drop: the finger's drop already reaches every gap; geometry is
              untouched. The held row is drawn with
              `nested: row.parent != null`, its own level, until the
              answer.
two gestures: drop flat then Indent already puts the row last: `indent`
              places it after the lines already under the item above.
playground:   core/playground/www/app.js, `gapAt`, computes the preview's
              level from the row below the gap.
frontend/:    the old client's rule (F065) — flat at a family's bottom —
              read only, not changed.
```

## Implementation Strategy

Add one landing to the core's `drag`: when the row below the gap is not
nested, the dragged line is a nested row, and the row above the gap is
a nested row, the line lands nested, right after the row above, under
the line that row is placed under. Everything else keeps today's match.
Read "is a nested row" off the view (`Body::is_nested`), and judge the
dragged line's level on the body read before `as_one_item`, which does
not change it.

The shell changes only where it refused the move: `gapBelow` stops
declining a nested row's last place. `gapAbove`, the drag's geometry
and the drop flow are untouched — the shell sends the same
`Drag { line, gap }` and draws the answer.

Rejected on the way:

- **A level in the message** (B, C above): two settled shell decisions
  and a bindings regeneration for a case one rule covers.
- **Move down as Drag then Indent**: two commits, two undo steps, and
  a moment where the row is drawn flat.
- **Only the dragged row's own family** (veto 1): the same gap would
  answer two ways.

## Files to Modify

```yaml
core/crates/keepclone-document/src/editor/checklist.rs:
  drag: the bottom-of-family landing; its doc comment's table. `drag`
  is past 20 lines already — the landing choice may move into a helper
core/crates/keepclone-document/tests/checklist.rs:
  the new landings, and the unchanged ones beside them; any test that
  pinned the old landing for a nested line at a family's bottom is the
  rule change, updated and named in the log
core/doc/architecture/document.md:
  the drag table (level and nested-landing rows), the example, D11 —
  amended with its own marker line, as the list marks who settled what
core/playground/www/app.js:
  gapAt's level, and its comment
mobile/lib/notes/editor/drag/checklist_drag.dart:
  gapBelow, and its doc comment
mobile/test/notes/editor/drag/checklist_drag_test.dart:
  the nested row's Move down
mobile/test/notes/editor/note_checklist_body_test.dart (only if the
  executor proves the offer through the widget): additions only
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Core: a nested line dropped below its own family's last nested row
   lands nested, last in it; below another family's last nested row,
   nested, last in that one; at the end of the note after a nested
   row, nested, last in the last family.
3. Core: a flat line, alone or with its family, dropped in those gaps
   still lands flat, right after the family above; every other gap
   lands as before; the drop into a row's own gaps writes nothing.
4. Core: the new landing writes the line's placement and re-ranks only
   (D11, one placement per moved line); one undo puts it back; a
   nested row with lines under it still goes through `as_one_item`.
5. Core doc: the table, the example and D11 say the rule as it now is;
   the comment on `drag` agrees.
6. Playground: the preview shows the level the core gives.
7. Mobile: `gapBelow` offers a nested row's next sibling's far side
   whenever that sibling is in its family, the last included; still
   null on the family's last nested row and on a row with nothing
   below.
8. Mobile: the doc comment on `gapBelow` says what it now does.
9. Run the product checks; do the by-hand checks you can; report Keep
   and the device in the result.

## Boundaries

```yaml
no message change:
  core/crates/keepclone-core/src/application/messages.rs (Operation::Drag),
  core/bindings/flutter/, mobile/packages/keepclone_core/ — the gap stays
  the whole question a drop asks
the other landings:
  between two nested rows, between flat rows, above the first row, a
  flat family anywhere, ticked lines, own gaps — unchanged, F065's other
  five cases included
indent, outdent, as_one_item, place, the rank functions:
  their semantics stay; the new landing uses them, it does not change them
the drag's gesture:
  ChecklistDrag's gap, writes, shiftOf, restingShift, the axis lock (V8)
  and the sideways step; DraggingRow; note_checklist_body.dart's lift,
  drop and hold. No level preview on the hand
gapAbove:          unchanged
frontend/:         read only
open_note_editor.dart, checklist_fields.dart, mobile/doc/architecture/
  editor.md:       F134 is in flight there; nothing in this task needs them
```

## Definition of done

Product checks, from `doc/toolbox.md`:

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

By hand, where the tree and the devices allow (ask the lead for a
device; the library has to be rebuilt with cargo ndk first):

```bash
(cd core && wasm-pack build playground --release --target web --out-dir www/pkg)
python3 -m http.server 8765 --bind 127.0.0.1 --directory core/playground/www
node core/playground/driver/scenarios.mjs http://127.0.0.1:8765/
```

- on the emulator or a handset: "tent" with "pegs" and "poles"; drag
  "pegs" below "poles"; with TalkBack, `Move down` on "pegs"
- on a handset with Google Keep: the same drag, finger straight down —
  does the sub-item stay a sub-item?

Assumptions about the tree at `68bc4230`:

- `drag` chooses its landing only from the row below the gap's parent;
  the flat branch covers both "flat row below" and "no row below".
- `gapBelow` is called only from `_handle` in
  `mobile/lib/notes/editor/note_checklist_body.dart`.
- The held row draws its own level (`nested: row.parent != null` in
  `_unchecked`), and the drop's picture reads nothing else for level.
- `checklist_drag_test.dart` pins the refusal in "a nested row moves
  among its siblings only".
- No core test in `tests/checklist.rs`, `tests/undo.rs` or
  `tests/convergence.rs` is named for a nested line landing flat at a
  family's bottom; any that fails asserts that case without the name.
- The playground scenarios `bug-6`, `nest-versus-drag` and
  `drag-nested-row-alone` drop nothing nested into a family's bottom
  gap, so they keep passing.

## Shared with tasks in flight

```yaml
F134 (in progress, mobile editor): open_note_editor.dart,
  checklist_fields.dart, mobile/doc/architecture/editor.md — not touched
  here
T079 (being prepared, editor test fakes):
  mobile/test/notes/editor/note_checklist_body_test.dart — only if this
  task adds a widget test there; additions only, on the existing
  `_Checklist` fake
T062, T063: no shared file
core slot: core/crates/keepclone-document/src/editor/checklist.rs and
  core/doc/architecture/document.md; T085 (ready) changes the same
  crate in loro/document.rs, a different file. B193 and T107 (backlog)
  are on checklist.rs too
```

## Risks

- **The maintainer reads A as undoing F065.** Shows as: the signal
  answered B. Then this plan is rewritten, not executed.
- **Keep keeps the level differently.** Shows as: the handset look
  disagrees with A; reported in the result, decided by the lead.
- **The row above is not where the line renders after it.** The data
  can nest deeper than the view (the trap in `document.md`); a landing
  right after the row above in the data must render right after it on
  screen. Shows as: the line drawn somewhere other than last in the
  family, or a hidden second level.
- **A landing that orphans or splits a family under concurrency.**
  Shows as: a convergence test, or a line placed under a line that is
  itself moving.
- **The shell offers a move the core then refuses or flattens.** Shows
  as: `Move down` answered by a flat row.
