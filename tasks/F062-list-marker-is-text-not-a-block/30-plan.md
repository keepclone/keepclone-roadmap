# Plan

## Analysis

### What a note can hold today, and why

```yaml
block types:
  source: frontend/lib/notes/presentation/note_editor/note_editor_style.dart
  how: >-
    noteBlockComponentBuilders spreads standardBlockComponentBuilderMap
    whole, then re-registers five of the entries as _Reorderable*
    subclasses. Page, todo_list, image, divider, table and table_cell
    come through the spread untouched and nobody chose them.
character shortcuts:
  source: note_editor_style.dart, noteCharacterShortcutEvents
  how: >-
    standardCharacterShortcutEvents minus the four bracket-to-checkbox
    events, with the three list conversions wrapped by
    _heldWhileBoxesShow. A deny-list over the package's list, so an
    upgrade silently re-adds whatever the package adds.
command shortcuts:
  source: note_editor_screen.dart:302-322
  how: >-
    The editor is handed blockComponentBuilders, characterShortcutEvents
    and blockWrapper, and NO commandShortcutEvents - so AppFlowyEditor
    falls back to standardCommandShortcutEvents in full. That is where
    toggleTodoListCommand, toggleHighlightCommand, showLinkMenuCommand,
    toggleStrikethroughCommand, toggleCodeCommand, toggleH3,
    tableCommands, indentCommand and outdentCommand reach a note.
```

`markdownSyntaxShortcutEvents`
(`appflowy_editor-6.2.0/.../markdown_syntax_character_shortcut_events.dart:13`)
is the whole inline-markdown set: backquote to code, underscore and
asterisk to italic, tilde and double tilde to strikethrough, the two bolds,
`--` to em dash, and `[*](*)` to a link. `formatGreaterEqual` (`=>`) sits
beside it in the standard list.

### The three things the marker has to be

1. **Text in the line's own delta.** That is what makes the stroke
   continuous: `_checkedLineStyle` already notes that AppFlowy's
   `_BulletedListIcon` and `_NumberedListIcon` are `Text` widgets drawn
   with the line's style, which is exactly the ~7dp break `F008` measured
   and accepted - two runs with the marker column between them. Inside the
   delta there is one run and nothing has to be painted over anything.
2. **Written by an automatic edit that is one transaction**, so an
   ordinary undo takes the whole of it, the way every `ChecklistView`
   command already does.
3. **Undoable by the backspace that immediately follows**, which needs
   state that lives in the editor and never in the document.

### Where a backspace actually arrives

Three routes, and only one of them reads the list this app configures:

| Route | Where it lands |
|---|---|
| hardware key | `KeyboardServiceWidget._onKeyEvent` → the app's `commandShortcutEvents` → `backspaceCommand` |
| IME, composing or a range | `onDelete` (`delta_input_on_delete_impl.dart`) → an inline `transaction.deleteText` |
| IME, collapsed, no composing | `onDelete` → `convertToParagraphCommand.execute` / `backspaceCommand.execute`, **the package globals, not the app's list** |

So a `CommandShortcutEvent` alone answers a desktop keyboard and nothing a
phone does. The seam that reaches the other two is
`AppFlowyKeyboardServiceInterceptor` (`keyboard_service.dart:59-80`),
registered through `editorState.service.keyboardService?.registerInterceptor`
and consulted before `onDelete` runs (`keyboard_service_widget.dart:385-402`).
It is public API, so nothing is forked and no service is replaced
(`ADR-0006`).

**That service's `GlobalKey` belongs to the `EditorState`**
(`editor_service.dart:18`, `editor.dart:324`). A version arriving under a
live editor replaces the state
(`ADR-0030`, `editor_session.dart:261`), which mints a new key, disposes the old keyboard
service widget and builds a fresh one with an empty interceptor list. A
registration done once at open is therefore not enough.

### A node with no builder is a lost line

`BlockComponentRenderer.build` (`block_component_service.dart:130-160`)
looks the type up, falls back to `_builders[errorBlockComponentBuilderKey]`,
and failing that renders a 30px `SizedBox`. `standardBlockComponentBuilderMap`
registers no error builder, so removing the list, quote and divider builders
turns any such node into a blank box with the text still in the document and
nowhere on screen. `errorBlockComponentBuilderKey` is exported.

