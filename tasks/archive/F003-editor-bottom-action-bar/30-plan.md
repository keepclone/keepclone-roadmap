# Analysis

Position 37 of 45 in the v1 execution order, in the phase that builds the
user-visible payload: the bar before the toolbar (`F004`) that will sit
above it, and before the label picker (`F005`) that moves labels again.

The bar is the frame the rest of the editor work hangs on, and its
deliberate placeholders make the shape visible before the features behind
them exist. Nothing it needs is unbuilt: every entry is either a placeholder
or the labels screen, which already exists.

This is presentation-only work. No domain, data or sync code is touched, no
ADR is affected, and `depends_on` is empty.

Two things the code decided that the description leaves open:

1. **The app bar's undo, redo and labels actions.** The goal puts all three
   in the bar or its more sheet. Keeping the app-bar copies would leave one
   screen with two controls for each of three actions, so they are removed;
   pin and archive stay, which is also what Keep keeps at the top.
2. **Read-only.** `NoteEditorScreen` already resolves "may this device write
   this note" once and passes it down. The bar joins that seam: undo and
   redo are hidden (undoing writes the document back) and the labels entry
   is disabled. The placeholders write nothing, so they stay offered.

# Implementation Strategy

`EditorBottomBar` is a `BottomAppBar` of small private button widgets, taking
facts rather than the `EditorSession` that holds them, so a widget test can
drive it with plain values.

Each sheet follows `sort_order_sheet.dart`, the repository's one existing
bottom sheet: a top-level `show…` function that returns the *choice*, with
the caller acting on it. That keeps "which of these is built" as one
exhaustive `switch` in the more button rather than five `Navigator` calls
spread through sheet rows — and when a feature lands, the compiler names the
place to wire it.

# Files to Modify

**New**

- `frontend/lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart`
- `frontend/lib/notes/presentation/note_editor/widgets/add_to_note_sheet.dart`
- `frontend/lib/notes/presentation/note_editor/widgets/note_colour_sheet.dart`
- `frontend/lib/notes/presentation/note_editor/widgets/note_actions_sheet.dart`
- `frontend/lib/notes/presentation/note_editor/widgets/not_yet_implemented_dialog.dart`
- `frontend/test/notes/editor_bottom_bar_test.dart`

**Changed**

- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` —
  hosts the bar; loses the undo, redo and labels app-bar actions
- `frontend/lib/core/util/relative_time.dart` — doc comment, now that sync
  is not its only caller
- `frontend/test/notes/note_editor_screen_test.dart` — the wiring
- `frontend/doc/architecture.md` — what the bar is and why it is mostly
  placeholders

# Task Checklist

- [x] Build the editor bottom action bar from this row's description, left
      to right: plus (bottom sheet: take photo, add image, drawing,
      recording, checkboxes - each opening a plain not-yet-implemented
      dialog), colour palette (sheet, placeholder until F014), undo and redo
      shown only when history exists, and more (sheet titled with the last
      edit time, offering search in note, delete, copy, send, labels).
- [x] Wire only what exists today: labels opens the existing label screen;
      delete stays inert until F007.
- [x] Keep the placeholders, they are intentional.
- [x] Follow frontend/CLAUDE.md - small private widget classes, not helper
      methods returning widgets.
- [x] Run `fvm flutter analyze` and `fvm flutter test`.

# Risks

- **The placeholders read as a broken app** if a dialog is ever ambiguous
  about *why* nothing happened. One dialog, one sentence, used by every
  unbuilt entry, is the mitigation.
- **`F004` lands a markup toolbar in the same strip.** The bar is a single
  widget with its own file, so that task adds beside it rather than inside
  it.
- **`F005` moves labels again**, out of the more sheet and under the note
  body. The sheet's entries are an enum, so removing one is a compile-time
  change with an exhaustive `switch` to answer.
