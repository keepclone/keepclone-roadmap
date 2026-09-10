# Plan

# Analysis

## What the screen does today

```yaml
note_editor_screen.dart:145:   _titleFocus, the screen's own node
note_editor_screen.dart:182:   _titleFocus.addListener(_onTitleFocusChanged)
note_editor_screen.dart:246:   _onTitleFocusChanged - title takes focus ->
                               clear the body's selection, through
                               selectionExtraInfoDoNotAttachTextService so
                               the IME the title is attaching is not closed
note_editor_screen.dart:767:   canFormat: editorState.selection != null
note_editor_screen.dart:1043:  _handOffToTheBody - uiEvent
note_editor_screen.dart:673:   _addAChecklistLine - restores the caret with
                               the plain setter, in a post-frame callback
note_editor_screen.dart:1455:  _ClearTitle listens to
                               [controller, focusNode, selectionNotifier]
note_editor_screen.dart:1459:  ... and gates on
                               hasFocus && editorState.selection == null
```

Only `_ClearTitle` reads the pair. Nothing else on the screen asks the
title's node at all — `canFormat` and the markup strip go to
`editorState.selection`, and the checkbox menu goes to the document root.

## What the package does

```yaml
keyboard_service_widget.dart:201  _onSelectionChanged
  :205   returns early when selectionExtraInfo carries
         selectionExtraInfoDoNotAttachTextService == true
  :218   attaches the text input service for a non-null selection
  :221   focusNode.requestFocus(), but only when
         editorState.selectionUpdateReason == SelectionUpdateReason.uiEvent
keyboard_service_widget.dart:313  _onFocusChanged
         when *its own* node loses focus: clears the selection unless the
         new primary focus is its parent, and calls
         textInputService.close() unconditionally off web
keyboard_service.dart:22          enable() is published, and is
                                  focusNode.requestFocus()
```

Measured with a throwaway widget test during preparation:

```text
editorState.selection = Selection.collapsed(...)   title hasFocus = true
updateSelectionWithReason(..., uiEvent)            title hasFocus = false
                                                   primary = 'keyboard service'
```

Two things follow. The package already performs exactly the focus move
this task wants, for one class of selection change — so the target state
is one it produces and handles itself, not a new one. And the paths that
strand the title are the ones that do not use `uiEvent`, of which
`_addAChecklistLine` is the app's own.

# Implementation Strategy

**The mirror of `_onTitleFocusChanged`.** A listener on
`editorState.selectionNotifier`: when a selection arrives while
`_titleFocus.hasFocus`, hand focus to the editor.

**Hand focus *to the editor*, never take it *from the title*.** This is
the load-bearing half of the strategy and the reason the shape below is
not a one-liner:

```yaml
rejected: _titleFocus.unfocus()
  why: UnfocusDisposition.scope gives focus to the enclosing FocusScope,
       which is an ancestor of AppFlowy's node - so its _onFocusChanged
       sees itself unfocused and runs textInputService.close(). The
       keyboard drops under the user mid-caret-move, which is the failure
       three traps on editor-screen.md are already about.
chosen: editorState.service.keyboardService?.enable()
  why: published API, resolves through the accessor _dropKeyboardConnection
       already uses, and lands focus on the same node the package's own
       uiEvent path lands it on - so nothing downstream sees a state the
       package does not already produce.
```

**Guarded on the title, so it is inert everywhere else.** The listener
returns unless the selection is non-null *and* the title currently holds
focus, which is also what makes a loop impossible: once focus has moved,
the guard is false.

**It follows the `EditorState`, because that object is replaced.** A
version arriving from the account swaps the whole state
(`ADR-0030`), which `_onSessionChanged` already handles for `_reorder`,
`_checkedSection` and `_markerTyping`. The selection listener joins that
set rather than being registered once in `_adoptSession`.

**The gate collapses.** With the node honest, `_ClearTitle`'s
`hasFocus && selection == null` becomes `hasFocus`, its `editorState`
field goes, and `selectionNotifier` leaves its `Listenable.merge` — the
node it now reads is the thing that moves. `_Title` keeps its
`editorState` for the checkbox menu and the document-root builder.

**Shapes rejected on the way:**

```yaml
showCursor: editorState.selection == null on the title's TextField
  fixes the picture and nothing else. A focused field still owns
  Flutter's text-editing actions, so a hardware keyboard's arrows and
  Home/End would drive an invisible caret in the title, and hasFocus
  would still be the wrong answer for the next control to ask. It also
  cannot deliver the fifth acceptance criterion.
passing a FocusNode of the screen's own to AppFlowyEditor
  gives the screen a second node to own and dispose for no gain: the
  published keyboardService already reaches the one the editor built.
doing this in _addAChecklistLine, where the stranding is provable
  fixes one caller. The rule is about the screen, not about that row.
```

# Files to Modify