### What is already right and must stay that way

- The strike weight, the dim, the gutter, the drag and the checked section
  are `F008`/`F009`/`F010`'s and are not in this task's way.
- `documentPlainTextPreview` walks any node that carries a delta, so
  markers reach a card's preview with no change to it.
- `LabelHashtag` reads the caret rather than a shortcut, so dropping
  `formatSignToHeading` is all `#` needs - and it removes a real conflict,
  since `#` opens the picker today and the very next space converts the
  line to a heading underneath it.
- `note_typing_test.dart` already drives character shortcuts with no widget
  tree, which is the harness the marker rules want.

## Implementation Strategy

**One rule, three places it is seen from.** The pure arithmetic - what a
marker is, what follows one, what a run renumbers to - goes in
`notes/domain/list_marker.dart` with no `EditorState` under it, the way
`ChecklistOrder` is arithmetic over a list of lines. Everything that
touches a document sits above it.

```
list_marker.dart          strings only: read a marker, the marker after
   ▲                      it, the one transform there is, and the run a
   │                      renumber walks
   │
marker_typing (editor)    the three automatic edits, each one transaction,
   ▲                      and the pending edit they arm
   │
   ├── characterShortcutEvents   " " → the transform, "\n" → the split
   └── the backspace, on both routes into the editor
```

**The pending edit is armed by an automatic edit and disarmed by the next
transaction that is not its own.** `editorState.transactionStream` carries
the transaction object, so "anything else happened since" is an identity
check rather than a guess about what the document looks like. Nothing about
it reaches `content_json`.

**The character shortcut list becomes an allow-list.** Today's deny-list
regains whatever the package adds at the next upgrade, which is the exact
failure this task exists to correct once. The events a note keeps are named
one by one; the marker events join them, and the whole set - the marker's
included - is held while the boxes show, which is `_heldWhileBoxesShow`
generalised rather than a second rule beside it.

**The command list stays a deny-list over the package's**, because forty
navigation commands named individually would drift the other way. What it
removes is named and short.

**The block map keeps page, paragraph and heading, and gains an error
builder** that draws an unknown node's delta as an ordinary line, and draws
nothing rather than throwing when there is no delta at all.

### Shapes rejected on the way

| Shape | Why not |
|---|---|
| Keep `bulleted_list` and render its marker inside the delta | The break `F008` measured comes from the marker being a widget outside the text run. Anything that leaves the node type in place leaves that seam, and leaves Enter to AppFlowy's block continuation. |
| A `checked`-style attribute saying "this line is a bullet" | It is a second model for something that is already text, it reaches `content_json`, and copying two lines would still not carry the markers. |
| Renumber from a watcher, or repair numbering on load | Keep does not: a committed edit leaves the gap. A repair pass would also write to a note nobody edited. |
| Answer the backspace by letting the deletion land and correcting it | Two transactions, so two undos, and it fires on deletions that were never automatic. |
| Validate the pending edit by re-reading the document at backspace time | Type a character and delete it and the document reads the same, so a stale pending edit re-arms itself. |
| Drop `pasteCommand` for the plain-text one | Weighed with the user on 2026-08-25 and left out: it would cost a rich paste its bold and italic. Filed instead. |

## Files to Modify

