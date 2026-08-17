# Wrap the title, and send its keyboard key to the body

# Abstract

A long title scrolls sideways on one line, and the keyboard's key ends the
edit instead of moving to the body

# Context

The title in the editor's header is a `TextField` that takes Flutter's
default `maxLines: 1` (`note_editor_screen.dart:678-687`). Two things follow
from that one default, and both of them are wrong for a note.

**A long title is unreadable.** A single-line field does not wrap, it
scrolls: a title longer than the field becomes a window onto itself with its
beginning off the left edge, and there is no way to see the whole of what
you typed. Keep wraps the title over as many lines as it needs.

Nothing about that needs a cap here. The title rides in the editor's
`header`, which `PageBlockComponent` renders as the first item of the same
scroll container that holds the document — the attention strip, the title,
the body and the labels are one scrolling column, deliberately
(`frontend/doc/architecture/editor-screen.md`). A title of ten rows
therefore pushes the body down and scrolls away with it, rather than
competing for a box of fixed height. The user made the same point when
asking for this: the two scroll together, so however many rows the title
takes is not a problem to solve.

**The keyboard's key ends the edit instead of moving on.** With
`maxLines: 1` and no `textInputAction`, Flutter sends
`TextInputAction.done`, so the soft keyboard offers a checkmark that closes
itself and leaves the caret in the title. What the user means by pressing it
is "now the body". The key should be the `next` arrow, and it should put the
caret in the body with the keyboard still up.

## Two decisions, settled with the user on 2026-08-15

**A line break can arrive in the title, but cannot be typed into it.** The
field is multi-line, so a newline the title already holds — pasted, or
carried in by an import or by sync from another device — renders as a break
and is never rewritten or stripped. Typing one is a different matter: the
action key is `next` on every platform, and Enter on a hardware keyboard
does what the action key does, so it moves to the body rather than breaking
the line. One rule everywhere, and no per-platform key handling.

**The caret lands after whatever the body already holds.** Handing off to
the start of the body would put the next thing typed in front of the text
that is already there. On an empty body the two are the same position, so a
new note is unaffected.

## And the note scrolls to its bottom, settled 2026-08-16

Placing a caret is not showing it. Nothing in this editor reveals a
selection it did not place from a gesture — AppFlowy scrolls for a drag and
for its own arrow-key commands and for nothing else — so on a note longer
than the screen the handoff would leave the user typing into a caret that is
below the fold, with the keyboard up over it.

The answer is to scroll the whole column to its maximum extent rather than
to the caret. It needs no arithmetic about where the caret ended up and no
test of whether it was already visible: a note too short to scroll has a
maximum extent of zero and does not move at all, and on a long one the
bottom of the column is the end of the body with the labels under it —
which is where the caret now is. One rule, both cases.

## The one place this crosses a documented decision

`editor-screen.md` says, of the body's focus, that **nothing on this screen
requests focus by hand** — `AppFlowyEditor`'s own `autoFocus` places the
selection, and three properties come free with that, one of which is that
placing a selection applies no transaction, so an untouched new note is
still empty and still discarded (`F006`).

This task is the first thing that has to move focus deliberately, and it
must not cost those properties. The mechanism is the same one AppFlowy uses
for `autoFocus` — a selection update with `SelectionUpdateReason.uiEvent` —
which is what makes the keyboard follow without being asked for separately,
and what keeps the move out of the document's transaction history. That
paragraph in `editor-screen.md` describes an invariant and gains an
exception; it does not stop being true.

## This is the editor's title, not the card's

`F054` also lets a title wrap — on the note card, where it is a rendering
limit inside a computed masonry tile. The two are different surfaces with
different constraints and no shared code, and neither waits for the other.

# Goal

The title wraps as far as it needs, and the keyboard's key moves the user on
to the body instead of ending the edit.

# Acceptance Criteria

- A title longer than the field wraps onto as many lines as it needs and
  never scrolls horizontally. There is no line cap.
- The title's height grows with its text and pushes the body down; header,
  title, body and labels remain one scrolling column, with no separately
  scrolling title.
- The soft keyboard offers a `next` action — not `done`, not a newline key.
  Assert it on the field's `textInputAction` and `keyboardType`, which is
  what a widget test can see, and confirm the rendered key on a device.
- Triggering that action — the soft key, or Enter on a hardware keyboard —
  moves focus into the body and places the caret after the last character of
  the body's text, with the keyboard still up. On an empty body that is the
  body's only position.
- The handoff places a selection and applies no transaction: a new note
  whose title and body were never typed into is still empty, and backing out
  of it still discards it (`F006`).
- After the handoff the note is scrolled to the bottom of its column, so the
  caret is on screen with the keyboard up. A note short enough not to scroll
  does not move.
