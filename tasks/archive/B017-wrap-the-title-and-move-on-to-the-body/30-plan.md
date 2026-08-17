# Plan — B017

# Analysis

## 1. Four properties on one `TextField`, and they are one decision

The title is `_Header`'s `TextField`
(`note_editor_screen.dart:678-687`). It takes four properties, and picking
any of them alone gets a different bug:

| Property | Why |
| --- | --- |
| `maxLines: null` | Wraps instead of scrolling sideways. No cap: the header rides in the same scroll container as the body, so a tall title pushes the body down and scrolls away with it. |
| `keyboardType: TextInputType.text` | Not the default the wrap would otherwise pick. `TextField` derives the type from `maxLines` (`text_field.dart:343-344`), and `multiline` is what sets Android's multi-line input flag, on which the IME shows its Enter key and ignores the requested action. |
| `textInputAction: TextInputAction.next` | `EditableText` otherwise derives the action from the keyboard type (`editable_text.dart:5054-5058`): `done` today, `newline` after the wrap. Flutter's assertion forbids only the reverse pair — a `newline` action on a `text` keyboard (`text_field.dart:336-342`) — so `next` is available here. |
| `onEditingComplete` | The default for `next` is `focusNode.nextFocus()` (`editable_text.dart:3658-3661`), a walk of the focus tree that places no caret in the document. |

`onEditingComplete` **replaces** the default branch wholesale
(`editable_text.dart:3624-3640`), including its `clearComposing()`, and
losing focus does not clear it either — `_handleFocusChanged` only closes
the input connection. So the callback clears the composing region itself,
or a half-typed IME composition stays underlined on a field nobody is in.

That is also why the callback must be supplied on a read-only note rather
than omitted: `null` does not mean "do nothing", it means `nextFocus()`.
A read-only `TextField` still holds an input connection on web and macOS
(`editable_text.dart:2483-2484`), so an action can still arrive there. The
callback is supplied always and returns early when the note refuses edits.

**One consequence outside the scope, and it is an improvement.** A
single-line field selects all its text when it gains focus on desktop and
web (`editable_text.dart:4645-4657`); a multi-line one puts the caret at the
end instead. Tapping a title on Linux and on web stops selecting the whole
of it.

## 2. The handoff is the call `autoFocus` already makes

`AppFlowyEditor._autoFocusIfNeeded` is
`editorState.updateSelectionWithReason(selection, reason:
SelectionUpdateReason.uiEvent)` (`editor.dart:360-372`), and the `uiEvent`
reason is load-bearing twice over. It is the branch the keyboard service
reads to call `focusNode.requestFocus()`
(`keyboard_service_widget.dart:218-222`) — which is what takes focus off the
title — and it attaches the IME on the way, so the keyboard is never asked
for separately. It applies no transaction, so `F006` is untouched: a new
note handed off to and then backed out of is still empty and still
discarded.

The order works out and is worth knowing. The selection is assigned first
and `requestFocus` scheduled after it, so the editor's IME client is the
current one by the time Flutter applies the focus change and the title's
`EditableText` closes its own connection — and `TextInputConnection.close()`
is a no-op once it is not the current client. The keyboard does not blink.

**Where the end of the body is.** `editorState.getLastSelectable()` returns
the last selectable node with its `BlockComponentSelectable`, whose
`end(node)` is `Position(path: node.path, offset: node.delta?.length ?? 0)`
(`block_component_service.dart:52-65`). That pair is AppFlowy's own
definition of the end of a document — `selectAllCommand` and
`moveCursorBottomCommand` both use it — so a divider or an image as the last
block answers correctly instead of throwing. It returns null only for a
document with no nodes, which `EditorSession.open` cannot produce
(`editor_session.dart:70-74`), and the null is still handled.

## 3. Scrolling to the bottom, and why the extent is the right target

Settled with the user (`10-description.md`). `editorState.scrollableState`
is the `ScrollableState` of the one list the whole note is rendered in, set
by the editor as soon as that list builds, and it is the same handle
AppFlowy's own mobile scroll service reads `maxScrollExtent` from. So the
scroll is `position.jumpTo(position.maxScrollExtent)` and nothing more: on a
note too short to scroll the maximum extent is zero and nothing moves.

It goes **after** the selection call is awaited. `updateSelectionWithReason`
with `uiEvent` completes in a post-frame callback, so awaiting it is what
puts the scroll after the frame that laid the caret out.

`_readScrollExtent` sees the jump as an ordinary scroll notification and
paints the bottom strip's surface accordingly; nothing there changes.

## 4. What a widget test can and cannot see

- **Can:** `maxLines`, `keyboardType` and `textInputAction` on the built
  `TextField`; the caret after `tester.testTextInput.receiveAction(
  TextInputAction.next)`; the document unchanged by the handoff; the
  scroll offset; a title with a newline in it rendering and persisting.
- **Cannot:** which key the IME actually draws, and whether a hardware
  Enter reaches `performAction` — that is the engine's text input plugin,
  not Flutter's shortcut table. Both are the device check.

