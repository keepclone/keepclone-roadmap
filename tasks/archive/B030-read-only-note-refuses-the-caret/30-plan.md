# Plan — B030

## Analysis

What the screen does today, all of it in
`frontend/lib/notes/presentation/note_editor/note_editor_screen.dart`:

```yaml
readOnly:
  where: _buildScreen, `(attention?.isFrozen ?? false) || trashedAt != null`
  reach: resolved once and handed to every control on the screen

what read-only takes away today:
  keyboard:  disableKeyboardService: readOnly && _hasASoftKeyboard  (B016)
  editing:   editable: !readOnly
  controls:  greyed, with SayWhyDisabled over the trash's
  popup:     NoteSelectionToolbar drops cut and paste, keeps copy,
             select all and share  (B029)

what it does not take away:
  the caret:  a tap resolves to Selection.collapsed and the service paints it
  the second selection: the title can hold one while the body holds another
```

**The caret.** Neither lever the editor is given reaches it.
`editable: false` does not touch selection at all, and
`disableSelectionService: true` takes the range, the drag handles and the
magnifier with it. What separates them is the gesture: a single tap makes
the collapsed selection (`desktop_selection_service.dart:245` `_onTapDown`,
`mobile_selection_service.dart:727` `_onTapUpAndroid`), while a long press
or a drag makes a range. The package's `registerGestureInterceptor` looks
like the lever for that and is not — the mobile service keeps the
interceptor list and never asks it, which `editor-screen.md` already
records. What is left, and what works on both services, is to refuse the
*value*: a collapsed selection on a note that refuses edits is cleared as it
arrives. Both services listen to `editorState.selectionNotifier` themselves
and drop their painted cursor when it goes null, so nothing else has to be
told.

**The second selection.** The screen keeps one caret in two directions —
`_onTitleFocusChanged` clears the body when the title takes focus, and
`_onBodyCaretChanged` hands focus to the editor when the body takes the
caret. The second one is inert on a read-only note:
`disableKeyboardService: true` builds no `KeyboardServiceWidget`
(`editor.dart:323`), that widget is the only thing `AppFlowyEditor.focusNode`
is passed to, and `editorState.service.keyboardService` is null — so the body
has no focus to take and the title never gives its own up. The first one is
inert too once the title holds focus for good: a focus listener fires on
change, and the title's focus stops changing. Neither direction can be built
on focus here; both have to be built on the two selections themselves.

**Why the title needs no caret work.** `TextField(readOnly: true)` already
paints none — `showCursor = showCursor ?? !readOnly`
(`editable_text.dart:963`) — and stays selectable. The body is being brought
to the same behaviour, not the other way round.

## Implementation Strategy

One widget owns both rules, because they are one property of one note:
**while a note refuses edits, its body holds no caret, and the note holds one
selection.**

```yaml
widget: ReadOnlySelection
file:   frontend/lib/notes/presentation/note_editor/widgets/read_only_selection.dart
takes:  editorState, titleController, enabled (the screen's readOnly), child
rules:
  - a collapsed selection arriving in the body is cleared
  - a selection arriving in the body collapses the title's
  - a range in the title clears the body's selection
disabled: leaves the child untouched and holds no listener, the way
          _TapNotice does, so a live note carries none of this
follows:  the EditorState it is given, moved in didUpdateWidget — a version
          arriving from the account replaces it (ADR-0030)
on flip:  a note that turns read-only under a standing caret loses it
```

It is wired **outside `SelectionActions`**, so its listener is registered
first and the caret is gone before the popup host is asked what to show.

Shapes rejected on the way:

```yaml
disableSelectionService: true:
  why not: takes the range, the handles and the magnifier, so copy, share
           and select all go with it. The maintainer chose the caret only,
           and editor-screen.md already records that constraint

a gesture interceptor:
  why not: the mobile selection service keeps the interceptor list and never
           asks it, so it would pass the widget test — which always builds
           the desktop service — while the device it was written for is
           unchanged

a transparent cursor colour:
  why not: the state still holds a caret, so the popup and every rule read
           off `selection.isCollapsed` go on believing there is one. A
           painted lie, and the acceptance criteria ask for the state

focus, for the one-selection rule:
  why not: there is no focus in the body of a read-only note to move.
           `disableKeyboardService` builds no KeyboardServiceWidget, and
           that is the only thing the editor's focusNode reaches

`_titleFocus.unfocus()`:
  why not: it gives focus to the enclosing FocusScope, which is an ancestor
           of the editor's own node — on desktop that takes Ctrl+C down with
           it. The title's *selection* is what has to go, not its focus

a platform branch:
  why not: a caret means "type here" to a mouse as much as to a finger, and
           the title already refuses one on every platform
```

## Files to Modify

```yaml
frontend/lib/notes/presentation/note_editor/widgets/read_only_selection.dart:
  new. The two rules, and the reasoning for why neither can be built on
  focus

frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:
  wraps the editor in it, outside SelectionActions; the comment on
  `editable: !readOnly` no longer describes what read-only does

frontend/doc/architecture/editor-screen.md:
  the page that states the behaviour being reversed, in four places
  (below)

frontend/test/notes/read_only_selection_test.dart:
  new. The widget on its own, the way raise_keyboard_on_tap_test.dart
  drives its subject with no note and no database

frontend/test/notes/note_editor_screen_test.dart:
  the trashed-note and frozen-note groups, for the behaviour through the
  real screen
```

Documentation, all in `frontend/doc/architecture/editor-screen.md`:

