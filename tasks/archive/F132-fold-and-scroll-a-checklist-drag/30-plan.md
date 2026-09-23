# Plan — F132, the checklist drag's feel

## Analysis

```yaml
today (9890705):
  note_checklist_body.dart: one Column; a row is a DraggingRow keyed by
    line around a GlobalKey'd subtree (_rowKeys); _dropped clears _drag,
    then sends — the flicker (6)
  drag/checklist_drag.dart: lifted + carried rows move as one block
    (liftedHeight); no scroll term in the aim
  drag/dragging_row.dart: translate in place on Material elevation 3 (2);
    RowHandle's recognizer gets no gesture settings, so asks 18 px
    against the scroll view's 8 on Android (7)
  widgets/checklist_row.dart: _Clear shows while the field has focus
  the send: _editor.drag/indent/outdent complete after the reply; the
    reconcile read follows and is drawn as a new `_editor.note`
B070 (done, cfd1ad4; reviewed as 0298919): open_note_editor, checklist_fields, note_body_controller,
  input/, plus note_checklist_body_test.dart and editor.md; not the
  body, drag/ or checklist_row. A sideways drop writes no field there.
F119 (d91cd8d): mirrored, never imported — editor may reach core only
  (mobile/doc/slices/editor/meta.yml); no keep-alive: the Column is eager
T068: rows stay keyed by line; a drag moves no text, so a row's line,
  key and element are the same before and after its drop
```

## States (SC — open to veto before any layout)

```text
SC  "tent" dragged, pegs and poles under it, the caret in "tent"

rest                               lifted, vertical: the family folds
 ⠿ ☐ tent               x          ┌──────────────────────┐ overlay:
     ⠿ ☐ pegs                      │⠿ ☐ tent              │ the row itself,
     ⠿ ☐ poles                     └──────────────────────┘ flat, solid
 ⠿ ☐ food                          ┄┄┄┄ slot, head high ┄┄┄
 ⠿ ☐ water                          ⠿ ☐ food     ↑ 180 ms, by the fold
                                    ⠿ ☐ water    ↑ (pegs, poles hidden
                                    no X on any row  in their slots)

making room: finger past "food"    dropped: held until the answer
 ⠿ ☐ food        ↑ 180 ms           ⠿ ☐ food
┌──────────────────────┐            ⠿ ☐ tent       ← the gap, folded
│⠿ ☐ tent              │            ⠿ ☐ water
└──────────────────────┘           answer drawn: food, tent, pegs,
 ⠿ ☐ water                          poles, water — the core's order

sideways (indent "food")           released past half a step: held
 ⠿ ☐ tent …                         ⠿ ☐ tent …
 ····⠿ ☐ food ──→          x            ⠿ ☐ food              (no x)
      handle, box, words move;     drawn one step in until the answer
      the x stays in its column
```

## Open to veto

| # | old client (`frontend/`) | Keep | default here |
|---|---|---|---|
| 1 fold | paint: children hidden in their slots, rows below drawn up; only once the axis is vertical | the parent carried alone | old client's |
| 2 surface | OverlayPortal, the row itself, note colour, **shadow** | lifts solid (with a shadow) | **vetoed 2026-09-23 (V2), now settled:** overlay, the row itself, on what the note is drawn on (the scaffold's colour until `F143`), **a drop shadow while dragged**, and **the full width of the screen**, so no side border or shadow edge shows |
| 3 animation | 180 ms ease-out on every shift, fold included; children vanish at once; nothing animated back after a drop | the list parts smoothly | old client's, 180 ms as F119's |
| 4 X, vertical | on the selection's line, carried along | not verified | none on any row (finding 4) |
| 5 X, sideways | carried sideways with the row | not verified | **vetoed 2026-09-23 (V5), now settled:** the drag never draws an X. The dragged row keeps the X it had when the drag began, in its column; a row with no X then stays without one; none elsewhere |
| 6 release | its own document moved in the same frame | the drop settles, no jump | the drop's picture held until the answer is drawn; an answer elsewhere (F133, refused view) drawn at once, no slide |
| 7 scroll | slop 0 on the handle; EdgeDraggingAutoScroller, velocity 50, re-aim per tick | auto-scroll at the edges | old client's; the row in the hand clamped to the note's viewport rather than drawn over the bars |
| — start | immediate on the handle | reported as a long-press on the handle, not checked on a handset | immediate, as today and in the old client |

The X is kept, and is no drag control: in both clients it is `Clear
item` (`DeleteLine`) on the caret's row (`note_line_clear.dart`,
`_Clear`); findings 4 and 5 set where it shows during a drag.

## Implementation strategy

- **The fold is paint** (frontend's reason holds for a field per row:
  folded in layout the note shortens and a note scrolled to its end
  slides from under the finger). Children stay built and keep their
  focus and composition; they draw nothing; every row below the family
  is drawn up by the folded height. The gap is the head's height.