# Implementation Strategy

**The title's properties and its callback go on `_Header`.** It gains one
parameter, `onMoveToBody` (`VoidCallback?`, null exactly when the note
refuses edits), and passes

```dart
onEditingComplete: () {
  titleController.clearComposing();
  onMoveToBody?.call();
},
```

alongside the three properties from Analysis §1. The `_Header` docstring
gains why the title wraps without a cap and why the action key is `next`.

**The handoff is one private top-level function** in
`note_editor_screen.dart`, beside `_hasASoftKeyboard`:

```dart
Future<void> _handOffToTheBody(EditorState editorState) async { ... }
```

It takes the `EditorState` rather than the `EditorSession` because a version
arriving from the account swaps that state, and reading it at the call site
is what keeps the handoff pointed at the document on screen. It stays in
presentation: placing a caret and scrolling are not the session's job, and
`EditorSession` owns a lifetime rather than a viewport.

The call site is `header: _Header(..., onMoveToBody: readOnly ? null : () =>
unawaited(_handOffToTheBody(session.editorState)))` — `unawaited` because
`unawaited_futures` is on and the callback is a `VoidCallback`.

# Files to Modify

- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` —
  `_Header` gains `onMoveToBody` and the four `TextField` properties;
  `_handOffToTheBody` is added; the editor's `header:` passes the callback.
- `frontend/test/notes/note_editor_screen_test.dart` — a new group for the
  title, per the checklist.
- `frontend/doc/architecture/editor-screen.md` — the title is described as
  wrapping and as handing off; **"Nothing here requests focus by hand"**
  (:93-102) gains its one exception, named as such, with the three
  properties it does not cost; **"The title is never the autofocus target"**
  (:105) stays true and stands beside it.
- `frontend/doc/architecture/things-that-bit-us.md` — one entry for the
  `maxLines` → `keyboardType` → `textInputAction` chain and Android's
  multi-line flag; a second only if the device check turns something up.

# Task Checklist

1. `_Header`: the four properties, `onMoveToBody`, the docstring.
2. `_handOffToTheBody`: `getLastSelectable()` → `end(node)` →
   `updateSelectionWithReason(..., uiEvent)`, awaited, then
   `scrollableState?.position.jumpTo(maxScrollExtent)`. Null-safe at both
   ends.
3. Wire it from the editor's `header:`, null when `readOnly`.
4. Tests, in the existing `note_editor_screen_test.dart` (`openEditor`,
   `caretIn` and `bodyOf` are already there):
   - the field advertises `maxLines: null`, `keyboardType:
     TextInputType.text` and `textInputAction: TextInputAction.next`;
   - on a note whose body holds text, the `next` action leaves the caret at
     the end of the last node — not at `[0], 0`;
   - on an empty body, the same action leaves it at the document's only
     position;
   - the handoff writes nothing: the stored document JSON and the note's
     `updatedAt` are unchanged across it, which is the `F006` guarantee;
   - a title carrying `'a\nb'` reaches `updateTitle` and comes back out of
     `NoteService` with the newline intact;
   - on a trashed note the action moves no caret and the title stays
     `readOnly`;
   - on a note long enough to scroll, the handoff ends at
     `maxScrollExtent`; on a short one the offset does not move.
5. `fvm dart format .`, `fvm flutter analyze`, `fvm flutter test`.
6. Documentation, per Files to Modify.
7. Device check, and record it in `50-result.md`: the soft keyboard draws a
   next arrow rather than a checkmark or a return key; pressing it lands the
   caret in the body with the keyboard still up; on a long note the end of
   the body is on screen afterwards.

# Risks

- **The Android IME is the one thing the suite cannot prove.** The
  `text` keyboard type is the pairing chosen to keep the multi-line flag
  off; if the device still draws a return key, the next thing to try is
  `TextInputType.multiline` with the explicit `next` action, not a retreat
  from the wrap. Whatever the answer, it belongs in
  `things-that-bit-us.md`.
- **The maximum extent is an estimate away from the ends.** The note is
  rendered in a `ScrollablePositionedList` whose total extent is estimated
  (`editor-screen.md`), so a single jump from the top of a very long note
  may land near the bottom rather than on it, with the position settling
  afterwards. Check it on a long note; if it lands short, jump again from a
  post-frame callback rather than reaching for a scroll controller the
  screen does not own.
- **Hardware Enter is the engine's decision, not Flutter's.** Flutter's
  shortcut table maps Enter to `DoNothingAndStopPropagationTextIntent`; what
  turns it into `performAction` is the platform's text input plugin reading
  the configured input type. It follows from the same `text` keyboard type
  the soft key does, which is why one check covers both — but check it on a
  desktop build as well as on the phone.
- **A newline in the title is preserved, never produced.** Nothing in this
  task may rewrite or strip one, and nothing may make the field able to type
  one. If a test needs a title with a break in it, write it through
  `NoteService`.
