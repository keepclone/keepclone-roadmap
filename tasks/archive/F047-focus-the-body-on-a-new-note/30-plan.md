# Plan — F047

## Analysis

### How the editor takes focus, and how the keyboard follows

`appflowy_editor` is pinned at **6.2.0** (`frontend/pubspec.lock`). Paths
below are relative to `~/.pub-cache/hosted/pub.dev/appflowy_editor-6.2.0/`.

`AppFlowyEditor` already has the flag this task needs:

- `lib/src/editor/editor_component/service/editor.dart:151` —
  `final bool autoFocus` (default `false`).
- `:156` — `final Selection? focusedSelection`, "only works when
  [autoFocus] is true".
- `:259-262` — `initState` registers a **post-frame** callback calling
  `_autoFocusIfNeeded()`.
- `:360-371` — `_autoFocusIfNeeded()`:

  ```dart
  if (widget.editable && widget.autoFocus) {
    editorState.updateSelectionWithReason(
      widget.focusedSelection ?? Selection.single(path: [0], startOffset: 0),
      reason: SelectionUpdateReason.uiEvent,
    );
  }
  ```

  The default is exactly this task's target — the start of the first
  paragraph — so `focusedSelection` stays unset.

The soft keyboard is not a second thing to ask for; it follows from the
`uiEvent` reason:

- `EditorState.selection=` assigns `selectionNotifier`
  (`lib/src/editor_state.dart:154-165`).
- `KeyboardServiceWidgetState._onSelectionChanged`
  (`lib/src/editor/editor_component/service/keyboard_service_widget.dart:201-231`)
  listens on that notifier. For a non-null selection it calls
  `_attachTextInputService(selection)` — which reaches
  `TextInputConnection.show()` — and, because the reason is `uiEvent`,
  `focusNode.requestFocus()` (`:220-222`).

So one argument buys both acceptance criteria, on every platform, with no
focus code in this repo.

### Why this is safe against the screen's own hazards

- **read-only** (`note_editor_screen.dart:158`): `_autoFocusIfNeeded`
  requires `widget.editable`, and the screen already passes
  `editable: !readOnly` (`:198`). Passing `!readOnly` in `autoFocus` too is
  belt and braces, and says the intent at the call site.
- **B007, the session arriving after a pop**: `AppFlowyEditor` is built
  inside the `FutureBuilder` (`:144-152`), so a screen popped before the
  session lands never builds one and nothing asks for focus. The post-frame
  callback belongs to the editor's own `State`, not to ours.
- **A version arriving from the account**: `EditorSession._showWhatArrived`
  swaps the whole `EditorState`, which reaches the editor through
  `didUpdateWidget` — and `_autoFocusIfNeeded` is called from `initState`
  only (`editor.dart:259`). A remote version cannot steal the caret.
- **F006, discarding an empty new note**: placing a selection applies no
  transaction, so `EditorSession._onTransaction` never fires, nothing is
  written, and `endSession(discardIfEmpty: true)` still discards. The
  existing guard is `test/notes/notes_list_screen_test.dart:52`.

### Relationship to B013

B013 adds a wrapper widget around the same `AppFlowyEditor` for the
keyboard-on-tap fix. It is sequenced after this task purely so the two
edits to `_buildScreen` do not collide, and because its empty-note case is
the state this task creates. Nothing here should anticipate it: this task
owns *focus on open*, B013 owns *focus on a tap*.

## Implementation Strategy

One line, then tests. No new file, no new class, no change to
`EditorSession`.

## Files to Modify

- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` —
  `autoFocus: widget.justCreated && !readOnly` on the `AppFlowyEditor`
  (`:195-206`).
- `frontend/test/notes/note_editor_screen_test.dart` — `justCreated` on the
  local `openEditor` helper (`:114-122`), plus the tests below.
- `frontend/doc/architecture/editor-screen.md` — two sentences: a note
  created for this screen opens with the caret in its body, an existing one
  opens as something to read; `justCreated` now carries both that and the
  discard.

## Tests

All in `frontend/test/notes/note_editor_screen_test.dart`, with
`testWithHarness` and `package:checks`. `openEditor` already ends in
`pumpAndSettle`, which is what runs the editor's post-frame autofocus.
Reach the state the way the file already does:
`tester.widget<AppFlowyEditor>(find.byType(AppFlowyEditor)).editorState`
(`:338`).

1. **"a note created for this screen opens with the caret in its body"** —
   `justCreated: true`;
   `check(editorState.selection).equals(Selection.single(path: [0], startOffset: 0))`
   and `check(tester.testTextInput.isVisible).isTrue()`.
2. **"an existing note opens as something to read"** — `justCreated: false`;
   selection `isNull()`, `isVisible` `isFalse()`.
3. **"a note frozen by sync focuses nothing, however it was opened"** —
   `quarantineTheNote(harness, note.id)` (helper at the top of the file)
   with `justCreated: true`; selection `isNull()`, `isVisible` `isFalse()`.
4. **"the title is never what opens focused"** — with `justCreated: true`,
   `check(tester.widget<TextField>(find.byType(TextField).first).autofocus)
   .isFalse()` alongside the body's caret from (1).

`Selection` has value equality (`lib/src/core/location/selection.dart:57`),
so `equals` is right here and no `deepEquals` is needed.

## Task Checklist

1. Add `autoFocus: widget.justCreated && !readOnly` to the `AppFlowyEditor`.
2. Extend `openEditor` with `bool justCreated = false`.
3. Write the four tests above.
4. `fvm flutter test` — the whole suite, `notes_list_screen_test.dart`
   included, so F006 is seen to still hold.
5. `fvm dart format .` and `fvm flutter analyze`.
6. Update `frontend/doc/architecture/editor-screen.md`.

## Risks

- **A post-frame autofocus needs a pump.** A test that asserts straight
  after `pumpWidget` sees no selection. `openEditor` settles, so use it.
- **`autoFocus` is read once.** If a frozen note is later unfrozen, the
  body does not focus itself. That is correct — the user is reading by
  then — but do not "fix" it with a `didUpdateWidget` of our own.
- **Nothing else may become autofocused.** Adding `autofocus: true` to the
  title would satisfy the keyboard half of the criteria and violate the
  third one.
