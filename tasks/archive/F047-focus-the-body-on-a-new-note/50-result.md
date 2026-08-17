# Result — F047

## Commit

```text
feat(editor): open a new note with the caret already in it

Creating a note landed in an editor with nothing focused and no
keyboard, so the user had to tap before typing the thing they had
just asked to write. `justCreated` already told the screen which
case it was in; it now decides where the screen opens as well as
whether an untouched note is discarded.
```

## Summary

A note created *for* the editor opens with the caret at the start of its
body and the soft keyboard up. An existing note opens as it did: nothing
focused, no keyboard. A note that refuses edits — frozen by sync, or in the
trash — focuses nothing whatever it was opened with.

The behaviour is one argument. `AppFlowyEditor` places the selection from a
post-frame callback in its own `initState`, guarded by `editable`, and the
keyboard follows from the `uiEvent` reason that update carries. No
`FocusNode`, no `requestFocus`, no `updateSelectionWithReason` of ours.

## Changes

- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart`
  - `autoFocus: widget.justCreated && !readOnly` on the `AppFlowyEditor`.
    The `!readOnly` is belt and braces — the editor's own guard already
    requires `editable` — but it says the intent at the call site.
  - Two sentences on the `justCreated` dartdoc: the flag now carries where
    the screen opens as well as the discard.
- `frontend/test/notes/note_editor_screen_test.dart`
  - `openEditor` takes `bool justCreated = false`; existing call sites are
    unchanged in behaviour.
  - A `caretIn(tester)` helper, and a `where a note opens` group of four.
- `frontend/doc/architecture/editor-screen.md`
  - A section on what opens focused, why `justCreated` carries it, and why
    the screen requests no focus by hand.

Not touched, deliberately: `EditorSession`, the title `TextField`, and the
widget nesting in `_buildScreen` — B013 lands a wrapper there next.

## Tests

`fvm flutter test` — 812 tests, all passing.

Four new cases, all driving the screen and asserting on where focus is:

1. *a note created for this screen opens in its body* — selection is
   `Selection.single(path: [0], startOffset: 0)`, `testTextInput.isVisible`.
2. *an existing note opens as something to read* — selection null, keyboard
   not visible.
3. *a note frozen by sync focuses nothing, however opened* — quarantined
   with `justCreated: true`; selection null, keyboard not visible.
4. *the title is never what opens focused* — the header field's `autofocus`
   is false while the body holds the caret.

`test/notes/notes_list_screen_test.dart` stays green, so F006 still discards
an untouched new note: placing a selection applies no transaction, so
nothing is written and nothing is queued.

The four were mutation-checked — with `autoFocus: false` substituted for the
real argument, cases 1 and 4 fail. They fail for the absence of this change
rather than passing regardless of it.

`fvm flutter analyze` is clean.

## Documentation

`frontend/doc/architecture/editor-screen.md` — new section, "A new note
opens focused; an existing one opens to be read". It records the three
properties that come free from the editor's own autofocus and would have to
be rebuilt by a hand-rolled `FocusNode`, because that is the part most
likely to be rediscovered and "fixed" later.

No ADR is affected: nothing here changes what the server sees, what is
stored, or how a version arriving under a live editor is handled.

## Follow-up

- **B013** owns focus *on a tap* and adds a wrapper around the same editor.
  Its empty-note case is the state this task creates. Nothing here
  anticipates it.
- `fvm dart format .` reformats
  `lib/notes/presentation/notes_list/notes_list_screen.dart`, which this
  task did not touch — pre-existing drift in `_announceDiscard`. Reverted
  here to keep the diff to the task; it wants its own one-line commit.