```yaml
frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:
  the selection listener and its registration; _ClearTitle's gate,
  its editorState field and its Listenable.merge; the doc comments on
  _titleFocus, _onTitleFocusChanged and _ClearTitle, which all state
  the old rule

frontend/test/notes/note_editor_screen_test.dart:
  'and none once the body takes the caret back' asserts the title keeps
  focus, with a `because:` saying so - that assertion is what this task
  reverses. Plus the new coverage below.

frontend/doc/architecture/editor-screen.md:
  the trap "The title's focus node outlives the caret it took" is retired;
  the clear-button paragraph says two things rather than three; the
  "One caret, not two" rule says it now runs both ways; and the surprise
  this task found gets a trap of its own.
```

# Task Checklist

1. Establish the baseline: `fvm flutter analyze` and `fvm flutter test`
   green before the first edit, and the grep lines under *Definition of
   done* recorded as they answer today.
2. Add the selection listener to `_NoteEditorScreenState`, guarded on a
   non-null selection and on `_titleFocus.hasFocus`, handing focus over
   through the published keyboard service.
3. Register it against the session's `EditorState` in `_adoptSession`, move
   it with the state in `_onSessionChanged`, and remove it in `dispose` —
   the way `_checkedSection` and `_markerTyping` are already followed.
4. Collapse `_ClearTitle` to the node: gate on `hasFocus`, drop the
   `editorState` field and the `selectionNotifier` from its merge, and
   stop passing it from `_Title`.
5. Rewrite the three doc comments that state the old rule
   (`_titleFocus`, `_onTitleFocusChanged`, `_ClearTitle`).
6. Turn the reversed test into its opposite, and cover the claims below.
7. Retire the trap on `editor-screen.md` and write down what replaced it:
   that AppFlowy hands focus to itself only for a `uiEvent` selection, and
   that unfocusing the title closes the editor's IME.
8. Run the done gate.
9. Check it by hand on a device, against the four device claims below.

## What the tests have to prove

Claims, not recipes — the mechanism is whoever writes them:

```yaml
- the title's node reports no focus once the body holds the caret,
  for a selection placed the way `_addAChecklistLine` places one
- the clear button is gone in the same frame
- the title tapped while the body holds the caret still clears the
  body's selection (`B026` unchanged)
- a session whose EditorState is replaced still gives the title up on
  the new state, and does not hold the old one
```

## What only the device can prove

```yaml
- one caret on screen, on a checklist note carrying F067's line cross
- the keyboard stays up across the move, and the next keystroke lands
  in the body
- the '+ List item' row's line can be typed into straight away
- a tap in a body line gives the title up
```

# Boundaries

```yaml
_titleFocus.unfocus():
  never. AppFlowy's keyboard service closes its text input service when
  its own node loses focus (keyboard_service_widget.dart:313), and the
  enclosing FocusScope is not one of its descendants.

_onTitleFocusChanged:
  its selectionExtraInfoDoNotAttachTextService write stays exactly as it
  is. That key is what keeps clearing the body's caret from closing the
  IME the title is at that moment attaching, and this task adds the other
  direction rather than editing this one.

_addAChecklistLine:
  untouched. Its plain setter and its post-frame restore are F067's
  answer to a trap of their own ("A touch in the editor's footer drops
  the note's caret"), and the new listener covers that path from the
  screen without it changing.

_handOffToTheBody:
  untouched. Its uiEvent already moves focus; it is not the broken path.

RaiseKeyboardOnTap and _dropKeyboardConnection:
  untouched. B013's keyboard behaviour is not this task's.

canFormat, the markup strip, ChecklistMenu:
  untouched. They read the selection or the document root and are
  already right.

disableKeyboardService, editable, and anything about a note that
refuses edits:
  B030's, not this one's. This task must behave identically on a
  read-only note before and after.

AppFlowyEditor's focusNode parameter:
  stays unpassed. The screen does not own the editor's node.
```

# Definition of done

```sh
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze          # no issues
cd frontend && fvm flutter test             # all green

# the gate collapsed
cd frontend && grep -rn "hasFocus && editorState.selection == null" lib/
# returns nothing

# the reversed assertion is gone from the suite
cd frontend && grep -rn "the field keeps focus; it is the caret that moved" test/
# returns nothing

# the trap is retired rather than left standing
cd frontend && grep -n "The title's focus node outlives the caret it took" \
  doc/architecture/editor-screen.md
# returns nothing
```

By hand, on a device, against the four device claims above. It is the
only check that reads a picture, and the defect is a picture.

# Risks

```yaml
- risk: the listener is registered before AppFlowy's, so focus is
    requested before the IME is attached for that selection.
  shows_as: the keyboard dropping, or failing to come up, when the caret
    moves from the title to the body on a device.

- risk: the device reading and the package source disagree about whether
    a *tap* in a body line strands the title. If the fix appears to change
    nothing for that path, the honest conclusion is that the path was
    never broken - not that the fix failed.
  shows_as: the by-hand check finding the tap already correct and only
    the '+ List item' route changed.

- risk: the EditorState is replaced under the screen and the listener is
    left on the old notifier - a leak one way, a silent regression the
    other.
  shows_as: the title keeping its cursor after a remote version lands on
    an open editor.

- risk: collapsing the gate removes the second reader of "the caret is
    elsewhere". A future caret path that stops moving focus brings the
    clear button back with nothing to catch it.
  shows_as: nothing automatic, which is why the rule goes on the trap
    page rather than only into the code.
```
