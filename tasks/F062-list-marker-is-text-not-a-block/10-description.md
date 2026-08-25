# Cut a note's markup back to Keep's, with list markers as text

# Abstract

A note is styled lines, not a document of block types

# Context

`noteBlockComponentBuilders` spreads `standardBlockComponentBuilderMap`
whole and the editor screen passes AppFlowy's standard character shortcuts
unchanged, so a note can hold far more than this app ever offered: `- `,
`* ` and `1. ` make list blocks, `> ` a quote, `---` a divider, `# ` a
heading, `` `code` ``, `**bold**`, `*italic*`, `~~strike~~` and the slash
menu all work. **Keep has none of it.** It is very simple: it does not even
render `*asd*` as italic. What it has is a toolbar, and one exception -
`#`, which in Keep opens labels, and does the same here (`label_hashtag.dart`).

So the markup a note can carry is not a decision anybody took. It is
AppFlowy's default, inherited by a spread.

Two of those inherited features are actively wrong now:

- `` `code` `` has no toolbar button, so it produces markup a user has no
  way to remove.
- `~~strike~~` makes a struck line indistinguishable from a checked one,
  now that `F008` renders a ticked line with `lineThrough`.

**The bullet is the one that has to be replaced rather than removed.**
Keep's marker is a character in the line's own text, not a block, and three
behaviours follow from it, all observed against Keep on 2026-08-21:

| | Keep | here |
|---|---|---|
| `* ` at the start of a line | becomes `• ` and stays a glyph | becomes a `bulleted_list` block |
| `- ` at the start of a line | stays `- `, and Enter continues it | becomes a `bulleted_list` block |
| `1. ` at the start of a line | stays as typed, and Enter continues it | becomes a `numbered_list` block |
| Enter on a marked line | writes the next marker on the next line, as text | AppFlowy continues the block |
| selecting across two marked lines and copying | plain text, markers included | the text without them |

**The whole of it is one idea: an automatic edit, atomic and undoable by
the backspace that immediately follows it.** Everything else falls out.

```
the automatic edits

  "* " at line start, on the space
        →  "• "                        a transformation, and the only
                                       one there is. "- " and "1. "
                                       stay as they were typed

  Enter on a marked line, wherever the caret sits
        →  the tail of the line becomes the next item, and for a
           numbered list every following consecutive numbered line
           is incremented

           2. two|three                2. two
           3. four          ──▶        3. three
                                       4. four
```

Backspace immediately after one of those undoes that whole edit, including
the renumbering. Backspace at any other time is ordinary deletion, so the
three cases the user described are one rule seen from three places:

```
a line reading "• |", one backspace. A "- " line has no
transformation case: nothing was transformed to undo

  the marker was just written by Enter   →  ""     the insertion is undone
  "* " was just transformed              →  "* "   the transformation is undone
  anything else happened since           →  "•"    ordinary deletion,
                                            then "" on the next one
```

Once an automatic edit is committed - the moment anything else is typed -
nothing tracks it any more. Delete a line from the middle of a numbered
list afterwards and the numbers below keep their gap; the markers are only
text. The pending state lives in the editor, never in the document.

The cost of the block model was measured while preparing `F008`: a checked
line is struck through, and because the marker sits outside the text run
the stroke comes out as two runs with roughly 7dp of marker column left
clear between them, where Keep's is continuous. `F008` accepted the break
and recorded that closing it is this task's.

It reaches further than one seam. `F045` backs a note up and restores it and
`F017` maps Keep's own list items on import: both are about a note
surviving a round trip as text a user would recognise. `F057` asks what a
card draws for each block type, and this task removes most of them from the
question.

# Goal

A note carries only what the toolbar can make - paragraphs, H1, H2, bold,
italic, underline - plus bulleted and numbered markers that are text on the
line, continued by Enter, and undone by the backspace that follows.

# Acceptance Criteria

- **Nothing but the toolbar makes markup.** `> `, `---`, `` ` ``, `**`,
  `*italic*`, `~~`, `# `, `[text](url)`, the slash menu and the `--`/`=>`
  substitutions all leave their characters as typed. **Nothing a user can
  type produces a block type other than paragraph and heading.** What a
  rich paste produces is not this task's - see *Affected elsewhere*.
