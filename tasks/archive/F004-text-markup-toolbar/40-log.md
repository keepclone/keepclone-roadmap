# Execution Log

## 2026-08-13 — agent — execution started

**Action.** Read `00-meta.yml`, `10-description.md`, `20-prompt.md`,
`30-plan.md`, `roadmap/schema.yml`, `roadmap/instructions.md`, the root and
frontend `CLAUDE.md`, `doc/adr/0006-appflowy-editor-stays.md` and the editor
sections of `frontend/doc/architecture.md`. Then the code: `EditorBottomBar`
and its three sheets, `NoteEditorScreen`, `EditorSession`, `NoteService`'s
document path, `test/support/test_harness.dart`,
`test/notes/editor_bottom_bar_test.dart` and
`test/notes/note_editor_screen_test.dart`. Then appflowy_editor 6.2.0 itself:
`text_commands.dart`, `format_rich_text_style.dart`,
`appflowy_rich_text_keys.dart`, the desktop `heading_toolbar_items.dart` and
`format_toolbar_items.dart`, and the mobile
`text_decoration_mobile_toolbar_item_v2.dart`.

**Findings.**

1. `F003` is `done`, so the dependency is satisfied and the bar this task
   replaces exists.
2. The editor already offers every transform in scope. `toggleAttribute` is
   the one API for bold/italic/underline: for a range it composes the delta,
   for a caret it records a *toggled style* the next keystroke picks up. H1,
   H2 and body are `formatNode` with a `heading`/`paragraph` node type,
   which is what `heading_toolbar_items.dart` does. Clear-formatting has no
   named API, but `formatDelta` with `null` values is one — `composeAttributes`
   drops null keys rather than storing `bold: false`.
3. **No node type is introduced.** `heading` and `paragraph` are AppFlowy's
   own built-in block types and both already render; the acceptance criterion
   about node types is about checklists and the like, which stay out.
4. Button state has two sources, not one: the *delta* under a range
   selection, and `EditorState.toggledStyle` under a caret. Both notify —
   `selectionNotifier` is a `PropertyValueNotifier`, which fires on every
   assignment, and `apply()` assigns the selection at the end of every
   transaction — so a `ListenableBuilder` over the two rebuilds the row
   whenever either could have changed.
5. A fresh checkout has no `lib/_gen`; `fvm dart run build_runner build
   --delete-conflicting-outputs` is the first thing to run. Baseline after
   that: `fvm flutter analyze` clean, `fvm flutter test` **620 passed, 9
   skipped** (the skips are `test/integration/`, which skips itself with no
   backend listening).

**Reasoning.** This is presentation plus one thin domain adapter. Nothing in
the note, data or sync layers is touched: formatting reaches the database
through the funnel that already exists, `EditorSession._onTransaction` →
`NoteService.recordTransaction`.

**Next.** Rewrite `30-plan.md` against the code, then build.

## 2026-08-13 — agent — the markup row is a peer of the bar, not a mode inside it

**Action.** `MarkupToolbar` is its own widget in its own file, and
`NoteEditorScreen` decides which of the two fills `bottomNavigationBar`.
`EditorBottomBar` gains the underlined-A button and an `onMarkup` callback
and knows nothing about what it opens.

**Reasoning.** `F003`'s result says the toolbar "builds beside it rather than
inside it", and the two rows have nothing in common but the strip they
occupy. The screen already owns the other fact that decides what the strip
may offer — `readOnly`, resolved once at the top — so putting the mode there
keeps one place answering "what is at the bottom of this screen right now".
It also gives the read-only case its answer for free: the screen shows the
action bar whenever the note may not be written, so a note frozen while the
markup row is open falls back rather than leaving live formatting controls
over a document that would refuse them.

## 2026-08-13 — agent — `TextMarkup`, and why it is not on `EditorSession`