| File | Why it changes |
|---|---|
| `frontend/lib/notes/domain/list_marker.dart` | **new.** What a marker is and what follows one, as arithmetic over strings |
| `frontend/lib/notes/presentation/note_editor/marker_typing.dart` | **new.** The three automatic edits on an `EditorState`, each one transaction, and the pending edit they arm and the next transaction disarms |
| `frontend/lib/notes/presentation/note_editor/note_editor_style.dart` | the block map narrows to page, paragraph and heading and gains the error builder; the three `_Reorderable` list and quote subclasses go; `noteCharacterShortcutEvents` becomes an allow-list built with the marker events; the comment claiming slash commands still work is corrected, and the one about the marker being struck "for free" is rewritten for a marker that is text |
| `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` | passes an explicit `commandShortcutEvents`, owns the marker typing beside `_reorder` and `_checkedSection`, and registers the interceptor against the session's current `EditorState` - and again when the session swaps it |
| `frontend/test/notes/note_typing_test.dart` | the conversion tests become their opposite; the marker's own typing tests join them |
| `frontend/test/notes/note_editor_style_test.dart` | the padding test names block types the map no longer holds |
| `frontend/test/notes/checklist_view_test.dart`, `note_editor_screen_test.dart`, `note_line_reorder_test.dart`, `note_checkbox_test.dart` | fixtures built from `bulletedListNode()` and `dividerNode()` |
| `frontend/test/notes/list_marker_test.dart`, `marker_typing_test.dart` | **new** |
| `frontend/doc/architecture/editor.md` | what a note may carry and why it is narrower than AppFlowy's default |
| `frontend/doc/architecture/editor-screen.md` | the marker section and its traps; the `[] `-to-checkbox trap widens into the whole sweep |
| `doc/adr/0006-appflowy-editor-stays.md` | revisited: its "room to grow" is now a decided range |
| `doc/prototype.md` | the formatting line under *Feature checklist* names what a note carries |

## Task Checklist

1. **Establish the baseline** before the first edit: `fvm flutter analyze`,
   `fvm flutter test`, and note the passing count. The gate below is read
   against it.
2. **`list_marker.dart`**, with its tests. What has to be proven:
   - **`* ` at the start of a line is the only thing that transforms**,
     and only into `• `. `- ` and `1. ` are never rewritten
   - `• `, `- ` and `<digits>. ` are the markers read back off a line; a
     line is marked or it is not, and nothing else about it matters
   - the marker after `• ` is `• `, after `- ` is `- `, and after `n. `
     is `n+1. `
   - a renumber walks the lines that follow and stops at the first one
     carrying no numbered marker
3. **The three automatic edits on an `EditorState`**, each a single
   transaction. What has to be proven:
   - the transform replaces `* ` with `• ` and leaves the caret after the
     glyph, and it is the only edit that rewrites what was typed
   - Enter splits at the caret and the tail becomes the next item, marker
     first, whatever the caret's offset was - and with the caret at or
     before the marker's end it is an ordinary new line, because a tail
     that already carries a marker must not be given a second one
   - Enter on a line holding only a marker removes the marker and inserts
     no line
   - Enter inside a numbered run increments every following consecutive
     numbered line in the same transaction
   - the revert puts back the line, the caret and the numbers below it
   - one undo takes any of them back whole
4. **The pending edit.** Armed by an automatic edit, disarmed by the next
   transaction that is not its own. What has to be proven: the three
   backspace cases - insertion undone, transformation undone, and ordinary
   deletion once anything else has happened - each in its own test. Only a
   `• ` line has the middle case; nothing was transformed on a `- ` one.
5. **Both routes into the backspace**: a `CommandShortcutEvent` ahead of
   `backspaceCommand` in the app's list, and an
   `AppFlowyKeyboardServiceInterceptor` for the IME, delegating to the one
   rule. What has to be proven: the same three cases hold whichever route
   the delete came in on.
6. **The registration follows the session's `EditorState`**, including
   across the swap a held version causes, and is not attempted when the
   keyboard service is absent. What has to be proven: after the session
   replaces its state, an automatic edit is still undone by the backspace
   after it.
7. **`noteCharacterShortcutEvents` becomes an allow-list** carrying the
   marker events, and the whole set is held while the boxes show. What has
   to be proven: `> `, `---`, `` ` ``, `**`, `*italic*`, `~~`, `# `,
   `[text](url)`, `--`, `=>` and `/` all leave their characters as typed;
   and with the boxes on, `* ` stays literal, Enter writes no marker -
   not `• `, not `- `, not the next number - and the backspace is
   ordinary.
8. **The block map narrows to page, paragraph and heading**, and registers
   the error builder. What has to be proven: an unknown node's text is on
   screen, and a node with no delta at all renders without throwing.