- **A block type the editor no longer builds still shows its text.** An
  unknown node renders as an ordinary line rather than AppFlowy's blank
  30px placeholder, which is what a document holding one gets today once
  its builder is gone. It is a net and not a feature: nothing this task
  leaves behind can create such a node.
- **The keyboard commands are swept on the same rule**: a shortcut may
  exist only for something the toolbar also offers, for now.
  `standardCommandShortcutEvents` carries `toggleHighlightCommand`,
  `showLinkMenuCommand`, `toggleTodoListCommand`, `tableCommands` and the
  markdown toggles, which make markup no button offers. What duplicates a
  toolbar button stays - bold, italic, underline, H1, H2 and body - and
  `toggleH3` goes with the rest, because the toolbar has no H3.
  **`indentCommand` and `outdentCommand` go**: `F010` built nesting as the
  drag handle moved sideways and left no keyboard route to it, and both
  commands make node depth, which is the shape `ADR-0007` rejected.
- **Links are the exception, and must survive.** Keep renders a pasted URL
  as a link and opens `<link> [Open] [Edit]` when it is tapped, so link
  *rendering* is a Keep feature, not AppFlowy noise. `pasteCommand` already
  gives a pasted URL or phone number an `href`
  (`paste_command.dart:132-150`), and `openInlineLinkCommand` and
  `openLinksCommand` follow one. None of that is removed. Only
  `showLinkMenuCommand` goes - making a link from a selection with a
  keyboard shortcut, which Keep has no equivalent for. A note that held a
  link before this task still shows and opens it after.
- A marker is text: selecting across two marked lines and copying yields
  plain text with the markers in it.
- **`* ` is the only thing that transforms.** It becomes `• ` and stays a
  glyph. `- ` and `1. ` stay exactly as they were typed - and all three are
  markers, with the same mechanics: Enter continues them and the backspace
  that follows undoes what Enter wrote.
- Enter on a marked line writes the next marker on the next line - `• `,
  `- `, or the following number - wherever the caret sits in it, so
  splitting an item makes the tail the next item. Enter on a line holding only a marker ends
  the list instead of adding another.
- Enter inside a numbered list increments every following consecutive
  numbered line, and the backspace that undoes the insertion decrements
  them back.
- Nothing renumbers once an automatic edit has committed: deleting a line
  from the middle of a numbered list leaves the gap.
- Backspace follows the three-way rule above, and each of the three is
  covered by its own test.
- A checked bulleted line's stroke is continuous - the ~7dp break `F008`
  accepted is gone, with nothing painted to hide it.
- **`F008`'s rule covers the whole marker, not only its making.** With
  the checkboxes on, `* ` stays literal, Enter writes no marker - not `• `,
  not `- `, not the next number - and the backspace undo is inert, so a
  checklist never grows a marker. A note that already reads `• milk` or
  `- milk` keeps those characters as text with a box in front of them.
- **Each automatic edit is one transaction**, so an ordinary undo takes
  the marker and its renumbering back together, the way every checklist
  command already does.
- **The backspace rule holds on a soft keyboard**, not only on a hardware
  one. A phone's delete does not reach `commandShortcutEvents` at all, so
  the three cases are answered on both routes into the editor.
- `frontend/doc/architecture/editor.md` records what a note may carry and
  why it is narrower than AppFlowy's default; `note_editor_style.dart`'s
  claim that slash commands still work is corrected.
- ADR-0006 is revisited in the same pass. It kept AppFlowy partly because
  it "covers the formatting Keep has plus room to grow"; this narrows what
  that room is used for, deliberately, and the ADR should say so rather
  than read as though the default set were chosen.

# Evidence

- User observation against Keep, 2026-08-21: the transformation on `* `,
  the three backspace cases, Enter continuing and splitting, auto-numbering
  and the shift it causes, that a committed edit leaves gaps behind, and
  that Keep renders no inline markdown at all
- Screenshot, 2026-08-21: a checked bulleted line, an H2 line, a literal
  `[ ]` line and a literal `-` line, all struck, the bullet's stroke
  continuous with the text's
- `F008`'s `30-plan.md`, "Where a checked line is struck, and where it is
  dimmed" - where the break was measured and accepted
- `frontend/lib/notes/presentation/note_editor/note_editor_style.dart` -
  the spread of `standardBlockComponentBuilderMap`
