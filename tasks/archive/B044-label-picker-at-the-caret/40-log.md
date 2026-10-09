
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

## Review round 1 (reviewer, at 8d4c3860)

Checks: `fvm dart format .` 0 changed; `fvm flutter analyze` no issues;
`fvm flutter test` 2053 passed; `cairn arch check` no findings. The new
file against base `mobile/lib/`: 10 of 10 fail. Mutations rerun, each
failing as `50-result.md` says: side rule off (3 keyboard tests), left
at the caret (first, wrap, checklist), no `markNeedsLayout` in `update`
(another-device test only), rows read through the body's anchor (3
checklist tests), picker in `IgnorePointer` (tap + 3 rows-in-reach).

Finding 1 (blocks, AC4). The side and the height are decided only when
the screen redraws. When the field's own caret-keeping scroll after the
frame moves the line by more than the 20 dp inset, the picker keeps the
height it was given for the old position and the clip cuts it at the
app bar until the next keystroke. Reached by: caret line scrolled out of
view, then typing `#l`, in a small area. Probe (scratch, reverted): in
the keyboard test, after typing at the end, `jumpTo(0)`, then one
`updateEditingValue` to `...milk #l`, `pumpAndSettle`,
`_checkEveryRowInReach`; sideways (2400 x 1080, 200 dp keyboard):
`Reason: Rect.fromLTRB(98.7, 31.9, 378.7, 123.3)` (top above the app
bar's 56). Same with a 560 dp keyboard upright:
`Rect.fromLTRB(98.7, 46.1, 378.7, 266.1)`. The same probe passes at the
test's 300 dp keyboard, and sideways when the line is in view before
`#` is typed.

Not blocking:
- The 20 dp inset (`keptClear`) is guarded by no test: set to 0, all 10
  pass. With a 560 dp keyboard, 0 fails the checklist keyboard test and
  20 passes it, so it is needed; a test at a smaller area would pin it.
- "a ticked item opens it the same way" puts the ticked item last, so
  on the base it misses by only 12 dp (440 vs 452).

- 2026-10-09 lead: review round 1 at 8d4c3860, exit back, 1 blocking finding (the picker keeps its side and height after the field scrolls the caret line back into view), 2 nits, 1 signal; the reviewer ran every probe itself. The signal (the 280 dp card is held at the right margin and starts left of the `#` unless the `#` is in the first third of the line) is a layout default, decided by the lead, not an RFC: D1's clamp stands, since Android's popups and Keep's suggestions shift a popup left to fit the screen rather than cut it; the frames under artifacts-e963ed23/ show it for the maintainer's veto. Acceptance criterion 1's words change from "starting under the #" to "at the #, held inside the note area when it would not fit". The result's line "reviewed and accepted" at the rebase note was the lead's wrong wording, corrected to "put to review".

## Review round 2 (executor, from 8d4c3860)

- Finding 1, fixed. The follower now lays itself out again on every scroll that moves the field: `CaretAnchor.scrolls` lists the scroll positions above the field, and the follower listens to them (`_listenTo`, dropped on `detach`), as Flutter's own `relayout` listenables do. The side and height are chosen again in the frame the scroll draws. This changes what D3 said about a scroll ("keeps its side, cut at the edge"): on the lead's instruction the side and height now follow the anchor; a line scrolled past the edge still takes the picker with it, cut there. New tests pin the reviewer's probe, sideways with a 200 dp keyboard and upright with a 560 dp one; on the 8d4c3860 code they fail with the reviewer's rects (top 31.9 and 46.1).
- Nit 1, answered by removing the inset rather than testing it. With the scroll handled, the 20 dp inset (`keptClear`) only guarded the after-frame scroll the follower now follows: set to 0 with the fix in, all 13 tests pass, including the 560 dp checklist case the reviewer named. A constant no test can fail is the thing the nit objected to, so it is gone and D2 reads as written ("fits between the line and the bottom of the area"). The 560 dp checklist case is added anyway ("with a 560 dp keyboard up, on the last visible item, ..."): it passes on 8d4c3860, where the inset covered it, and fails on the new code without the scroll listening, together with the two probe tests.
- Nit 2, fixed. The ticked test puts the typed item first of six ticked items; on `630c580d` the picker's top misses the line by 252 dp (692 against 440).
- Signal: the lead's decision is applied to acceptance criterion 1 in 10-description.md; the layout did not change.
- Amended into the one commit; the tip is now `20162d40`. Of the frames only frame 2 changed (0.06% of its pixels, the card's edge), so all four were drawn again under `artifacts-20162d40/`.

## Review round 2 (reviewer, at 20162d40)

Checks: `fvm dart format .` 0 changed; `fvm flutter analyze` no issues;
`fvm flutter test` 2056 passed; `cairn arch check` no findings. The new
file against base `mobile/lib/`: 13 of 13 fail, the ticked test among
them.

- Finding 1 closed. Without `_listenTo(_anchor.scrolls)` in
  `performLayout`, the two probe tests and the 560 dp checklist test
  fail; with it, all pass.
- Side rule off (`under = true`): 6 fail, the three keyboard tests of
  round 1, the two probe tests and the 560 dp checklist test.
- The inset: removing it is right. Every scroll that moves the field,
  the field's own caret scroll after the frame included, now re-decides
  the side and height in the frame it draws, so in no frame is the
  picker placed for a line position that is not the drawn one. In
  round 1, the inset alone (no listening) failed the probe; the
  listening alone (no inset) passes it.
- `editor.md`'s "follows" row and the new trap bullet match
  `at_the_caret.dart` and `caret_anchor.dart`. The side may now flip
  during a slow scroll; `50-result.md` step 6 puts that to the
  maintainer.
- Frame 2 at `artifacts-20162d40/` still opens above the last line,
  whole, clear of the strip.

No findings. Exit: accept.

- 2026-10-09 lead: review round 2 at 20162d40, exit accept, 0 findings, no RFC; the reviewer ran every probe itself. Then rebased by the lead onto c9c78988 (main after T044, core-only) with no conflict; the tip is 97c45d62 (the same change as 20162d40). On that tip the lead ran `fvm dart format` (0 changes), `fvm flutter analyze` (no issues), `fvm flutter test` (2056 passed) and `cairn arch check` from agent1; no new review, as the rebase had no conflict. The frames stay under artifacts-20162d40/. The side-flip during a slow scroll (result step 6) is a look question for the maintainer, open to veto. Accepted at 97c45d62.