**Action.** New `notes/domain/text_markup.dart`: `BlockStyle`,
`CharacterStyle` and a `TextMarkup` adapter over an `EditorState` that
answers "is this style on the selection" and applies it.

**Reasoning.** The alternative was seven methods and six getters on
`EditorSession`, which owns the session's *lifetime* — opening, watching,
persisting, disposing — and would be answering a different question. The
adapter is constructed per build from `session.editorState`, holds nothing,
and is unit-testable against a bare `EditorState` with no database and no
widget tree. Two enums rather than one flat list because the two groups
behave differently: the three block styles are exclusive, the three
character styles compose, and a type that says so is worth more than a
switch that remembers it.

## 2026-08-13 — agent — what the seven buttons do at the edges

**Action.** Pressing the block style a selection already carries returns it
to body; pressing a style every selected node already has writes nothing at
all; clear-formatting removes the three character styles *and* returns the
block to body.

**Reasoning.** The first is AppFlowy's own heading item's behaviour and makes
H1 a switch rather than a one-way door. The second matters more than it
looks: every applied transaction is a snapshot and a sync, so "Aa" on a
paragraph that is already a paragraph must not queue a version of an
unchanged note. The third is the reading that matches the button's name —
clear-formatting undoes everything this toolbar can apply, which is what a
user who applied H1 and wants it gone is asking for, and what Keep does.

**Next.** Build the toolbar, then the tests, then the architecture doc.

## 2026-08-13 — agent — the focus risk, checked rather than assumed

**Action.** `30-plan.md`'s first risk was "a markup button that stole focus
from the editor would format nothing, check it by hand". Checked it with a
throwaway probe instead: a real `AppFlowyEditor` and the row in one tree, the
editor tapped so its keyboard-service focus node holds primary focus, then a
range selection, then Bold. The selection survived and the delta came back
`{insert: hello, attributes: {bold: true}}`. The probe is now a named test in
`markup_toolbar_test.dart` and the file is gone.

**Reasoning.** The risk was real, not theoretical:
`keyboard_service_widget.dart` sets `editorState.selection = null` when its
focus node loses focus and the new primary focus is not one of its children.
It holds only because Material buttons do not request focus on a touch tap —
a property of Flutter's buttons, not of anything this toolbar does — so it is
worth a test and a paragraph in the architecture doc rather than a comment.

## 2026-08-13 — agent — a list item is not body text

**Action.** `_blockStyleOf` returns null for any block type other than
`paragraph` and `heading`, where it first returned `BlockStyle.body` for
everything that was not a heading.

**Reasoning.** Found while re-reading. "- " is AppFlowy's own shortcut for a
bulleted list, so a note can hold one today, and the first version lit "Aa"
up on it — claiming a list item is already plain text. Nothing lights up on a
block this toolbar has no button for; an explicit press still converts it,
which is what an explicit press should do. Two tests cover it.

## 2026-08-13 — agent — validation

`fvm dart format .` reports 206 files, 0 changed. `fvm flutter analyze` finds
no issues. `fvm flutter test` is **652 passed, 9 skipped** against a baseline
of 620 passed, 9 skipped taken before the first edit, so the 32 new tests are
the whole difference and nothing that passed before fails now. The skips are
`test/integration/`, which skips itself when no backend is listening.

`30-plan.md` was rewritten against the code before implementation, its
checklist is ticked, and its focus risk now records what the check found.
Documentation updated in the same pass: `frontend/doc/architecture.md`'s
bottom-bar section names the new button, states why markup is disabled rather
than hidden on a read-only note, and gained **"The markup row is a peer of
the bar, not a mode inside it"**. No ADR was edited — the task builds what
`ADR-0006` already says the editor supports, and decides nothing an ADR
covers. `doc/prototype.md` was deliberately left alone: its "rich text
(bold/italic/headings…)" line is now more true than it was, not less, and
`D004` owns that sweep.

**Next.** `50-result.md`, and `status: review`.
