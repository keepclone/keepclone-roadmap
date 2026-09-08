# Result

# Commit

```text
fix(editor): keep formatting out of the title

The markup strip stayed open when the caret moved to the title, and its
buttons went on formatting the body behind it — a run the user was no
longer looking at, off screen and silently. The strip acts on the
selection AppFlowy keeps on the EditorState rather than on whatever has
focus, and nothing cleared that selection: the title rides in the
editor's header, so the editor's own focus node still reported focus and
its listener found nothing to do.

A note has one caret. The title taking focus now takes it with them,
which closes the strip and greys the button that opens it. Formatting is
live exactly while that caret is in the body — which also answers a note
just opened to be read, where there is no caret anywhere. The button is
greyed in place, never hidden, the way Keep greys its own underlined A.

Closes B026
```

# Summary

The formatting button is now enabled exactly while the note's caret is in
its body, and the markup strip closes when the caret leaves it.

The whole change turns on one fact worth knowing before reading the diff:
**the editor's own focus node cannot tell the title from the body.**
`AppFlowyEditor` renders its `header` inside its `KeyboardServiceWidget`,
and `FocusNode.hasFocus` covers descendants, so the title's `TextField`
focusing leaves the editor reporting focus and its `_onFocusChanged`
returning without clearing anything. That is the defect's mechanism and it
is also what rules out the obvious fix. The screen therefore owns a
`FocusNode` for the title — read, never driven.

From there it is two levers. The title gaining focus closes the strip and
clears `editorState.selection`; the bar takes `canFormat:
selection != null` as a third reason to grey its markup button, beside
`readOnly` and the trash. The caret is cleared through
`selectionExtraInfo` with `selectionExtraInfoDoNotAttachTextService`, so
that clearing it does not close the IME the title is at that moment
attaching its own.

Where a reviewer should look: the new `_onTitleFocusChanged`, and the two
lines in `_bottomStrip`/`build` that supply and redraw `canFormat`.

# Changes

```yaml
frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:
  - "`_titleFocus`, created beside `_titleController`, listened to in
     initState, disposed in dispose. Its doc comment carries why the
     editor's own node cannot be asked instead"
  - "`_onTitleFocusChanged`: on gaining focus, closes the strip, then
     clears the body's caret through the extra-info route. Losing focus
     does nothing"
  - "`_Header` gains a `titleFocus` parameter and gives it to the
     `TextField`"
  - "the strip's `ListenableBuilder` now listens to `document.root` and
     `selectionNotifier` merged, so the bar redraws in the frame the caret
     moves"
  - "`_bottomStrip` passes `canFormat: session.editorState.selection != null`"
  - "the class doc comment's paragraph on which row fills the strip gains
     the second half of the rule"

frontend/lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart:
  - "`required bool canFormat`, beside `canUndo` and `canRedo`, documented
     the way `readOnly` is"
  - "`_MarkupButton` greys on `readOnly || trashed || !canFormat`; its doc
     comment names the second reason and why the control keeps its place"

frontend/test/notes/note_editor_screen_test.dart:
  - "a new group, `formatting belongs to the body, not to the title`, with
     five behaviours driven through the real screen"
  - "the three existing tests that opened the strip on a caretless note now
     open the note the way one created for this screen is opened"
  - "`openEditorUnderKeyboard` learns the `justCreated` flag `openEditor`
     already had"

frontend/test/notes/editor_bottom_bar_test.dart:
  - "`showBar` gains `canFormat`, defaulting true"
  - "a test for the bar's own answer to `canFormat: false`, asserting the
     control is greyed *and* still in the row"

frontend/test/notes/button_names_test.dart:
  - "the bar it builds says which it means"

frontend/doc/architecture/editor-screen.md:
  - "`Formatting belongs to the body, and the bar says so` under the markup
     row section: the rule, the one-caret reading, the extra-info route and
     why `updateSelectionWithReason` is not it, what a version arriving from
     the account does, and what is deliberately left to B030"
  - "the trap `The editor's focus node covers the title too`, binding
     note_editor_screen.dart"
  - "a paragraph in the autofocus section, so `nothing here requests focus`
     and a new `FocusNode` do not read as contradicting each other"
```

# Tests

```text
cd frontend && fvm dart format .        applied
cd frontend && fvm flutter analyze      No issues found!
cd frontend && fvm flutter test         All tests passed!  (1851 tests)
cairn arch check                        no findings
```

Baseline before the change was analyze clean and 1845 passing, once
`lib/_gen/` had been regenerated — see `40-log.md`, which records why the
first baseline was not clean.

**Written first, and watched fail.** Before any source edit, four of the
five new tests failed on today's code, and the headline one failed for
exactly the right reason: after the title was tapped, `MarkupToolbar` was
still on screen. The fifth — a note created for this screen opens with
formatting live — passed then and passes now, which is the criterion that
had to survive.

The done gate's greps:

```text
grep canFormat  editor_bottom_bar.dart      3 hits
grep canFormat  note_editor_screen.dart     1 hit
grep selectionExtraInfoDoNotAttachTextService
                note_editor_screen.dart     1 hit
grep -r requestFocus note_editor/           nothing
grep canFormat  editor-screen.md            1 hit
grep "The editor's focus node covers the title too"
                editor-screen.md            1 hit
```

`cairn context` on `note_editor_screen.dart` now lists the new trap, so it
reaches the next reader rather than only whoever opens the page.

Nothing was checked by hand or on a device: the change is entirely within
what the widget suite drives, and the risk the plan flagged about a
hashtag-picker or checklist test turning red did not materialise — those
suites are green unchanged.

# Documentation

Updated: `frontend/doc/architecture/editor-screen.md`, in the section the
markup row already had, plus the trap and the cross-reference described
above.

Deliberately left alone:

- **No ADR.** Nothing here was settled with the maintainer during
  execution; both open questions were closed during preparation and are
  recorded in the task. ADR-0006 stands untouched — everything used is
  AppFlowy's own public API.
- **`frontend/tool/golden_path_check.py`.** It drives the golden path
  through the body, and neither the local schema nor that path changed.
- **`markup_toolbar.dart`'s doc comment**, which says the selection
  outlives the tap and is not derived from focus. That is still exactly
  true and is *why* this fix lives in the screen rather than in the
  toolbar; rewording it would lose the reason.

# Follow-up

- `B030` — a note that refuses edits should refuse the caret too, reversing
  `B016`. This change deliberately clears the caret on every note, with no
  `readOnly` branch, so that task has one behaviour to change rather than
  three.
- Nothing else uncovered.
