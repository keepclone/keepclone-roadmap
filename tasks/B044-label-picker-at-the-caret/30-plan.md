# Plan: put the `#` label picker at the caret

Shell only (`mobile/`, slice `mobile/editor`). Drawn from `main` at
`630c580d`. "The picker" is `InlineLabelPicker`, the card of label rows
a `#token` opens. "The visible note area" is the `Scaffold` body: the
part of the screen between the app bar and the bottom strip, which
`_AboveTheKeyboard` keeps on top of the keyboard.

## Open to veto

| # | Decision | Default | Why, and what was rejected |
|---|---|---|---|
| D1 | Where the picker stands | Its top at the bottom of the caret's line, a small gap below. Its left edge at the `#`'s left on that line, clamped so the card stays inside the visible note area with the 16 dp text margin. Width as today, at most 280 dp | Keep opens the list right under the line. The `#`'s left, not the caret's, so the card stands still while the word grows and moves only when the line changes |
| D2 | Not enough room under the line | Below when the card's full height fits between the line and the bottom of the visible note area. Otherwise on the side of the line with more room, its height cut to that room; the rows scroll inside it as they do today | Android's own drop-down list (`ListPopupWindow`) does this, and the old client flipped above the line the same way. Rejected: pinned over the keyboard, which parts the list from the word; scrolling the note up to make room, which cannot pass the note's end and moves text the person did not scroll |
| D3 | What the picker may cover | Only the note's own text. It is clipped to the visible note area: never over the app bar, the bottom strip or the keyboard. Scrolled partly out, it is cut at that area's edge | The strip and the keyboard are where the person types; the app bar holds Pin and Archive |
| D4 | How it follows the line | A `Stack` around the note's scroll view (the visible note area). The picker is its top child, inside a `CompositedTransformFollower` linked to a `CompositedTransformTarget` around the field that holds the caret | The follower is painted where the field is painted in the same frame, so a scroll moves both together. Rejected: `OverlayPortal` (the old client's), which draws over the app bar and strip unless clipped by hand; a child inside the scroll view's `Column`, which on a short note stands past the column's end where no tap reaches it; global positions read on each scroll, which lag the scroll by a frame |
| D5 | Where each editor reports its caret rectangle | A new `CaretAnchor` (a `LayerLink` and the key that finds the field's `RenderEditable`), with `Rect? caretRect(int offset)` in the field's own coordinates, read with `RenderEditable.getLocalRectForCaret`. Text note: `NoteBodyField` wraps its `TextField` in the anchor the screen owns. Checklist row: `_RowText` in `widgets/checklist_row.dart` wraps its `TextField` in the anchor its `RowField` holds, created and dropped with the row's controller | One rule for both fields; the screen picks the anchor from `_underCaret`'s `rowId`. Rejected: measuring the text again with a `TextPainter`, a second layout that drifts from the field's |
| D6 | Tests | A new file, `test/notes/editor/note_editor_hashtag_placement_test.dart`. `note_editor_hashtag_test.dart` stays unchanged | The old file proves the behaviour did not change; it passing untouched is that proof |
| D7 | Frames for the maintainer | Four, light: text note mid-screen; text note on the last visible line with the keyboard up; checklist item low in a long list; the note scrolled with the picker open. Drawn in Roboto, as `test/auth/largest_font_sideways_test.dart` loads it | Covers D1, D2, D3 and D4 on sight |
| D8 | Documentation | A short section under "The `#` picker decides no name's sameness" in `mobile/doc/architecture/editor.md`: where the picker stands, the side rule, the anchor | The picker's rules are already documented there |

## Analysis

```yaml
note_editor_screen.dart:
  _underCaret: the token and the field it is in; rowId null = the body
  _note: SingleChildScrollView > Column; the picker is a Column child
    after the body (lines 761-767); the scroll view is wrapped in a
    Listener (locked note) or RaiseKeyboardOnTap
  _bodyChanged / _rowsChanged: already redraw the screen on every text,
    caret and focus change of the body or a row
widgets/inline_label_picker.dart: Card > ConstrainedBox(280 x 220) >
  ListView(shrinkWrap); rows keyed create-label and pick-<id>
note_body_field.dart: one TextField, maxLines null
widgets/checklist_row.dart: _RowText, one TextField per row
checklist_fields.dart: RowField holds a row's controller and focus node;
  ChecklistFields retires and disposes it
note_checklist_body.dart: a Column, not a lazy list, so a focused row's
  field is always built
```

## Phases

1. **Anchor.** Add `widgets/caret_anchor.dart` (D5). Wrap the field in
   `NoteBodyField` and in `_RowText`; give `RowField` its anchor.
2. **Placement.** Add the widget that places the picker (D1-D4), beside
   `inline_label_picker.dart`. `InlineLabelPicker` takes the height it
   may use; its rows, keys and taps do not change. In `_note`, remove
   the picker from the `Column` and put the scroll view and the placed
   picker in a `Stack`, outside the `Listener` and `RaiseKeyboardOnTap`
   wrappers.
3. **Tests.** The claims below, each shown to fail on a mutation of the
   executor's choice.
4. **Frames and docs.** The frames (D7) and the doc section (D8).

Claims the placement tests must prove:

- Text note, caret low in a long body with room below: the picker's top
  is at the caret line's bottom and its left at the `#`'s left, not at
  the field's bottom.
- The word growing on its line does not move the picker; the word
  wrapping to the next line moves it down by that line.
- After the note scrolls with the picker open, the picker is still at
  the caret's line.
- Keyboard up, caret on the last visible line: every row of the picker
  lies inside the visible note area, and the picker is above the line.
- Checklist item low in a long checklist: the picker is under that
  item's caret line. With the keyboard up on the last visible item,
  every row lies inside the visible note area.
- At the largest system font scale, every row of the picker lies inside
  the visible note area.
- `note_editor_hashtag_test.dart` passes unchanged.

Frames: a scratch widget test draws the four PNGs of D7 into this
task's directory under `artifacts-<sha>/`, with `<sha>` the short
commit they are drawn from. The test is kept beside the PNGs, prefixed
`B044-`, never under `mobile/`. The task's `.gitignore` ignores
`artifacts-*/`. The emulator cannot compose text, so the phone steps
go in `50-result.md` for the maintainer: `#` near the bottom of a long
note with the keyboard up; `#` in a checklist item; scrolling with the
picker open.

## Boundaries

- **Position only.** `_underCaret`, `_askWhenTheTokenChanged`,
  `_askAbout`, `_create`, `_pick`, `_label`, `_takeOff`,
  `_pickerRefused`, `hashtagUnderCaret`, and `InlineLabelPicker`'s rows,
  their order and their keys do not change: what is offered and what a
  tap does are `F113`'s and `F134`'s, and their tests guard them.
- **No scroll of its own.** No `scrollPadding` change and no scroll
  when the picker opens: the note scrolls only when the person or the
  field's own caret-keeping scrolls it.
- **Checklist internals stay.** `NoteChecklistBody` stays a `Column`;
  `drag/` and `ChecklistFields.keep`'s retire-then-dispose order do not
  change. The anchor lives and dies with its `RowField`.
- **No new dependency.** Flutter's own widgets only.
- **The title gets no picker**, as today. `frontend/` is read, never
  edited.

## Definition of done

Product checks: from `mobile/`, `fvm dart format .`,
`fvm flutter analyze` and `fvm flutter test`; from the root,
`cairn arch check` for the new files in the slice.

Assumptions about the tree, to check before the first edit:

- The picker is built in one place, `_note` in
  `note_editor_screen.dart`.
- Each `RowField` is drawn by exactly one `TextField` at a time; the row
  in the hand is the same element, moved (`drag/dragging_row.dart`), so
  one link never has two targets.
- The `Scaffold` body ends at the top of the bottom strip, which stands
  on the keyboard, so its rectangle is the visible note area.
- `_bodyChanged` and `_rowsChanged` redraw the screen on every caret
  move, so the placement needs no listener of its own for text changes.

## Risks

- The caret's rectangle exists only after layout. If it is read after
  the frame, a frame can show the picker at the previous line. What
  shows it: the "wraps to the next line" claim, checked after a single
  pump.
- A tap on the picker over the text could reach the field beneath, or
  `RaiseKeyboardOnTap`. What shows it: the existing pick and create
  tests, which tap the rows.
- The side chosen in D2 can flip back and forth while the line sits
  near the middle of the area. What shows it: the frames, and the phone
  steps.
