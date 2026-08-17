# Execution prompt — F047

Open a note that was created for the editor with the caret in its body and
the keyboard up. Leave an existing note as it is.

Read first: `10-description.md`, then `30-plan.md`, which names the exact
AppFlowy API and why nothing has to be written by hand. Do not rediscover
it.

## What to change

One argument, in `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart`
at the `AppFlowyEditor` (`:195`):

```dart
autoFocus: widget.justCreated && !readOnly,
```

That is the whole behaviour change. `AppFlowyEditor` places the caret at
the start of the body and the keyboard follows from it — `30-plan.md`
traces the chain.

## What not to do

- No `FocusNode` on the screen, no `requestFocus`, no
  `updateSelectionWithReason` call of our own, and nothing focus-related in
  `_adoptSession`. The editor's own `autoFocus` already survives the screen
  being popped before the session arrives (B007); a hand-rolled focus
  request would not.
- No `autofocus` on the title `TextField` (`_Header`, `:427`), in either
  case.
- Do not touch `EditorSession`. `justCreated` already reaches the screen.
- Do not restructure the widget nesting inside `_buildScreen`. B013 lands a
  wrapper there next.

## Tests

`frontend/test/notes/note_editor_screen_test.dart`, `testWithHarness`,
`package:checks`. Give the local `openEditor` helper a
`bool justCreated = false` parameter and add the four cases listed in
`30-plan.md`. Assert on `editorState.selection` and on
`tester.testTextInput.isVisible`, both of which are reachable on the host.

Leave `test/notes/notes_list_screen_test.dart:52` alone — it is the
existing guard that an untouched new note is still discarded (F006), and it
has to stay green.

## Done when

`fvm flutter analyze` is clean, `fvm flutter test` is green, and
`frontend/doc/architecture/editor-screen.md` says that a note created for
this screen opens focused.
