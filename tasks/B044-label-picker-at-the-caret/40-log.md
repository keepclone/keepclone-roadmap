
- 2026-10-09 lead (from F134's preparation): once F134 lands the picker opens from a checklist row too, so the placement at the caret has to work for a row, not only the text body; the picker sits under the whole checklist until then.
- 2026-10-09 preparation, under a lead: the maintainer was not asked. Every open choice was closed by a default, listed in `30-plan.md` under "Open to veto". The open question from the backlog (above the caret, or pinned over the keyboard) was closed by D2. The line numbers in the description had moved since `F113` and were re-read.

## Execution, under a lead (branch `fix/B044-label-picker-at-the-caret`, from `630c580d`)

The lead took over the status changes, `roady task review` and the commit permission; nothing was run against the store.

Assumptions under "Definition of done":

- held: the picker is built in one place, `_note` in `note_editor_screen.dart` (one `InlineLabelPicker(` in `lib/`).
- held: a `RowField` is drawn by one `TextField` at a time. `DraggingRow` draws the row in the hand through an `OverlayPortal` whose child in the column is a `SizedBox`, so the row's subtree, its field and now its anchor, exist once.
- held: the `Scaffold` body ends at the top of the strip. The strip is the `bottomNavigationBar` padded by the keyboard inset, and the `Scaffold` keeps the body above the taller of the bottom bar and the inset. The tests measure the area as app bar bottom to `EditorBottomBar` top, independent of the code.
- held, with one gap: `_bodyChanged` and `_rowsChanged` redraw the screen on every caret and text change. But a redraw alone does not lay the follower out again; see the third point below.

Where the plan's mechanism needed more than it says:

- D4's follower cannot take its offset as a widget property: the side and the cut height depend on where the field has just laid out its lines, which `build` does not know yet (the risk the plan names). So the follower is `_RenderFollowTheCaret`, a subclass of Flutter's `RenderFollowerLayer` that sets its own offset in its own layout. It is still a `FollowerLayer` on the anchor's `LayerLink`, as D4 says.
- Reading the field during another render object's layout asserts on `RenderBox.size` (`getLocalRectForCaret` reads the field's size). The read is wrapped in `invokeLayoutCallback`, which is the sanctioned way.
- Mutation run: with `markNeedsLayout` taken out of `update`, every placement test still passed, because the token's text changes on each keystroke and relays the picker out anyway. A line moved by another device's edit above it is the case that is not covered that way; a test for it was added ("lines another device adds above move the picker down with the line"), and it fails under that mutation.
- The room on each side stops 20 dp short of the area's edges: after the frame a focused field scrolls its caret's line 20 dp inside the viewport (`TextField.scrollPadding`'s default), carrying the picker with it; without the margin a picker cut to the room above would end 20 dp past the app bar after that scroll. This refines D2's "fits between the line and the bottom".
- `InlineLabelPicker`'s `Card` now has no margin (it had Material's 4 dp), so the box laid out is the card seen and the gap is the placement's own 4 dp. Rows, order and keys are untouched; it takes its height from the constraints it is given rather than a new parameter.
- In a checklist the `#` usually stands right of where a 280 dp card fits (the row text starts at 92 dp on a 411 dp phone), so the card is held at the right margin there, as D1's clamp says. The checklist test types `#la` at the row's start so the `#` alignment itself is checked.
- The `Stack` is wrapped in `SizedBox.expand`: the `Scaffold` body gives loose constraints, and a `Stack` sized by a short note's scroll view would cut the picker under it. The scroll view keeps its loose constraints, so a tap under a short note still lands where it did.
- A `Stack` clips only overflowing children, and a positioned child that fills it never overflows, so the clip of D3 is an explicit `ClipRect` inside `AtTheCaret`.
- Run on the base, the first version of the wrap test passed: in a one-line note "under the whole text" is "under the line". It now puts the token on the first of three lines and checks the absolute position; on the base all 10 tests fail. Folded into the one commit (amended), tip `e963ed23`.
- Frames: the scratch test runs from the worktree's `mobile/` against an absolute path in the task directory, importing the test support by absolute path, with `--update-goldens`. They show the card held at the right margin in all four cases (D1's clamp); named under "Noticed" in the result, not changed.

- 2026-10-09 lead: rebased onto 464892b1 (main after T036 and T039, core-only changes) with no conflict; the tip is now 8d4c3860. The frames stay under artifacts-e963ed23/, drawn at the pre-rebase tip, the same tree for mobile/. Review round 1 starts at 8d4c3860.
