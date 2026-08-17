# Analysis

Position 38 of 45 in the v1 execution order.

The formatting this milestone is actually for. It replaces the bar `F003`
builds, so it could not come first; `F003` is `done`, so nothing blocks it.

**Everything in scope already exists in appflowy_editor 6.2.0**, which is
what `ADR-0006` says and what reading the package confirms:

| Button | The editor's own API |
|---|---|
| H1, H2, Aa | `formatNode`, with a `heading`/`paragraph` node type |
| bold, italic, underline | `toggleAttribute(AppFlowyRichTextKeys.…)` |
| clear formatting | `formatDelta` with `null` values, plus `formatNode` |

`heading` and `paragraph` are AppFlowy's own built-in block types and both
already render in this app, so nothing here introduces a node type.

**Button state has two sources.** Under a range selection it is the delta —
`nodes.allSatisfyInSelection(…)`, which is what AppFlowy's own toolbar items
use. Under a caret it is `EditorState.toggledStyle`, the pending style the
next keystroke will carry; when that is silent, the answer is the attributes
of the character *before* the caret, which is the same rule
`toggleAttribute` uses to decide what pressing the button would do. So the
button shows what pressing it would turn off.

Both notify. `selectionNotifier` is a `PropertyValueNotifier`, which fires on
every assignment rather than only on a change, and `EditorState.apply` ends
by assigning the selection — so a `ListenableBuilder` over
`selectionNotifier` and `toggledStyleNotifier` rebuilds the row whenever
either could have moved.

# Implementation Strategy

**One thin domain adapter, two peer widgets, and a screen that chooses.**

`TextMarkup` wraps an `EditorState` and answers two questions per style —
"is it on the selection" and "apply it" — plus `clearFormatting()`. It goes
in `notes/domain/` beside `EditorSession` rather than *on* it: the session
owns a lifetime (open, watch, persist, dispose), and seven more methods
about text styling would be a second job. The adapter holds nothing, is
built per frame from `session.editorState`, and is unit-testable against a
bare `EditorState`.

Two enums, because the two groups behave differently: `BlockStyle`
(`heading1`, `heading2`, `body`) is exclusive, `CharacterStyle` (`bold`,
`italic`, `underline`) composes.

`MarkupToolbar` is a peer of `EditorBottomBar`, not a mode inside it —
`F003`'s result says it "builds beside it rather than inside it", and the two
rows share nothing but the strip. `NoteEditorScreen` decides which one fills
`bottomNavigationBar`, which is where the other half of that decision already
lives: `readOnly` is resolved once at the top of the screen. Showing the
action bar whenever the note may not be written also settles the awkward
case for free — a note frozen by sync while the markup row is open falls back
instead of leaving live formatting controls over a document that would
refuse them.

`EditorBottomBar` gains the underlined-A button (`Icons.text_format`) and an
`onMarkup` callback, between colour and undo, where Keep puts it. It is
*disabled* rather than hidden on a read-only note, the way the labels entry
is: undo and redo are hidden because they come and go with history, while
formatting is always relevant and a greyed control says so.

**Edges, decided up front:**

- Pressing the block style a selection already carries returns it to body —
  AppFlowy's own heading item behaves this way, and it makes H1 a switch
  rather than a one-way door.
- Applying a style every selected node already has writes *nothing*. Every
  transaction here is a snapshot and a sync, so "Aa" on a paragraph must not
  queue a version of an unchanged note.
- Clear-formatting removes the three character styles *and* returns the block
  to body: it undoes everything this toolbar can apply, which is what the
  name promises and what Keep does.

# Files to Modify

**New**

| file | what |
|---|---|
| `frontend/lib/notes/domain/text_markup.dart` | `BlockStyle`, `CharacterStyle`, `TextMarkup` |
| `frontend/lib/notes/presentation/note_editor/widgets/markup_toolbar.dart` | the scrollable row and its fixed close button |
| `frontend/test/notes/text_markup_test.dart` | the adapter, against a bare `EditorState` |
| `frontend/test/notes/markup_toolbar_test.dart` | the row: order, states, what each button applies |

**Changed**

| file | what |
|---|---|
| `frontend/lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart` | the underlined-A button and its callback |
| `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` | holds which strip is showing |
| `frontend/test/notes/editor_bottom_bar_test.dart` | the new button's place, callback and read-only state |
| `frontend/test/notes/note_editor_screen_test.dart` | the strip swaps; bold survives a save and reopen |
| `frontend/doc/architecture.md` | the bottom-bar section covers both strips |

No ADR is affected: the task builds what `ADR-0006` already says the editor
supports. No domain, data or sync code beyond the new adapter is touched —
formatting reaches the database through the funnel that already exists,
`EditorSession._onTransaction` → `NoteService.recordTransaction`.

# Task Checklist

- [x] `TextMarkup`, `BlockStyle` and `CharacterStyle` over the editor's own
      transforms and toggled-style APIs.
- [x] `MarkupToolbar`: H1, H2, Aa, bold, italic, underline, clear
      formatting, horizontally scrollable, with a fixed X on the right.
- [x] The underlined-A button in `EditorBottomBar`, and the screen swapping
      the strip; the X restores the bar.
- [x] Button states reflect the current selection's styles, under a range
      and under a caret.
- [x] Nothing introduces a new node type.
- [x] Widget-test that applying bold to a selection changes the document and
      survives a save and reopen.
- [x] Run `fvm flutter analyze` and `fvm flutter test`.

# Risks

- **The selection surviving the tap** — the one risk that would make the
  whole row useless. AppFlowy's keyboard service clears the selection when
  its focus node loses focus, so a control that took focus on tap would
  format nothing. Material buttons do not request focus on a touch tap, so
  it holds; it holds by a property of Flutter's buttons rather than anything
  the toolbar does, so a test mounts a real editor, focuses it and taps a
  button rather than leaving it to a manual check.
- **Writing an unchanged document.** Guarded by the no-op rule above; the
  cost of getting it wrong is a sync round-trip per idle press, not a
  correctness bug.
- **A caret's button state is a judgement call.** "What pressing it would
  turn off" is a defensible reading and matches `toggleAttribute`, but it is
  a choice, not something the editor dictates.
