# Execution prompt — B017

Read `10-description.md` and `30-plan.md` first. The route is settled
against the pinned Flutter 3.32.0 and `appflowy_editor` 6.2.0 sources; do
not re-derive it from the packages.

One defect in the note editor's title, with two halves:

1. A long title scrolls sideways on one line instead of wrapping.
2. The keyboard's key ends the edit instead of moving on to the body.

## What to build

**Let the title wrap, and ask for the right key.** The title `TextField` in
`_Header` (`note_editor_screen.dart`) takes `maxLines: null`,
`keyboardType: TextInputType.text`, `textInputAction: TextInputAction.next`
and an `onEditingComplete`. All four, and none of them is optional —
`30-plan.md` §1 has what each one is there to stop. There is no line cap:
the title rides in the same scroll container as the body.

**Hand off to the end of the body.** `onEditingComplete` clears the
composing region and calls one private function that places a collapsed
selection at `getLastSelectable()`'s `end(node)` with
`SelectionUpdateReason.uiEvent`, awaits it, then scrolls the note to
`maxScrollExtent` through `editorState.scrollableState`. The `uiEvent`
reason is what carries focus and the keyboard, and what keeps the move out
of the document's transactions. `30-plan.md` §2 and §3.

## Rules

- Scope is the editor's title. The note card's wrapping title is `F054`'s
  and shares no code with this.
- **The handoff must apply no transaction.** `F006` — a new note nobody
  typed into is still empty and is still discarded on the way out — is an
  acceptance criterion, not a side effect to check later.
- A newline already in the title renders and survives untouched. Nothing
  rewrites or strips one, and nothing makes the field able to type one.
- A read-only note keeps its read-only title, and the action does nothing.
  Supply the callback and return early — a null `onEditingComplete` is not
  "do nothing", it is Flutter's `nextFocus()`.
- Nothing else about the title's string changes: the same text reaches
  `updateTitle`, the record, the card and the title sort.
- `fvm dart format .`, `fvm flutter analyze` clean and `fvm flutter test`
  green before you are done.

## Verifying

The suite can see what the field advertises, where the caret lands, that
nothing was written and where the scroll ended. It cannot see which key the
IME draws or whether a hardware Enter reaches `performAction` — those are
the engine's, so check them by hand on a device and on a desktop build, and
say in `50-result.md` which checks you ran.

## Documentation

`frontend/doc/architecture/editor-screen.md` states that **nothing on this
screen requests focus by hand**, and lists three properties that come free
with that. This task is the first deliberate move of focus and must leave
all three standing: say so there, as an exception with its reason, rather
than deleting the paragraph. The title's own description in the same file
changes with it, and the `maxLines` → `keyboardType` → `textInputAction`
chain belongs in `things-that-bit-us.md`. `30-plan.md` lists both.
