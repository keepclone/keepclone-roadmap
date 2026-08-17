# Analysis

Position 28 of 34 in the v1 execution order.

Finishes labels, which are otherwise nearly done, and needs both F003's more
menu and T011's matching rule to exist first. Both are `done`.

Two pieces, and they meet only at `EditorSession`: where the note's labels
render, and how one is attached without leaving the body.

## What exists

`LabelChipInput` sits between the title and the body of
`NoteEditorScreen`, above a `Divider`, inside the screen's own `Column` — so
it is pinned above the body rather than below it, and it carries an "Add
label" text field, which is exactly the field the task says should not be
there by default. `EditorBottomBar`'s more menu already routes to
`LabelsScreen.select(noteId:)`, and `EditorSession.addLabelNamed` already
turns a typed name into an attached id through `LabelService.idForName`.

## What the editor gives us

`AppFlowyEditor` takes `header` and `footer` widgets, and
`PageBlockComponent` renders them as the first and last items of the same
`ScrollablePositionedList` that holds the document's nodes, each wrapped in
`IgnoreEditorSelectionGesture`. Putting the labels in `footer` is therefore
the literal acceptance criterion, with no scroll plumbing of our own.

Consequence the criterion does not state but forces: once the labels are
inside the editor's scroll container, the screen's `Column` +
`Expanded(AppFlowyEditor)` has nothing left below the editor, and a title
pinned above an independently scrolling body is the wrong half of the same
decision. The title and the attention strip move into `header`.

## What drives the picker

`selectionNotifier` is the signal. `EditorState.apply` ends by assigning
`selection`, and `PropertyValueNotifier` fires on every assignment rather
than only on a change, so every transaction and every caret move reaches a
listener. `frontend/doc/architecture.md` already records this for the markup
toolbar.

Deriving the picker's state from `(document, caret)` on every such fire —
rather than opening it from a `CharacterShortcutEvent` on `#` — is what makes
the rest fall out:

- **`#` mid-word** is a property of the text, checked in one pure function.
- **Dismissal** is the same function returning null: a space ends the token,
  deleting the `#` ends it, moving the caret away ends it, and AppFlowy's
  own Escape binding sets `selection = null`, which ends it too.
- **Testability**: the whole path is drivable from a bare `EditorState`, with
  no IME deltas to simulate.

It needs one piece of state of its own, `_dismissed`: after a completion the
text reads `#Work` with the caret at its end, which is a valid hashtag the
recomputation would immediately reopen the card on.

AppFlowy's own `slashCommand`/`SelectionMenu` is not a candidate: it returns
false on mobile outright, and `SelectionMenuItem` models a choice as a block
insertion.

# Implementation Strategy

Bottom-up, so each layer is testable before the one above it exists.

1. **The shared filtering rule.** `nameContains(name, query)` in
   `core/util/name_order.dart`, folding both sides through the same private
   `_fold` that `compareNames` and `namesMatch` use. `labels_screen.dart`'s
   `toLowerCase().contains` switches over to it — the second filtering rule
   is the drift T011 exists to remove.
2. **The token.** `notes/domain/label_hashtag.dart`: a `LabelHashtag`
   (`start`, `query`) and `labelHashtagAt(text, caret)`, a pure rule over
   text, plus `hashtagUnderCaret(editorState)` returning a `LocatedHashtag`
   — the rule's answer and the node path it was found at. The located form
   exists because a card outlives the frame that opened it: both the host
   and the completion need to name *that* hashtag, not whatever the caret
   is in when a row is tapped.
3. **What to offer.** `LabelIndex.matching(query)` and
   `LabelIndex.nameToCreate(query)`. Both live there because the index is
   already the one place that decides label order and name identity, and a
   picker that sorted or matched for itself would be a second such place.
4. **What a choice does.** `EditorSession.completeHashtag(located, name)` —
   the session owns both the `EditorState` the text is in and the label
   attachment, and this is one act across the two. It writes nothing if the
   paragraph no longer reads what the card described.
5. **The card.** `InlineLabelPicker`, presentation only: rows in, callbacks
   out, no index and no editor.
6. **The host.** `HashtagLabelPicker` watches an `EditorState`, holds the
   dismissal, anchors the card at the caret and renders it in an
   `OverlayPortal`. Separate from the card so the card stays trivially
   testable, and separate from the screen so it survives the `EditorState`
   being replaced when a version arrives.
7. **The strip.** `NoteLabelChips` replaces `LabelChipInput`; the screen
   passes it as `footer` and moves title and attention strip to `header`.

# Files to Modify

| File | Change |
| --- | --- |
| `lib/core/util/name_order.dart` | add `nameContains` |
| `lib/notes/presentation/labels/labels_screen.dart` | filter through it |
| `lib/notes/domain/label_hashtag.dart` | **new** — the token, and where it is |
| `lib/notes/domain/label_index.dart` | `matching`, `nameToCreate` |
| `lib/notes/domain/editor_session.dart` | `completeHashtag`, `labelIndex` |
| `.../note_editor/widgets/inline_label_picker.dart` | **new** — the card |
| `.../note_editor/widgets/hashtag_label_picker.dart` | **new** — the host |
| `.../note_editor/widgets/note_label_chips.dart` | **new** — the strip |
| `.../note_editor/widgets/label_chip_input.dart` | **deleted** |
| `.../note_editor/note_editor_screen.dart` | header / footer / picker |
| `frontend/doc/architecture.md` | both pieces, and why |

Tests: `test/core/name_order_test.dart`,
`test/notes/label_index_test.dart`, `test/notes/label_hashtag_test.dart`
(new), `test/notes/inline_label_picker_test.dart` (new),
`test/notes/note_editor_screen_test.dart`.

# Task Checklist

- [x] `nameContains`, and `labels_screen.dart` filtering through it.
- [x] `labelHashtagAt`, refusing a `#` that is mid-word.
- [x] `LabelIndex.matching` and `LabelIndex.nameToCreate`.
- [x] `hashtagUnderCaret` and `EditorSession.completeHashtag`.
- [x] `InlineLabelPicker`: create entry first, matches below.
- [x] `HashtagLabelPicker`: watch, anchor, dismiss, suppress after a
      completion.
- [x] `NoteLabelChips` in the editor's `footer`, tapping one opening
      `LabelsScreen.select`; no add-label field; nothing writable when the
      note is read-only.
- [x] Title and attention strip into the editor's `header`.
- [x] Update `frontend/doc/architecture.md`.
- [x] `fvm flutter analyze` and `fvm flutter test`.

# Risks

- **Anchoring the card.** `selectionRects()` reads render objects, so the
  caret's rect is only current after the frame that moved it has laid out.
  Placing the card from the `selectionNotifier` callback directly puts it one
  keystroke behind; it has to be placed from a post-frame callback.
- **The header/footer move is larger than the criterion says.** It is forced
  by the criterion rather than chosen, but it changes the shape of a screen
  the task does not otherwise touch, and `note_editor_screen_test.dart` has
  to be re-read rather than assumed.
- **Read-only.** Labels are one of the writing paths ADR-0024 says freeze
  together, so both the chips' tap target and the picker have to be off for a
  note this device may not write — a picker that offered a label it could not
  attach would make "read-only" a lie.