- **The lifted row is reparented, not copied.** Its GlobalKey'd subtree
  moves into an `OverlayPortal` (the route's overlay) and a sized box
  holds its slot; a copy would be a second field on one controller and
  focus node. The recognizer lives in the handle's state and survives.
- **Every shift animates** from where the row is drawn now (an
  interrupted slide carries on, as F119's `SettlingCard`); the lifted
  row follows the finger unanimated.
- **The aim adds the scroll.** `ChecklistDrag` takes the scroll offset
  since the lift; the auto-scroller (`Scrollable.maybeOf` from the body;
  `note_editor_screen.dart` untouched) re-aims on every tick.
- **The drop is held**: the drag's last picture, lifted row placed in
  its gap, stays until the first note drawn after the send completes,
  or until the send fails; no new lift meanwhile (F119's `_held` rule).
  A cancel is a drop nowhere: nothing sent, nothing held.
- Rejected: `Flow`/`Stack` for paint order, a layout gap (feeds its
  own aim), `ReorderableListView` (V13).

## Files

```yaml
lib/notes/editor/drag/checklist_drag.dart: fold, head-high gap, scroll
  in the aim, the held drop's picture
lib/notes/editor/drag/dragging_row.dart: overlay lift, flat surface,
  animated shift; RowHandle asks for no slop
lib/notes/editor/note_checklist_body.dart: fold, auto-scroller, hold
lib/notes/editor/widgets/checklist_row.dart: the X told by the drag; a
  sideways offset over handle, box and words, not the X
test/notes/editor/: note_checklist_body_test, drag/checklist_drag_test
doc/architecture/editor.md: correct "The handle wins the pointer on
  touch"; traps for the fold in paint, the reparented row, the hold
```

## Task checklist

- [ ] 0. Branch from main (B070 is on main since cfd1ad4; re-read
      `note_checklist_body_test.dart` and `editor.md` as B070 left
      them). Run the gate for a baseline.
- [ ] 1. Scroll (7): no-slop handle, edge auto-scroller, aim with scroll.
- [ ] 2. Fold (1): children hidden in slots, rows below drawn up.
- [ ] 3. Surface (2): overlay, a drop shadow, the full screen width,
      scaffold colour, clamped to the viewport vertically.
- [ ] 4. Animation (3): shifts and the fold at 180 ms ease-out.
- [ ] 5. The X (4, 5).
- [ ] 6. The held drop (6), reorder and sideways.
- [ ] 7. Docs as in Files (`slices/editor/editor.md` if a file is added).
- [ ] 8. Gate, then the phone check, then `50-result.md`.

## Boundaries

- Only `note_checklist_body.dart`, `drag/`, `widgets/checklist_row.dart`,
  their tests and docs. Not `open_note_editor.dart`,
  `checklist_fields.dart`, `note_body_controller.dart`, `input/` (B070's
  composing-region carry; the hold reads `_editor.note` and the send's
  Future, no seam), `note_editor_screen.dart`, `lib/notes/list/` (F119
  mirrored, never imported), the core, or `frontend/`.
- Nothing sorts, ranks or predicts a landing: the held picture is the
  request as dropped; the answer replaces it whatever it says.
- The existing drag semantics stay: the own-gap drop sends nothing, the
  drop names the view it was lifted in, no lift while
  `ChecklistFields.inStep` is false, the handle's semantic actions.

## Load-bearing tests (each seen red first)

Drags are held gestures (`startGesture`, `moveBy`, `pump`, `up`) so
frames between lift and answer are visible; the fake's recorded
`edits` are asserted. A reviewer repeats the mutation and sees red.

```yaml
the handle wins on a note that scrolls, and the edge scrolls it:
  the view's slop set to Android's 8dp (at the default 18 both tie and
  the test cannot fail); last row to the top sends Drag gap 0.
  mutation: drop the no-slop setting; separately, the auto-scroller
a family folds into its head while it is dragged:
  children unseen, rows below up by their height, extent unchanged.
  mutation: lift the carried rows with the head, as today
the row in the hand paints over the rows it passes, with a shadow,
  as wide as the screen:
  mutation: translate it in place in the Column; separately, no
  elevation; separately, the row's own width (inset by the padding)
the rows that make room slide:
  mutation: zero duration
no X in a vertical drag; in a sideways one the dragged row keeps the X
  it had at the lift, in its column, and a row without one gets none:
  mutation: show the X on the dragged row whatever it had; separately,
  it rides the offset
the dropped row stays in its gap until the answer (reorder; indent):
  the gated fake holds the reply; no frame draws it at its old place.
  mutation: clear the drag on release
```

## Definition of done

```sh
cd mobile && fvm dart format .     # changes nothing
cd mobile && fvm flutter analyze   # No issues found
cd mobile && fvm flutter test      # all green
grep -rn "EdgeDraggingAutoScroller" mobile/lib/notes/editor/         # one file
grep -rn "notes/list" mobile/lib/notes/editor/                       # nothing
git status --short -- frontend core mobile/lib/notes/list mobile/lib/notes/editor/input mobile/lib/notes/editor/open_note_editor.dart mobile/lib/notes/editor/checklist_fields.dart   # nothing
```

Phone check (Galaxy S23), what a widget test cannot see: no frame at
the old place on releasing a reorder or an indent, with sync running;
a 30-item note scrolls under a held drag both ways and its last item
reaches the top in one gesture; then 1-7 as the maintainer found them.

## Risks

- A read begun before the drop's reply would release the hold early
  and flicker: the hold keys on a read after the send (phone check).
- The reparent must keep focus and the handle's gesture: the existing
  drag tests go red if not.
- A remote line added above mid-drag redraws rows under the lifted
  picture; the drop is refused as today (V9). Right waits for T068.
