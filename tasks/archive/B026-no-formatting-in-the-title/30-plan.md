# Plan

# Analysis

## What the screen does today

`note_editor_screen.dart` holds `bool _formatting`, flipped true by the
bar's `onMarkup` and false by the strip's `onClose`, and `_bottomStrip`
picks the row from `_formatting && !readOnly`. Nothing else reads it.

The title is a `TextField` in `_Header` with no `FocusNode` of its own, so
it makes one internally and nothing outside can see it. The screen holds
`_titleController` and `_reorder`, `_checkedSection`, `_markerTyping` — the
pattern for "state the screen owns for as long as it is open" is already
there, including eager creation and `dispose()`.

`EditorBottomBar` greys the markup button from `readOnly || trashed`
(`editor_bottom_bar.dart:186`), beside `canUndo` and `canRedo`, which are
the bar's existing vocabulary for "this control has nothing to act on".

## Why the button still formats

`MarkupToolbar`'s buttons act on `editorState.selection`, which AppFlowy
keeps on the `EditorState` rather than deriving from Flutter's focus. The
one thing that would clear it does not run:

```text
AppFlowyEditor.build (editor.dart:296-333)
  FocusScope
    KeyboardServiceWidget  ── Focus(focusNode: 'keyboard service')
      PageBlockComponent
        header   ← _Header's TextField is HERE
        nodes
        footer
```

The title is a **descendant** of the editor's focus node. `hasFocus` is
true for a node or any descendant, so when the title takes focus
`KeyboardServiceWidgetState._onFocusChanged` finds `hasFocus` still true,
returns without clearing, and `editorState.selection` survives with the
caret visibly in the title.

That fact settles the first open question by elimination: **the editor's own
focus node cannot tell the two fields apart**, so watching it is not an
option and the screen must own a `FocusNode` for the title.

## The two levers this needs

```yaml
clear_the_body_caret:
  call: editorState.selectionExtraInfo = {selectionExtraInfoDoNotAttachTextService: true}
        editorState.selection = null
  why:  the extra-info key makes KeyboardServiceWidgetState._onSelectionChanged
        return before it reaches `textInputService.close()`
        (keyboard_service_widget.dart:201-206), so clearing the caret does not
        touch the IME at the moment the title is attaching its own. The const
        is public API (exported from editor_state.dart)
read_that_the_caret_is_in_the_body:
  call: session.editorState.selection != null
  why:  once the title's focus clears it, this is exactly "the note's one
        caret is in the body". A note just opened has none, which is the
        greyed state the maintainer chose
```

## Tests this moves, and why that is the point

`openEditor` defaults to `justCreated: false`, so a note opened by the suite
has no caret until something places one. Every existing test that taps
**Formatting** and expects the strip is therefore about to open it on a note
whose button is now greyed:

```text
note_editor_screen_test.dart:686   a frozen note's disabled controls stay silent
note_editor_screen_test.dart:1806  the markup strip takes the bar's place
note_editor_screen_test.dart:1829  a note frozen while the strip is open
note_editor_screen_test.dart:1893  the markup toolbar is lifted the same way
note_editor_screen_test.dart:1938  (the strip and the keyboard)
editor_bottom_bar_test.dart:207    the bar reports the markup request
```

Each has to put the caret in the body first — or open the note the way a
note created for the screen is opened. That they fail is the change working;
what must not happen is a test being loosened to pass. `:686` is the
exception and must keep asserting silence: it is a frozen note, and its
button was already greyed for a better reason.

`showBar` in `editor_bottom_bar_test.dart:24-39` and the row in
`button_names_test.dart:137` construct the bar directly, so a required
`canFormat` stops them compiling until they say which they mean.

# Implementation Strategy

**One rule, no exceptions: the title taking focus takes the note's caret
with it, and the formatting button is live exactly while that caret is in
the body.**

1. The screen owns `final FocusNode _titleFocus`, created beside
   `_titleController`, passed down to `_Header`'s `TextField`, disposed in
   `dispose()`. It is **read, never driven** — nothing calls
   `requestFocus()` on it, so the bar `editor-screen.md` sets for reaching
   for focus by hand ("the title's handoff is the one exception") is not
   approached, let alone met.
2. A listener on it: when the title *gains* focus, set `_formatting = false`
   inside `setState`, then clear the body's caret through the extra-info
   route above. Losing focus does nothing. No `readOnly` branch — the rule
   is the same on every note, which is also the direction `B030` takes.