9. **The editor is handed an explicit `commandShortcutEvents`.** What has
   to be proven: bold, italic, underline, H1, H2, body, undo, redo, copy,
   paste, cut, select-all and the caret motions still answer; highlight,
   strikethrough, code, the link menu, the todo toggle, H3, the table
   commands, indent and outdent do not.
10. **The continuous stroke.** What has to be proven: a ticked line reading
    `• milk` is struck in one run from the bullet to the last letter, with
    nothing painted to bridge it.
11. **Sweep the fixtures and the tests** that assert the old conversions or
    build documents out of the block types the map no longer holds.
12. **Documentation, in the same pass**:
    - `editor.md` - what a note may carry, and why it is narrower than
      AppFlowy's default
    - `editor-screen.md` - the marker, and its traps. The three routes a
      backspace arrives by and the keyboard service's `GlobalKey`
      belonging to the `EditorState` are both `trap:` material; the
      `[] `-to-checkbox trap widens into the whole sweep; and the trap
      *A heading and a quote do not render their children* names a block
      type a note can no longer hold, so it has to say that the heading
      is the half still standing
    - `ADR-0006` - revisited, so its `r1` reads as a decided range rather
      than an inherited default. Say there that `ADR-0007`'s `r8` keeps
      only its heading half, as a remark rather than an edit to that
      record
    - `doc/prototype.md` - the formatting line under *Feature checklist*
13. **Run the gate.**

**What `ADR-0006` may be told.** Its rationale carries two empirical
claims and no preference one, so `00-RULES.md` puts it at *re-measure
before proposing a change* - and the measurement is this task's own work:
what the toolbar offers, and what a note is now allowed to carry. The
record's own *Revisit when* names `F062` as the pass that does it. Land it
as a `revised:` entry the way `ADR-0007` records its own, saying that the
room to grow is now a decided range. **If the re-reading goes against
AppFlowy, that is a finding for the maintainer** - `super_editor` and
`flutter_quill` are still spikes nobody has run, and swapping the editor is
not inside this task under any reading.

## Boundaries

- **Do not touch the checklist.** `ChecklistView`, `ChecklistOrder`,
  `CheckedSection`, `drawn_rows.dart`, `note_line_gutter.dart`,
  `note_checkbox.dart`, `note_drag_handle.dart`, `reordering_line.dart`,
  `line_reorder_drag.dart` and `line_reorder_controller.dart` are
  `F008`/`F009`/`F010`'s finished work. The only contact this task may make
  is *reading* `ChecklistView.showsCheckboxes` to hold the marker
  machinery. A marker is text on a line and knows nothing about ticks,
  sinking, nesting or ranks. This binds the source; a *test fixture* built
  out of `bulletedListNode()` has to change, because the type it names is
  gone, and changing one asserts nothing about the checklist.
- **Add no node type, no attribute and no `DocumentRule`.** A marker is
  characters in the line's own delta and nothing else. Nothing that did not
  cross the wire before may start to
  (`ADR-0001`, `ADR-0007`, `ADR-0011`).
- **Replace no packaged service and fork nothing** (`ADR-0006`). The seams
  this task may use are the ones the package publishes: the builder map,
  `characterShortcutEvents`, `commandShortcutEvents`, `blockWrapper` and
  `registerInterceptor`.
- **Mutate no packaged global.** `standardBlockComponentBuilderMap` and the
  packaged `CommandShortcutEvent` singletons are one instance per process,
  shared by every editor - `_boxed` already builds fresh instances for that
  reason, and the same holds for anything new.
- **Do not touch paste or the link commands.** `pasteCommand`,
  `pasteTextWithoutFormattingCommand`, `openInlineLinkCommand` and
  `openLinksCommand` stay exactly as they are, and so does the `href` a
  pasted URL or phone number gets. A note that held a link before this task
  still shows and opens it after. Only `showLinkMenuCommand` and
  `formatMarkdownLinkToLink` go.
- **Renumber only inside the automatic edit.** No watcher, no repair pass,
  nothing on load, nothing in the document. Once an edit commits the
  markers are only text, gaps included.
- **Do not touch `documentPlainTextPreview`, `NoteCard` or the notes
  list.** Markers land in a preview because they are text; what a card
  draws with them is `F057`'s question.
