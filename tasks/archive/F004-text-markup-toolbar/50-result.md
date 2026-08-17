# Result

## Commit

```
feat(editor): put Keep's formatting where Keep puts it

There was no way to format text from the UI. The underlined-A button now
replaces the bottom bar with `MarkupToolbar` — H1, H2, Aa, bold, italic,
underline, clear formatting, scrolling horizontally, with a close button
pinned on the right that gives the bar back.

Every transform is appflowy_editor's own, so nothing here introduces a node
type: `formatNode` with a heading/paragraph type for the block styles,
`toggleAttribute` for the character styles, and `formatDelta` with nulls to
clear them. What is ours is `TextMarkup`, one adapter over an `EditorState`
holding the three rules the editor does not decide: pressing a style a line
already has switches it off, a press that would change nothing writes
nothing, and a button shows what pressing it would turn off.

The markup row is a peer of the bar rather than a mode inside it, and the
screen chooses between them — which is also where read-only already lives,
so a note frozen mid-edit falls back to the bar rather than leaving live
formatting controls over a document that would refuse them.
```

## Summary

The formatting this milestone is for. The seven controls the goal names all
work, through appflowy_editor's own APIs, and the underlined-A button that
opens them takes its place in the bar between colour and undo — where Google
Keep puts it.

**Three files rather than one, because there are three jobs.** `TextMarkup`
(domain) answers "is this style on the selection" and "apply it".
`MarkupToolbar` (presentation) draws seven buttons and a close button.
`NoteEditorScreen` decides which of the two rows fills the strip. Neither row
knows the other exists, which is what `F003`'s result asked for when it said
this task "builds beside it rather than inside it".

**`TextMarkup` is not on `EditorSession`, deliberately.** That class owns a
lifetime — open, watch, persist, dispose — and seven more methods about text
styling would be a second job in it. The adapter is built per frame from
`session.editorState`, holds nothing, and is therefore still correct when a
version arriving from the account replaces that state entirely. It is
unit-testable against a bare `EditorState`, with no database and no widget
tree, and 18 of the 32 new tests are exactly that.

**Two enums, because the two groups behave differently.** `BlockStyle`
(`heading1`, `heading2`, `body`) is exclusive; `CharacterStyle` (`bold`,
`italic`, `underline`) composes. A type that says so is worth more than a
flat list of seven and a switch that remembers which is which.

**Three rules are ours rather than the editor's**, and each is a decision the
task had to make:

- *Pressing the block style a line already has returns it to body*, so H1 is
  a switch rather than a one-way door. AppFlowy's own heading control behaves
  this way.
- *A press that would change nothing writes nothing.* Every applied
  transaction is a stored document, a queued snapshot and a sync, so "Aa" on
  a paragraph must not queue a version of an unchanged note.
- *A button shows what pressing it would turn off.* Over a range that is "the
  whole selection carries it"; under a caret it is the pending toggle if
  there is one and otherwise the style of the character just before — the
  same rule `toggleAttribute` uses to decide what the press does, so the
  button and its effect can never disagree.

**Read-only reaches the markup button too**, and disables rather than hides
it. Undo and redo are hidden because they come and go with the history;
formatting is offered on every note, so a greyed control is the honest
signal, which is also the answer the labels entry gives. Because the screen
picks the row on `_formatting && !readOnly`, a note frozen by sync *while the
row is open* falls back to the bar rather than leaving live formatting
controls over a document that would refuse them.

**Clear formatting takes the heading with the character styles.** The
button's name is the promise: somebody who made a line H1 and wants it plain
again is asking this button, and it is what Keep's own clear-formatting does.
The attributes are removed rather than set to false — `composeAttributes`
drops null values, so the delta ends up with no mention of the style instead
of a stored `bold: false` the note carries around forever to say nothing.

**The one risk that would have made the row useless was checked, not
assumed.** AppFlowy's keyboard service clears the selection when its focus
node loses focus, so a control that took focus on tap would format nothing.
Material buttons do not request focus on a touch tap, so it holds — but by a
property of Flutter's buttons rather than anything this toolbar does, so a
test mounts a real editor, focuses it, and taps a button.

## Changes

**New**