- A newline already present in the title renders as a line break, survives a
  save and a sync round trip unchanged, and is not rewritten to a space or
  stripped.
- Nothing else about what the title stores changes: the same string reaches
  `updateTitle`, the record, the card and the title sort.
- On a note that refuses edits, the title stays read-only and the action does
  nothing — the same rule the rest of the screen already applies
  (`readOnly`).
- Covered by widget tests: a title that wraps, the action the field
  advertises, the focus handoff and where it leaves the caret, and the
  read-only case.
- `frontend/doc/architecture/editor-screen.md` describes the title as it then
  behaves, including the exception to "nothing here requests focus by hand";
  anything the IME action costs to get right on a device goes in
  `things-that-bit-us.md`.

# Evidence

- User instruction, 2026-08-15: "in note editor the title should wrap when
  text is longer than 1 line instead of being single-line ... the keyboard
  should not offer an enter/check button for that but only a submit button
  (often rendered as right arrow?) that then moves the focus to the body.
  The title + body scroll together, so the wrapping should not be an issue
  even if the title has very many rows."
- User answers, 2026-08-15: line breaks are preserved but never typed; the
  caret lands at the end of the body's text.
- User answer, 2026-08-16, on the caret landing below the fold: "place the
  caret and then always just scroll to max (bottom) — this should also be
  fine for short notes and we do not need to check anything."
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:678-687`
  — the title field, with no `maxLines` and no `textInputAction`
- `frontend/doc/architecture/editor-screen.md` — the note as one scrolling
  column, and the focus rules this has to leave standing
- `doc/roadmap/tasks/F054-masonry-notes-list/` — the card's wrapping title,
  which is a different surface

# Findings

Read out of Flutter 3.32.0 (`.fvmrc`) and `appflowy_editor` 6.2.0
(`pubspec.lock`).

**Wrapping and the action key are one decision, not two.** `TextField`
derives the keyboard type from `maxLines` when none is given —
`maxLines == 1 ? TextInputType.text : TextInputType.multiline`
(`text_field.dart:343-344`) — and `EditableText` derives the action from the
keyboard type: `multiline` means `TextInputAction.newline`, anything else
means `done` (`editable_text.dart:5054-5058`). So merely letting the title
wrap swaps today's checkmark for an Enter key, which is the other half of
what the user asked not to have. The action has to be set explicitly, and
the keyboard type with it. Flutter's assertion constrains only the reverse
pairing — a `newline` action on a `text` keyboard is what it forbids
(`text_field.dart:336-342`) — so `next` is available with either type.

**Which type to pair it with is the risk to check on a device.** Android's
IME shows its Enter key and disregards the requested action when the input
type carries the multi-line flag, which is what `TextInputType.multiline`
sets. `maxLines: null` with `keyboardType: TextInputType.text` is the
pairing that avoids the flag while still wrapping, and it costs nothing here
because a soft keyboard is not meant to type a break into this field
anyway. Verify it on hardware rather than in a widget test: the widget test
can only see what the field advertises.

**The default `next` behaviour is not the handoff.** `performAction` routes
`next` to `_finalizeEditing(..., shouldUnfocus: true)`
(`editable_text.dart:3449-3464`), whose default is `focusNode.nextFocus()`
(`editable_text.dart:3658-3661`) — a walk of the focus tree, which lands
wherever the tree says and places no caret in the document. The handoff has
to be supplied (`onEditingComplete`, or `onSubmitted`), and an
`onEditingComplete` replaces the whole default including its
`clearComposing`.

**The move into the body is one call, and it is the one `autoFocus`
already makes.** `AppFlowyEditor._autoFocusIfNeeded` calls
`editorState.updateSelectionWithReason(Selection.single(path: [0],
startOffset: 0), reason: SelectionUpdateReason.uiEvent)`
(`editor.dart:360-372`). The `uiEvent` reason is the branch that completes
after a post-frame callback and is what carries the keyboard
(`editor_state.dart:324-345`); it is not a transaction, so it does not touch
the document. The end of the body is the same call with the last text node's
path and its length as the offset.

**Neither of AppFlowy's two scroll levers is the one to reach for.**
`scrollService.jumpToBottom()` is an empty method on mobile
(`mobile_scroll_service.dart:80`), and `jumpTo(index)` scrolls
unconditionally there while the desktop implementation first checks the
visible range — so the same call would drag a short note's title off the top
of one platform and not the other. The scroll view itself is reachable and
is not per-platform: `editorState.scrollableState` is the `ScrollableState`
of the one list the note is rendered in, which is how AppFlowy's own mobile
service reads `maxScrollExtent` (`mobile_scroll_service.dart:33-37`).