- `appflowy_editor-6.2.0/.../standard_block_components.dart:57-101` - the
  standard shortcut list this narrows
- `frontend/lib/notes/domain/label_hashtag.dart:41-56` - `#` is the label
  trigger here, as it is in Keep
- `doc/adr/0006-appflowy-editor-stays.md` - the decision this works within
  and revisits

# What is settled

Answered by the user on 2026-08-21 from direct observation, so preparation
does not reopen them:

- **No migration.** There are no existing notes and no production system,
  so nothing has to be done about `bulleted_list`, `numbered_list`, quote
  or divider nodes a document might otherwise hold.
- **`> ` and `---` go.** Neither has any meaning in Keep.
- **The document stores the glyph**, not the typed character: Keep
  transforms `*` on the space and it stays `•` from then on. **`-` is not
  transformed** - a line typed with a dash keeps its dash, and is a marked
  line all the same.
- **Nesting belongs to checkboxes, and to `F010`.** Tested against Keep on
  2026-08-21: it nests checkbox items one level and nothing else - a
  bulleted or ordinary line does not indent. The gesture is the drag
  handle moved sideways, not a key, and what moves is the whole leading
  gutter, handle and box, rather than the text after them. This task
  neither introduces indentation nor removes any: a marker is text at the
  start of a line.
  **`F010` has landed, and it left no keyboard route**: nesting is the
  handle moved sideways, so `indentCommand` and `outdentCommand` go with
  the rest. They would also make node depth, which `ADR-0007` rejected
  for two independent reasons.
- **Numbered lists behave like the others**, and auto-number: Enter after
  `2. two` writes `3. `, backspace removes it whole, and the lines below
  shift with the insertion and back with its undo.
- **Enter splits an item into two items.** The tail carries the next
  marker, wherever in the line the caret was.

Answered by the user on 2026-08-25, during preparation:

- **The marker machinery is held whole while the checkboxes show**, not
  just its making: no transform, no continuation on Enter, no backspace
  undo. One rule, and it is `F008`'s.
- **A block type the editor no longer builds still shows its text.** The
  editor registers an error builder, so an unforeseen node renders as an
  ordinary line rather than a blank 30px box. Losing a line is the one
  outcome `ADR-0007` names as worse than not offering a gesture.
- **Typing `[text](url)` stops making a link.** It is markup made by
  typing, which is what this task removes; the link exception is about a
  *pasted* URL rendering and opening, and that is untouched.
- **Rich paste is left alone and filed**, rather than narrowed here.

# Affected elsewhere

- **`F010` is right that Keep nests one level**, and it lands before this
  task. What it does not yet record is how nesting behaves - checking a
  parent checks every child and unchecking it unchecks them, a checked
  child sinks while its parent is drawn again above it unchecked *and*
  stays in the unchecked list, the gesture is the drag handle moved
  sideways so `F009` has to exist first, the indent moves the handle and
  the box rather than the text, and hiding the checkboxes drops the
  indentation for good - re-showing them does not bring it back. All
  tested on 2026-08-21. That belongs in `F010` through `task-update`, not
  here.
- **`F017`** maps Keep list items on import, including their one level of
  nesting, and should be read against the same observations.
- **Keep's link tap is not built here and is not filed anywhere.** A
  pasted URL renders as a link today, but tapping one on a phone does
  nothing: `openInlineLinkCommand` is a keyboard command. Keep answers a
  tap with `<link> [Open] [Edit]`. This task only guarantees the rendering
  survives; the tap needs a task of its own.
- **`F057`**'s open question 2 - what a card draws for a bulleted,
  numbered, quote or divider node - is answered by this task removing them.
  What a card *does* now draw is the marker itself: a preview is the plain
  text of every line (`document_text_preview.dart`), so `• ` and `1. ` land
  in it because they are text.
- **A rich paste still makes blocks nothing else can.** `pasteCommand`
  tries the clipboard's HTML first and `htmlToDocument` produces
  `bulleted_list`, `numbered_list`, `quote`, `todo_list`, `divider` and
  `table` nodes. Narrowing it - Keep pastes plain text - was weighed here
  on 2026-08-25 and deliberately left out of this task; the error builder
  above is what keeps such a paste readable in the meantime. **It needs a
  task of its own**, and the same task owns the question the link AC only
  half answers: whether a *typed* URL should linkify the way a pasted one
  does.
