# Result

## Commit

```text
fix(editor): take the caret out of the title when the body takes it back

The one-caret rule ran one way. The title taking focus cleared the body's
selection, and nothing did the reverse -- so a caret the app placed in
the body left Flutter's focus in the title, which went on painting a
cursor of its own beside the real one. On a checklist note that second
cursor sat next to the cross F067 draws on the line the caret is in,
which is the picture this came from.

AppFlowy moves focus to its own node only for a selection that arrives
as a uiEvent, so every programmatic caret move stranded the title --
`+ List item` among them. The screen now closes the loop itself: a
selection arriving while the title holds focus hands focus, and the IME
with it, to the editor. The IME travels too because the extraInfo key
the title set on its way in is still standing at the next caret move and
makes the keyboard service skip its own attach, while the title's field
closes the connection it does hold the moment it loses focus.

With the node honest at both ends it is the whole answer again, so the
clear button over the title stops asking the editor's selection as well.
Also unawaits one subscription cancel in EditorSession: awaited, it made
the swap ADR-0030 performs unreachable from any widget test.

Closes B031
```

## Summary

`_NoteEditorScreenState` gains `_onBodyCaretChanged`, the mirror of
`_onTitleFocusChanged`: a listener on the session's `selectionNotifier` that,
when a non-null selection arrives while `_titleFocus` holds focus, hands focus
and the IME to the editor through the published keyboard service. It follows
the session's `EditorState` the way `_checkedSection` and `_markerTyping`
already do, because a version from the account replaces that object.

Focus is handed **to** the editor rather than taken **from** the title:
`_titleFocus.unfocus()` would give focus to the enclosing `FocusScope`, an
ancestor of AppFlowy's node, whose `_onFocusChanged` then closes the editor's
text input service and drops the keyboard.

With the node honest in both directions, `_ClearTitle` collapses from
`hasFocus && editorState.selection == null` to `hasFocus`, loses its
`editorState` field and drops `selectionNotifier` from its merge.

A reviewer deciding where to look should start at `_onBodyCaretChanged` and
its two published calls, and at the three new traps on `editor-screen.md` —
the second and third are why the shape is not a one-liner.

## Changes

```yaml
frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:
  - _watchedForTheCaret + _followTheCaret(): the EditorState the caret
    listener is registered against, re-pointed from _adoptSession and
    _onSessionChanged, removed in dispose
  - _onBodyCaretChanged(): guarded on a non-null selection and on the
    title holding focus; keyboardService.enable() for the focus and
    .enableKeyBoard(caret) for the IME
  - _ClearTitle: gate is `focusNode.hasFocus`; `editorState` field and
    parameter gone; Listenable.merge is controller + focusNode
  - doc comments on _titleFocus, _onTitleFocusChanged, _ClearTitle and
    _handOffToTheBody, all of which stated the one-way rule

frontend/lib/notes/domain/editor_session.dart:
  - _showWhatArrived no longer awaits _subscription.cancel(), matching
    every other cancel in the class and the trap on testing.md. Awaited,
    it resumed only after the widget test that triggered it had finished

frontend/test/notes/note_editor_screen_test.dart:
  - ArrivingVersionNoteService: announces a version arriving under an
    open session and answers the document read from memory
  - putTheCaretInTheBody(): the plain setter, never a tap
  - 'and none once the body takes the caret back' now asserts the title
    has *no* focus -- the assertion this task reverses
  - four new tests: the hand-off itself; B026's direction unchanged; the
    IME following the caret; a note that refuses edits left as it was;
    a version arriving under the note

frontend/doc/architecture/editor-screen.md:
  - trap "The title's focus node outlives the caret it took" retired
  - three traps in its place: AppFlowy hands focus to itself for one
    class of caret move only; unfocusing the title closes the editor's
    keyboard; selectionExtraInfo outlives the caret move that set it
  - "One caret, not two" now says it runs both ways, what the hand-off
    does about a note that refuses edits, and that the node alone answers
  - the clear-button paragraph reads two objects rather than three
  - the paragraph claiming selectionExtraInfo "clears itself" corrected

frontend/doc/architecture/testing.md:
  - the await-cancel trap now names what it cost in EditorSession
```

## Tests

```text
cd frontend && fvm dart format .        formatted, no source changed
cd frontend && fvm flutter analyze      No issues found!
cd frontend && fvm flutter test         All tests passed! (1968)
                                        baseline was 1963; +5 new, 1 reversed

grep -rn "hasFocus && editorState.selection == null" lib/    nothing
grep -rn "the field keeps focus; it is the caret that moved" test/   nothing
grep -n  "The title's focus node outlives the caret it took"
         doc/architecture/editor-screen.md                    nothing
```

New coverage, all in `note_editor_screen_test.dart`:

```yaml
the body taking the caret takes the title's focus:
  a caret placed the way _addAChecklistLine places one, and the title's
  node reports no focus after it
and none once the body takes the caret back:
  the clear button is gone in the same frame -- the reversed assertion
and the title takes it back when it is tapped:
  B026's direction, unchanged: one caret at each end of the round trip
the keyboard follows the caret out of the title:
  the IME connection belongs to the editor, not the title, after the
  hand-off, and the keyboard is still up
a note that refuses edits is left exactly as it was:
  no keyboard service is built for such a note, so the listener is inert
  and the title keeps its focus -- B030's boundary
a version arriving under the note is followed:
  the swap ADR-0030 performs, then the hand-off on the new state, and
  the old state is not written to
```

**Not checked by hand on a device.** No device is attached in this
environment, so the four device claims in the plan are unverified:

```yaml
- one caret on screen, on a checklist note carrying F067's line cross
- the keyboard stays up across the move, and the next keystroke lands in
  the body
- the '+ List item' row's line can be typed into straight away
- a tap in a body line gives the title up
```

The third is the one no widget test on this host can reach: the test host
builds AppFlowy's desktop selection service, whose tap handling clears the
`selectionExtraInfo` key before the caret comes back, so the stale-key state
that `enableKeyBoard` exists for cannot be reproduced there. It is argued
from the package source in `40-log.md` and on the new trap.

## Documentation

Updated: the three new traps and the reworked one-caret rule on
`editor-screen.md`; the await-cancel trap on `testing.md`; the doc comments
on the four members whose stated rule changed.

Deliberately left alone: no ADR. The decision this implements is `B026`'s,
already recorded, and nothing new was settled with the maintainer during
execution. `_onTitleFocusChanged`'s `selectionExtraInfo` write,
`_addAChecklistLine`, `_handOffToTheBody`, `RaiseKeyboardOnTap`,
`_dropKeyboardConnection`, `canFormat`, the markup strip and `ChecklistMenu`
are untouched, as the plan's boundaries require.

## Follow-up

```yaml
- The device check itself. It is the only thing that reads the picture
  this task is about, and it has not been run.

- `selectionExtraInfo` is never cleared except by
  `updateSelectionWithReason`, so a stale key can silently disable the
  keyboard service for any later caret move on any path. This task works
  around it at the one place it bites. Whether `_onTitleFocusChanged`
  should clear its own key once the title's IME is attached is a question
  of its own.

- `EditorSession._showWhatArrived` has no test of its own. It was
  unreachable from a widget test until this branch, so the swap ADR-0030
  performs -- the document replaced, the transaction stream re-subscribed
  -- is covered only incidentally, by the screen test added here.