| file | what |
|---|---|
| `frontend/lib/notes/domain/text_markup.dart` | `BlockStyle`, `CharacterStyle`, and the `TextMarkup` adapter over one `EditorState` |
| `frontend/lib/notes/presentation/note_editor/widgets/markup_toolbar.dart` | the scrolling row, its seven buttons and the pinned close button |

**Changed**

| file | what |
|---|---|
| `frontend/lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart` | the underlined-A button and its `onMarkup` callback; disabled on a read-only note |
| `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` | holds which row fills the strip, and refuses the markup row on a note that may not be written |

No domain, data or sync code beyond the new adapter is touched. Formatting
reaches the database through the funnel that already existed,
`EditorSession._onTransaction` → `NoteService.recordTransaction`.

## Tests

`fvm flutter test` — **652 passed, 9 skipped**. The skips are
`test/integration/`, which skips itself when no backend is listening. The
baseline before the first edit was 620 passed, 9 skipped, so the 32 new tests
are the whole difference. `fvm flutter analyze` — no issues. `fvm dart format
.` — 206 files, 0 changed.

> A fresh checkout has no `lib/_gen`, so `fvm flutter analyze` reports
> hundreds of issues until `fvm dart run build_runner build
> --delete-conflicting-outputs` has run. Generated code is not committed;
> this is not a defect, but it is the first thing to do in a new worktree.

**New** — `frontend/test/notes/text_markup_test.dart`, 18 tests against a
bare `EditorState`: bold reaching the delta and coming off again, the three
character styles layering rather than replacing, a style only half the
selection carries not counting, a caret taking the style of the character
behind it and taking nothing at the start of a line, a caret told to go bold
saying so before anything is typed, H1 keeping its text and its character
styles, H2 replacing H1, a heading pressed twice returning to body, a press
that changes nothing emitting no transaction at all, an H3 and a bulleted
list lighting nothing up while still being convertible, clear formatting
removing the styles *and* the heading, and every button silent with no
selection.

**New** — `frontend/test/notes/markup_toolbar_test.dart`, 9 tests: the row's
order, the close button last and calling back, the row scrolling instead of
overflowing a 320-wide screen, bold and H1 reporting themselves once the
selection carries them, a selection made after the row opened still reaching
it, clear formatting putting every button back, and the focus test above.

**Changed** — `frontend/test/notes/editor_bottom_bar_test.dart`, 2 added: the
new button's place in the left-to-right order, that it calls back, and that
it is disabled rather than hidden on a note this device may not write.

**Changed** — `frontend/test/notes/note_editor_screen_test.dart`, 3 added:
the strip swapping both ways, a note frozen while the row is open falling
back to the bar, and — the acceptance criterion — bold applied to a selection
through the toolbar reaching the stored document, surviving a pop and being
there again in the reopened editor.

## Documentation

- `frontend/doc/architecture.md` — the bottom-bar section names the new
  button and says why markup is disabled rather than hidden, and a new **"The
  markup row is a peer of the bar, not a mode inside it"** subsection covers
  who chooses the row, why `TextMarkup` is not on `EditorSession`, which
  AppFlowy API each button uses, the three rules that are ours, the focus
  property the row depends on, and why the row listens to two notifiers.
- No ADR was edited. The task builds what
  [ADR-0006](../../adr/0006-appflowy-editor-stays.md) already says the editor
  supports — "roughly h1/h2, bold, italic, underline, clear-formatting" — and
  decides nothing any ADR covers.
- `doc/prototype.md` deliberately unchanged: its "rich text
  (bold/italic/headings…)" line is more true after this than before it, and
  `D004` owns that sweep.

## Follow-up

- **`F008`** (show and hide checkboxes) is the first task that will meet
  `TextMarkup._blockStyleOf` returning null for a block type this row has no
  button for. A checklist item is not body text and must not light "Aa" up;
  whether pressing H1 on one should convert it or be refused is that task's
  call, and the null is the seam for it.
- **Strikethrough and code are not offered**, though appflowy_editor supports
  both and `CharacterStyle` would take them in one line. Keep has neither, and
  the goal names the six it has.
- **The tooltips are English literals**, like the rest of the editor's.
  `F024` (internationalisation) owns them together with the sheets' labels.