```yaml
- "A note that refuses edits keeps the keyboard down": the paragraph ending
  "`B030` may take the caret from a note that refuses edits; it may not take
  the range selection" becomes what shipped
- the trap "`editable: false` does not keep the IME shut": "a read-only note
  still resolves a tap into a selection" is now true of a range only. The
  trap itself is unchanged and better founded — a long-press range is still
  a non-null selection, which is what keeps `disableKeyboardService`
  load-bearing
- "What a selection in the note offers": a note that refuses edits has no
  caret, so only the range row arises on one
- new section, stating both rules, and recording that Google Keep refuses
  the selection as well and that this app differs deliberately: there is a
  conflict copy here whose text is worth rescuing, and on Android copy is
  the only route off the device. No ADR: this is one screen's behaviour and
  ADR-0024 does not reach it
- new trap on the same page, binding
  `frontend/lib/notes/presentation/note_editor/**`, headed
  "`disableKeyboardService` leaves the body with no focus node" — that
  `AppFlowyEditor.focusNode` reaches `KeyboardServiceWidget` and nothing
  else, so a read-only note has no focus in its body and anything built on
  focus there is silently inert
```

## Task Checklist

1. Establish the baseline: what `fvm flutter analyze` and `fvm flutter test`
   say on the tree before the first edit.
2. Write `ReadOnlySelection` with the three rules above, following the
   `EditorState` it is handed and clearing a standing caret when the note
   turns read-only under it.
3. Wire it into the screen outside `SelectionActions`, and correct the
   comment on `editable: !readOnly`.
4. Prove, in `read_only_selection_test.dart`: a collapsed selection does not
   survive while enabled; a range does; a selection in the body leaves none
   in the title and the reverse; the flip to enabled takes a standing caret
   and leaves a standing range; disabled, nothing is touched; and the
   listener follows a replaced `EditorState`.
5. Prove, through the screen in `note_editor_screen_test.dart`: a tap in the
   body of a trashed note leaves no selection on the `EditorState`; the same
   for a frozen note; the Restore notice still appears on that tap; a note
   the device may write is unchanged.
6. Confirm each of those two sets fails on the tree before step 2 — the
   claim is that they are about this change, not that they pass.
7. The documentation above, in this same pass.
8. The done gate.

## Boundaries

```yaml
disableKeyboardService: readOnly && _hasASoftKeyboard:
  do not touch. Still load-bearing: a long-press range is a non-null
  selection and the keyboard service attaches the IME on any of those.
  Removing it puts an inert keyboard back over a trashed note

disableSelectionService:
  never set. It is the flag this task exists to not use

editable: !readOnly:
  unchanged. Only its comment is wrong

_onTitleFocusChanged, _onBodyCaretChanged, _followTheCaret:
  do not touch. They are the live note's one-caret rule, and a note the
  device may write must behave exactly as it does today

_TapNotice, RaiseKeyboardOnTap, SayWhyDisabled:
  do not touch. The trash's notice is a Listener on pointer-up that never
  reads the selection, and it has to go on firing

NoteSelectionToolbar's entries:
  do not touch `_cutEnabled`, `_copyEnabled`, `_pasteEnabled`,
  `_selectAllEnabled`, `_shareEnabled`. B029's set stands, and the range on
  a read-only note is what it is there for

the title's selectability:
  do not take it. The title of a read-only note stays selectable and
  copyable; only its *standing* selection yields to the body's

a platform branch:
  do not add one. `_hasASoftKeyboard` is not this widget's question

a range in the body:
  never cleared for being read-only. Only the collapsed selection goes, and
  only the title's selection yields to another one
```

## Definition of done

```sh
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze          # no issues
cd frontend && fvm flutter test             # all green

# the editor is wrapped in the new widget
grep -n "ReadOnlySelection" \
  frontend/lib/notes/presentation/note_editor/note_editor_screen.dart

# the constraint this task reverses is no longer claimed
grep -n "may not take the range selection" \
  frontend/doc/architecture/editor-screen.md      # returns nothing

# the new trap reaches the next reader of the screen
cairn context \
  frontend/lib/notes/presentation/note_editor/note_editor_screen.dart \
  | grep "no focus node"

cairn arch check                            # the registries still describe
                                            # the code
```

## Risks

```yaml
re-entrancy:
  clearing the selection from inside a selectionNotifier listener re-enters
  notifyListeners. The claim to hold: a tap on a read-only body terminates —
  the second pass changes nothing

the popup host:
  SelectionActions may see the caret before it is cleared. The claim: no
  selection popup is left standing after a tap on a read-only note

selectionExtraInfo:
  it outlives the caret move that set it (existing trap on the same page).
  Whatever clears the body's selection must not leave a flag standing for
  the next caret move on a note that is restored under the screen

desktop and web lose click-then-Ctrl+A:
  a click no longer gives the editor focus, so the hardware shortcuts are
  unreachable until a drag-select or a right-click. Accepted, and the claim
  to check: a drag-selected run on a read-only desktop note still copies

a replaced EditorState:
  a version arriving from the account swaps it (ADR-0030). A listener left
  on the old one is a leak one way and a silently dead rule the other

the widget test builds the desktop selection service, always:
  so a rule that happens to work only there passes green. The claim to keep
  in view: this one is on the value, not on the gesture, and the value is
  what both services publish

the title on web:
  a readOnly field creates an input connection on web and not on Android
  (`kIsWeb || macOS || !readOnly`). Collapsing the title's selection must
  not be built on that difference
```