- **Do not touch `_bodyIsEmpty`, `noteBodyPlaceholder`, `noteEditorStyle`
  or the line pitch** - `B015`'s and `F056`'s. Correcting the comment that
  claims slash commands still work is required; the placeholder's own rule
  must not change.
- **Do not touch `label_hashtag.dart`, `HashtagLabelPicker` or
  `InlineLabelPicker`.** Dropping `formatSignToHeading` is the whole of
  what `#` needs from this task.
- **Do not reopen `ADR-0007`.** `D008` wrote it up four days ago and its
  rationale is about a decision this task does not touch: one note kind,
  the additive box, the forced sink, the flat indent. That the quote block
  is gone is a remark for `ADR-0006`'s revision, not a re-measurement of
  `r8` - whose heading half is what carried it anyway.
- **Add no dependency.**

## Definition of done

Run from the repository root. The greps are narrow on purpose: each names
something only this change can move.

```sh
cd frontend && fvm dart format .                                # 0 changed
cd frontend && fvm flutter analyze                              # No issues found!
cd frontend && fvm flutter test                                 # all green, above the baseline
cairn arch check                                                # no findings

# the sweep happened, and in the shape the plan asks for
grep -rn '\.\.\.standardBlockComponentBuilderMap' frontend/lib/           # nothing
grep -rn 'standardCharacterShortcutEvents' frontend/lib/                  # nothing
grep -rn '_ReorderableQuote\|_ReorderableBulletedList\|_ReorderableNumberedList' frontend/lib/   # nothing
grep -rn 'Slash commands still' frontend/lib/                             # nothing

# the machinery is there and reachable
test -f frontend/lib/notes/domain/list_marker.dart
grep -rn 'errorBlockComponentBuilderKey' frontend/lib/notes/              # matches
grep -rn 'AppFlowyKeyboardServiceInterceptor' frontend/lib/notes/         # matches
grep -n 'commandShortcutEvents:' frontend/lib/notes/presentation/note_editor/note_editor_screen.dart   # matches

# the records that had to move with it
grep -n 'revised:' doc/adr/0006-appflowy-editor-stays.md                  # matches
```

**By hand, on a device or an emulator** - the backspace rule is the half a
widget test cannot reach, because a soft keyboard is what makes the IME
route real:

- `* ` becomes `• `; one backspace gives `* ` back; a second gives `*`
- `- ` stays `- `, and no backspace turns it into anything else
- Enter on `• milk` writes `• ` and one backspace empties the line without
  removing it; the same on `- milk`, which writes `- `
- `2. two` with the caret after `two`, Enter, then backspace: the lines
  below shift down and come back
- type a character between the automatic edit and the backspace, and the
  backspace is ordinary deletion

## Risks

| Risk | What would show it |
|---|---|
| The interceptor is registered once at open, and the keyboard service's `GlobalKey` belongs to the `EditorState`. A version arriving under a live editor mints a new one with an empty interceptor list | The three backspace cases pass on a fresh note and stop working on a phone after a remote version lands - and only on a phone, so the desktop tests stay green |
| A read-only note on a phone passes `disableKeyboardService`, so there is no service to register with | A null deref when a trashed note is opened on Android |
| The error builder is handed a node with no delta - a `divider` in a document that predates the sweep | A throw while rendering, on exactly the documents the builder exists to rescue |
| Enter with the caret inside or before the marker | `• • milk`: the tail keeps the marker it was sliced with and is given another |
| Renumbering reads paths that the transaction it is being built into has already moved | Numbers land on the wrong lines, or a line is edited twice, on a run of three or more |
| The allow-list drops something the editor needs to type at all - `insertNewLine` above all | An unmissable failure: return stops working. Cheap to catch, listed because an allow-list is where it happens |
| The stroke's continuity is asserted by eye rather than measured | The test passes on a marker the renderer still draws in two runs. It has to be read off the rendered line, not off the style |
| `F008`'s hold reaches the transform but not the Enter continuation | A checklist grows `• ` markers as the user presses return, which is the one thing `F008` was accepted for not doing |