3. `EditorBottomBar` gains `required bool canFormat`, beside `canUndo` and
   `canRedo`, and `_MarkupButton` greys on
   `readOnly || trashed || !canFormat`. The bar keeps taking facts rather
   than a session.
4. The screen passes `canFormat: session.editorState.selection != null`,
   and the strip's `ListenableBuilder` listens to
   `Listenable.merge([document.root, selectionNotifier])` so the bar redraws
   in the frame the caret moves — the same idiom `MarkupToolbar` already
   uses for its own buttons.

## Shapes rejected

```yaml
watch_the_editor's_focus_node:
  why_not: it reports focus for the title too, because the header is inside
    its subtree. It cannot distinguish the two fields at all
take_the_title_out_of_the_editor's_header:
  raised_by: the maintainer, 2026-09-08
  why_not: it would answer this by making the title an ordinary field again,
    but the header slot is load-bearing for reasons that outrank it. The
    note is one scrolling column, header to footer
    (`editor-screen.md`) - the labels ride in the footer, so a title outside
    the editor leaves the note in two independently moving pieces, and Keep
    scrolls its title away too. Rebuilding that as one outer scroll view
    nests a scrollable inside AppFlowy's own `ScrollablePositionedList`,
    which `F056`'s edge reporting, `B024`'s drag autoscroll and the title
    handoff's `scrollableState.jumpTo` all read. It buys this task nothing a
    three-line `FocusNode` does not
track_a_bool_for_the_title's_focus_and_gate_on_it:
  why_not: two signals for one fact. With the caret cleared, `selection !=
    null` already says "the caret is in the body", and a mirrored bool is a
    second source that can disagree with the node it copies
clear_the_caret_with_updateSelectionWithReason:
  why_not: its returned future only ever completes for
    `SelectionUpdateReason.uiEvent` (`editor_state.dart:324-345`), so an
    awaited call with the default reason never returns. Two plain
    assignments have no future to get wrong
disable_the_button_only_while_the_title_has_focus:
  why_not: weighed with the maintainer and rejected. It leaves the button
    live in the state where no caret exists at all, which is where a press
    would act on whatever the body last held
```

# Files to Modify

```yaml
frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:
  - the `_titleFocus` node, its listener, and its disposal
  - `_Header` gains a `focusNode` parameter and gives it to the `TextField`
  - the strip's `ListenableBuilder` listens to the selection as well as the
    document root
  - `_bottomStrip` passes `canFormat`
  - the class doc comment's paragraph on which of the two rows fills the
    strip gains the second half of the rule
frontend/lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart:
  - `canFormat` on the bar, documented the way `readOnly` is
  - `_MarkupButton`'s gate, and its doc comment - it already argues why the
    control is greyed rather than hidden, and now has a second reason to
    name
frontend/test/notes/note_editor_screen_test.dart:
  - the behaviour, driven through the real screen
frontend/test/notes/editor_bottom_bar_test.dart:
  - the bar's own answer to `canFormat`, without a session behind it
  - `showBar`, which constructs the bar and now has to say which it means
frontend/test/notes/button_names_test.dart:
  - the same, where it builds a bar to read its accessible names
frontend/doc/architecture/editor-screen.md:
  - the rule, in the section on the markup row being a peer of the bar
  - a trap for the focus-subtree fact
```

# Task Checklist

1. Establish the baseline: `fvm flutter analyze` and `fvm flutter test`
   before the first edit, so the gate below is about this change.
2. **Write the failing test first**, before any source edit, and watch it
   fail for the right reason: with the strip open, the caret moves from the
   body to the title, and today the strip stays and the body keeps its
   selection. The acceptance criteria ask for a test that fails on today's
   code, and that is only observable before the change exists.
3. Add `_titleFocus` to `_NoteEditorScreenState`, wire it into `_Header`,
   dispose it.
4. Add the focus listener: close the strip, then clear the body's caret.
5. Add `canFormat` to `EditorBottomBar` and gate `_MarkupButton` on it.
6. Pass `canFormat` from `_bottomStrip` and widen the strip's
   `ListenableBuilder` to the merged listenable.
7. Write the rest. Each is a claim, not a recipe:
   - the formatting button is greyed while the caret is in the title, and a
     press on it opens nothing
   - tapping back into the body re-enables the button and does not reopen
     the strip
   - an existing note opens with the button greyed; a note created for the
     screen opens with it live
   - the bar alone greys its markup button on `canFormat: false` and keeps
     the trash's notice on it
8. Update `editor-screen.md`: the rule in the section on the markup row, and
   the trap under the heading **"The editor's focus node covers the title
   too"**, binding
   `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart`.
9. `fvm dart format .`, then run the gate.

# Boundaries

```yaml
- what: MarkupToolbar and everything in it
  why:  what it formats, how it scrolls, its fills, its close button and its
        scrolled-under edge are `F004`'s and are not in question. This task
        only decides when the strip is on screen
- what: _handOffToTheBody, `autoFocus`, and anything that requests focus
  why:  `editor-screen.md` records that the editor's own `autoFocus` is the
        only thing that places the caret and why. The new `FocusNode` is
        read and never driven; no `requestFocus()` may appear in
        `lib/notes/presentation/note_editor/`
- what: `editable`, `disableKeyboardService`, `disableSelectionService`, and
        the `readOnly` and `trashed` gates on every other control
  why:  `B030` owns whether a note that refuses edits has a caret at all,
        and it reverses `B016` to do it. Reaching into it here would settle
        that question in the wrong task.
  not:  this does *not* mean guarding the new rule with `readOnly`. The
        title taking the caret clears it on every note, deliberately - the
        maintainer's reading is that a read-only note should have had no
        caret to clear, which is exactly what `B030` goes on to do. A
        `readOnly` branch here would be a third behaviour to unpick later
- what: the title's own controls - a clear button, the checklist menu
  why:  `F066` owns them, and it is placed after this task. Adding a
        `FocusNode` is the whole of the title's change here
- what: the other controls' gating - `readOnly`, `trashed`, `showHistory`,
        the `SayWhyDisabled` wiring, `_TapNotice`
  why:  the trash's notice and the frozen note's silence are `B016`'s and
        are already tested; `canFormat` is a third reason added beside them,
        not a rewrite of them
- what: a notice on the greyed formatting button when the caret is in the
        title
  why:  the goal says nothing opens. A note frozen by sync is already silent
        for the same reason - there is nothing the user could do about it
        that a notice would offer
- what: `_noteRunsUnderStrip`, `_StripSurface`, `_AboveTheKeyboard`
  why:  `B025` is next door on the strip's chrome and colour; two tasks
        rewriting the same widget is a conflict nobody asked for
```

# Definition of done

```sh
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze                 # no issues
cd frontend && fvm flutter test                    # all green

# the bar learned the third reason, and the screen supplies it
grep -n "canFormat" lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart
grep -n "canFormat" lib/notes/presentation/note_editor/note_editor_screen.dart

# the caret is cleared through the route that leaves the IME alone
grep -n "selectionExtraInfoDoNotAttachTextService" \
  lib/notes/presentation/note_editor/note_editor_screen.dart

# nothing on this screen reaches for focus
grep -rn "requestFocus" lib/notes/presentation/note_editor/   # returns nothing

# the page carries the rule and the trap, and the trap is well formed
grep -n "canFormat" doc/architecture/editor-screen.md
grep -n "The editor's focus node covers the title too" \
  doc/architecture/editor-screen.md
cairn arch check                                   # no findings
```

# Risks

```yaml
- risk: a widget test cannot move focus into the title cleanly, because the
    field sits inside the editor's own gesture handling
  shows_as: the failing-on-today's-code test does not fail, or fails for the
    wrong reason
  note: `IgnoreEditorSelectionGesture` already wraps the header so a tap on
    the title is not read as a gesture on the document, and the suite
    already drives the field (`enterText(theTitle(), ...)`)
- risk: clearing the caret closes something else that reads the selection
  shows_as: a hashtag-picker or checklist test turns red
  note: `HashtagLabelPicker` derives its whole state from the selection, so
    the picker closing when the caret leaves the body is correct rather than
    collateral - but it has to be confirmed rather than assumed
- risk: the merged listenable rebuilds the bottom strip more often
  shows_as: nothing visible; `document.root` already fires on every
    keystroke, so this adds no new cost class
- risk: a version arriving from the account replaces the `EditorState`
    (ADR-0030), and the new one has no selection
  shows_as: the formatting button greys until the body is tapped again
  note: correct under the rule - there is no caret - but it is a behaviour
    change worth a line in the doc rather than a surprise
```
