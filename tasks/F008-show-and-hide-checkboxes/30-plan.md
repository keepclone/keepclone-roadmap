# Analysis

## What the editor does today

- `note_editor_screen.dart:252` builds one `AppFlowyEditor` over
  `EditorSession.editorState`. It passes `blockComponentBuilders` and
  `editorStyle` and **no** `characterShortcutEvents`, so
  `standardCharacterShortcutEvents` applies
  (`appflowy_editor/.../service/editor.dart:52`).
- The same set contains `formatMinusToBulletedList`,
  `formatAsteriskToBulletedList` and `formatNumberToNumberedList`
  (`standard_block_components.dart:67-72`), which is how `- ` and `* `
  become `bulleted_list` blocks today. Keep suppresses that while
  checkboxes are on, and so does this task.
- That standard set contains four bracket shortcuts
  (`standard_block_components.dart:82-87`) which convert a line whose whole
  text is `[]`, `-[]`, `[x]` or `-[x]` into a `todo_list` node on the next
  space. They are live today: `[ ] ` does nothing because of the inner
  space, `[] ` does convert. Removing them is part of this task.
- `noteBlockComponentBuilders` (`note_editor_style.dart`) spreads
  `standardBlockComponentBuilderMap` and replaces only the paragraph
  builder, to drop its 4px vertical padding and carry the body placeholder.
- `TextMarkup` (`notes/domain/text_markup.dart`) is the shape to copy: a
  domain class built per frame from an `EditorState`, holding no state, with
  the rules in it and the widgets thin over it.
- The app bar carries `_PinAndArchive` and nothing else; the bottom strip is
  either `EditorBottomBar` or `MarkupToolbar`.
- `NoteAddition.checkboxes` already exists in `add_to_note_sheet.dart` and
  opens `showNotYetImplementedDialog`. `NoteAction` has no checkbox entry.

## The model this task writes

No node type changes and no node type is added. The checkbox is additive.

```yaml
document:
  root:                                     # data: { checkboxes: true }
    - paragraph:      { checked: true }     # ticked line
    - heading:        { level: 1, checked: false }
    - bulleted_list:  { checked: false }
    - divider:        {}                    # no delta, so no box
```

- **A line is any node carrying a delta**, at any depth. A divider or an
  image has none and gets no box.
- **`checkboxes` on the document root is the mode.** `Document.update`
  special-cases the empty path - "if the path is empty, it means the root
  node" (`core/document/document.dart:146`) - so
  `transaction.updateNode(document.root, ...)` is an ordinary, undoable,
  persisted transaction. `Node.toJson` emits `data` whenever attributes are
  non-empty, so it round-trips through `content_json` untouched.
- **Nothing crosses the wire that did not before.** It is all inside the
  document blob: ADR-0001 and ADR-0011 are unaffected, there is no drift
  migration and no snapshot payload change.

## How the box gets in front of a line

Every text-bearing block component ends with

```dart
if (widget.showActions && widget.actionBuilder != null) {
  child = BlockComponentActionWrapper(...);
}
```

and that wrapper lays out `Row[ actionBuilder-slot, actionTrailingBuilder,
Expanded(content) ]`. The **`actionBuilder` slot is hover-gated** by a
`Visibility` driven by a `MouseRegion`; the **`actionTrailingBuilder` is
rendered unconditionally**. So the trailing builder is the always-visible
leading slot, and it is where the checkbox goes.

Verified present in all five text blocks this app produces: paragraph,
heading, quote, bulleted_list, numbered_list.

Rebuilds come for free. `BlockComponentContainer` wraps each node in
`ChangeNotifierProvider<Node>` + `Consumer<Node>`
(`renderer/block_component_container.dart:24`), so:

| change | notifies | effect |
|---|---|---|
| `checked` on a line | that node | that line rebuilds: box and text style |
| `checkboxes` on the root | the root | the page rebuilds, so every line re-asks `showActions` |

`EditorState.reload()` (`editor_state.dart:460`, `document.root.notify()`)
is the fallback lever if the root-attribute rebuild proves not to reach the
items.

## Where a checked line is struck, and where it is dimmed

Two different mechanisms, because they answer two different questions.

- **The stroke is a text decoration**, set through
  `configuration.textStyle`. It follows the text: **every visual line of a
  wrapped item**, ending where the text ends rather than at the note's right
  edge. A rule painted across the row instead would strike one visual line
  of a wrapped item and run on through empty space, and reproducing what the
  decoration does means laying the text out and measuring it.
- **Every struck line gets the same stroke weight**, whatever its size -
  Keep strikes an H2 no harder than body text. This is the one thing the
  decoration does *not* give for free: `decorationThickness` is a multiplier
  over the font's own strike thickness, which is itself proportional to the
  font size, so an untouched H1 would be struck at 28/16 of a body line's
  weight. Pin it: `decorationThickness: bodyFontSize / lineFontSize`, which
  makes the painted thickness constant.
  That needs the line's font size, which for a heading is AppFlowy's own
  hardcoded `[32, 28, 24, 18, 18, 18]` indexed by level
  (`heading_block_component.dart:206`) - level 1 is 28 and level 2 is 24.
  Do not mirror that list. `HeadingBlockComponentBuilder` takes
  `textStyleBuilder: (int level) => TextStyle`, so pass one carrying
  **exactly today's numbers** - 28 for H1, 24 for H2, `FontWeight.bold` -
  and compute the thickness from the same table. It is a move, not a
  restyle: nothing about how a heading looks may change.
  It reaches the list markers for free: `_BulletedListIcon` and
  `_NumberedListIcon` are `Text` widgets drawn with
  `textStyleWithTextSpan()`, which *is* `configuration.textStyle(node)`
  (`bulleted_list_block_component.dart:136`,
  `numbered_list_block_component.dart:150`). So a checked bulleted line has
  its `●` struck and a numbered one its `1.`, with no `iconBuilder` and
  nothing else to write - and reaching for `iconBuilder` later would lose
  it. The checkbox is ours and does not take the decoration.

  **The stroke is two runs rather than one, and that is accepted here.** In
  Keep the marker is a character in the line's own text, so its stroke is
  continuous with the text's; in this app it is a `bulleted_list` block with
  its own 26dp column and 4dp padding, so roughly 7dp between the two
  strokes stays clear. That difference is the block model, not the
  rendering, and it is a separate task's to remove - see Boundaries. Do not
  paint over it here.
- **The dim is the whole row.** `AppFlowyEditor` takes a `blockWrapper`
  (`BlockComponentWrapper = Widget Function(BuildContext, {Node, Widget})`,
  applied per block in `page_block_component.dart`), so one `Opacity` there
  covers the box, the list marker, the text, and whatever `F009` adds to the
  row later. Dimming through the text style alone would leave a checked item
  with a full-strength checkbox and a full-strength bullet.

So `configuration.textStyle` carries the decoration and **no colour**, and
the wrapper carries the opacity. Doing both in both places double-dims.

## Why strike-through composes with H1

`TextStyleExtensions.combine` merges decorations
(`TextDecoration.combine([...])`) and passes colour through
`TextStyle.copyWith`, which keeps the receiver's value when the argument is
null. A heading applies `configuration.textStyle` first and its own
`defaultTextStyle(level)` - fontSize and fontWeight only - second. So a
strike-through and a dimmed colour set through `configuration.textStyle`
survive on a heading, and the heading keeps its size.

## What Enter carries onto the next line

Nothing does, on any of the paths - **corrected during execution**, see
`40-log.md`.

- **A paragraph or a heading is safe.** `insertNewLine`
  (`command/text_commands.dart:63`) builds a fresh `paragraphNode` carrying
  a `delta` and, if the line had one, `blockComponentTextDirection` - and
  nothing else. `insertNewLineAfterHeading` inserts a bare `paragraphNode()`.
  Neither can carry `checked`.
- **A bulleted or numbered line is safe too.** Preparation read
  `insertNewLineInType`
  (`base_component/insert_newline_in_type_command.dart:39-44`) as spreading
  the *source* line's attributes. It does not: the `node` in that closure is
  the parameter `insertNewLine` passes its `nodeBuilder`, which is the freshly
  built `paragraphNode` carrying only the sliced delta and the text
  direction. So `{...node.attributes}` spreads the new node's own attributes,
  the block type is what `insertNewLineInType` adds, and `checked` never
  reaches the new line.

There is therefore no place a tick leaks forward, and step 10 has nothing to
stop. The tests it named stay: they are what pins the behaviour.

# Implementation Strategy

Four pieces, in dependency order: the domain rules, the rendering, the
controls, the shortcut removal.

**Rejected on the way:**

- *Convert paragraphs to `todo_list` nodes* - what the task originally said.
  It cannot keep a heading a heading or a bullet a bullet, which is the
  behaviour asked for, and it makes the toggle lossy.
- *A `shows_checkboxes` column on the note record* - a schema change, a
  snapshot payload change and a second place for a note's state to live, to
  carry something that is a property of the document.
- *Mutating `standardBlockComponentBuilderMap`'s builder instances* -
  `showActions`, `actionBuilder` and `configuration` are public mutable
  fields on `BlockComponentBuilder`, so it would work and would also mutate
  a global shared by every editor and every test in the process. Fresh
  instances instead.
- *A custom `BlockComponentWidget` wrapping each block* - `build` must
  return a `BlockComponentWidget`, so wrapping means reimplementing the
  interface for five block types. The action slot is the packaged hook.

# Files to Modify

| File | Why |
|---|---|
| `frontend/lib/notes/domain/checklist_view.dart` | **new.** The rules: what the mode is, what a line is, and the four commands |
| `frontend/lib/notes/presentation/note_editor/note_editor_style.dart` | five text builders get the box slot and the checked text style |
| `frontend/lib/notes/presentation/note_editor/widgets/note_checkbox.dart` | **new.** The box itself |
| `frontend/lib/notes/presentation/note_editor/widgets/checklist_menu.dart` | **new.** The app bar's overflow menu |
| `frontend/lib/notes/presentation/note_editor/widgets/delete_checked_items_dialog.dart` | **new.** The question hiding asks |
| `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` | the menu in the app bar; drops the four bracket shortcuts; wires the add sheet's entry to the mode |
| `frontend/lib/notes/presentation/note_editor/widgets/add_to_note_sheet.dart` | `NoteAddition` gains `writes`, and the sheet learns to omit an entry |
| `frontend/lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart` | the add button reports the checkbox choice instead of opening the placeholder dialog |
| `frontend/lib/core/theme/app_theme.dart` | the checked line's colour, and the box's |
| `frontend/test/notes/checklist_view_test.dart` | **new.** The domain rules |
| `frontend/test/notes/note_editor_style_test.dart` | which nodes get a slot, and what a checked line's style is |
| `frontend/test/notes/note_editor_screen_test.dart` | the menu, the dialog, read-only and trash |
| `frontend/test/notes/editor_bottom_bar_test.dart` | the add sheet's entry: present, absent, disabled — and the existing loop that expects every entry to say it is not built yet |
| `frontend/test/notes/note_editor_line_pitch_test.dart` | a boxed line is one line high |
| `frontend/doc/architecture/editor-screen.md` | what the app bar carries is no longer only pin and archive; two traps |
| `frontend/doc/architecture/editor.md` | the paragraph predicting the checklist may force an editor swap |
| `doc/prototype.md` | the checkbox bullet, reworded to what is true after this task |

# Task Checklist

1. **`ChecklistView`** in `notes/domain/`, taking an `EditorState`, holding
   no state, mirroring `TextMarkup`:
   - `static const checkboxesKey = 'checkboxes'`, `checkedKey = 'checked'`
   - `bool get isShowing` - the root's `checkboxes` is true
   - `bool get hasCheckedItems`
   - `Iterable<Node> get lines` - every node with a delta, depth-first
   - `Future<void> show()` - sets the root flag. One transaction. Writes
     nothing when already showing.
   - `Future<void> hide({bool deleteCheckedItems = false})` - clears the
     root flag, removes `checked` from every line, and deletes the ticked
     lines when asked. **One transaction**, so one undo takes all of it
     back.
   - `Future<void> uncheckAll()`, `Future<void> deleteCheckedItems()`
   - `Future<void> setChecked(Node line, bool checked)`
   - Every command is a no-op when it would change nothing, the rule
     `TextMarkup.toggleBlockStyle` already follows: an idle press must not
     queue a snapshot of an unchanged note.
   - Unlike `TextMarkup`, these act on the whole document and need no
     selection. Say so in the class doc.
2. **`note_editor_style.dart`**: `noteBlockComponentBuilders` keeps its
   spread of the standard map, then replaces paragraph, heading, quote,
   `bulleted_list` and `numbered_list` with fresh instances that each carry
   - `configuration`: the existing paragraph configuration for paragraph,
     and for all five a `textStyle` that adds `TextDecoration.lineThrough`
     when the node is checked - **the decoration only, no colour**, because
     the dim is the row's and setting it here too would dim twice;
   - `showActions = (node) => ChecklistView.showsCheckboxes(node) &&
     node.delta != null` - read off the node's own document, so no map is
     rebuilt when the mode flips;
   - `actionTrailingBuilder` → `NoteCheckbox(node: ...)`;
   - `actionBuilder` left as the packaged empty box. **F009's drag handle
     goes there** - do not fill it.
3. **The dim**: `note_editor_style.dart` also exports the `blockWrapper`
   the screen passes to `AppFlowyEditor` - an `Opacity` over a checked
   line's whole row, and the identity otherwise. It lives beside the
   builders because what a note's editor is configured with belongs in one
   file.
4. **`NoteCheckbox`**: one box per line, however many visual lines that line
   wraps to, **aligned to the first of them** - the action wrapper's Row is
   already `CrossAxisAlignment.start`, so do not centre the box over the
   block. An icon box (`Icons.check_box_outline_blank` /
   `Icons.check_box`) sized to the body line, reading `checked` off the node
   and calling `ChecklistView.setChecked`. It must
   - **not change the line's height** - widen the tap target horizontally
     only;
   - refuse the tap when `editorState.editable` is false, so a read-only or
     trashed note shows its boxes and does not tick them;
   - not move the caret: an opaque `GestureDetector`, the way AppFlowy's own
     `_TodoListIcon` does;
   - carry a `Semantics` label saying checked or unchecked - it is a new
     icon-only control and `B012` should not inherit it.
5. **`ChecklistMenu`**: a `PopupMenuButton` in the app bar's `actions`,
   after `_PinAndArchive`, built only while `ChecklistView.isShowing`:
   `Hide checkboxes`, then `Uncheck all items` and `Delete checked items`
   while anything is ticked. All three write, so all three are disabled on a
   read-only note and in the trash, answering a tap through the screen's
   `_sayItCannotBeEdited` the way the bottom bar's controls do.
6. **The hide question**: with at least one line ticked, `Hide checkboxes`
   opens `Delete checked items?` with `Delete` and `Keep`. Dismissing it
   cancels the hide. `Uncheck all items` and `Delete checked items` ask
   nothing - both are one undoable transaction and the bottom bar offers
   undo.
7. **`NoteAddition` gains `writes`**, exactly as `NoteAction.writes`, and
   `showAddToNoteSheet` gains the two parameters that follow from it -
   `readOnly`, which greys the entries that write the way
   `showNoteActionsSheet` does (`note_actions_sheet.dart:111`), and what to
   leave out, so `checkboxes` is absent while the mode is on. Absent and
   greyed answer two different questions: the mode is already on, versus
   this note cannot be written. `_AddToNoteButton` reports the choice; the
   screen calls `ChecklistView.show()` for `checkboxes` and keeps
   `showNotYetImplementedDialog` for the other four. Keep the switch
   exhaustive, for the reason `_MoreButton` gives.
8. **Drop the four bracket shortcuts**: pass
   `characterShortcutEvents: standardCharacterShortcutEvents` minus
   `formatEmptyBracketsToUncheckedBox`,
   `formatHyphenEmptyBracketsToUncheckedBox`,
   `formatFilledBracketsToCheckedBox` and
   `formatHyphenFilledBracketsToCheckedBox`. Name the list in
   `note_editor_style.dart` beside the builders, so what a note's editor is
   configured with is in one file.
9. **Suppress the list conversions while the mode is on.** Keep does not
   turn a typed `- ` into a bullet while checkboxes are active, and neither
   should this. `CharacterShortcutEvent`'s `key`, `character` and `handler`
   are all public, so wrap the three conversions in an event whose handler
   returns false while `ChecklistView(state).isShowing` and delegates
   otherwise. Wrapping rather than filtering, so the answer follows the mode
   without the editor being rebuilt when it flips.
   Leave what `insertNewLineAfterBulletedList` and its numbered twin do
   to the block type alone: a line that already *is* a bulleted list
   should still continue as one. They are wrapped for one reason only, in
   step 10. Keep's Enter, backspace and copy behaviour over markers is
   `F062`'s, not this task's.
10. **A new line starts unticked** - and needs no code. **Corrected during
   execution**: see *What Enter carries onto the next line* above. Every
   insertion path builds the new node from a fresh paragraph rather than
   from the line above, so nothing wraps `insertNewLineAfterBulletedList` or
   its numbered twin. Keep's own answer is the same one this already gives:
   Enter on a ticked item gives an unticked item. The two tests named below
   are what holds it.
11. **Tests**, per the checklist below.
12. **Docs**: the two traps and the three pages named in Files to Modify.
    Use `doc/architecture/traps/schema.yml` for the `trap:` blocks:
    - *The always-visible slot in front of a block is
      `actionTrailingBuilder`, not `actionBuilder`* - the latter is
      hover-gated by a `MouseRegion`, so a box put there is invisible on a
      phone. Binds `note_editor_style.dart`.
    - *AppFlowy's standard character shortcuts turn `[] ` into a checkbox* -
      and did so in this app until this task. Binds
      `note_editor_screen.dart`.

## What the tests must cover

```yaml
domain (checklist_view_test.dart):
  - showing sets the root flag and touches no line
  - a heading keeps its level and its delta across show and hide
  - a bulleted line keeps its type across show and hide
  - inline bold survives show and hide
  - hiding drops every tick
  - hiding with deleteCheckedItems removes exactly the ticked lines
  - hiding is one transaction, so one undo restores the note
  - show on a showing note writes no transaction
  - a divider gets no box and is not a line
widget:
  - the app bar has no menu until the mode is on
  - Uncheck all / Delete checked appear only while something is ticked
  - hiding a ticked list asks first; dismissing changes nothing
  - the add sheet omits Checkboxes while the mode is on
  - the add sheet disables Checkboxes on a read-only note
  - a box on a read-only note does not tick
  - a boxed line is the same height as a plain one
  - a checked line's box and list marker are dimmed, not only its text
  - a checked line's stroke is a text decoration, not a painted rule
  - a checked bulleted line's bullet is struck, and a numbered line's number
  - a checked line's checkbox is not struck
  - a struck H1, a struck H2 and a struck body line are painted with the
    same stroke thickness
  - a heading's font size is unchanged by taking over its `textStyleBuilder`
  - a checked line that wraps has one checkbox, on its first visual line,
    and a stroke through every visual line
  - typing "[]" then space leaves the text alone
  - typing "- " with the mode on leaves the text alone
  - typing "- " with the mode off still makes a bulleted line
  - return at the end of a ticked line gives an unticked one, on a plain
    line and on a bulleted one
  - `and every one of them says it is not built yet` loops over
    `NoteAddition.values` today and will fail on `checkboxes`: that entry
    now does something, and the loop has to say which one is the exception
```

# Boundaries

- **`F009` owns the drag handle.** Leave `actionBuilder` - the hover-gated
  slot - empty and untouched.
- **`F010` owns order and nesting.** A ticked line stays where it is; no
  checked section, no collapsing, no indentation. It also inherits one
  consequence of the dim: `blockWrapper` is applied to top-level items and
  `Opacity` dims a subtree, so a checked parent would dim its unchecked
  children. The route out is explicit colours in three places - this task's
  `NoteCheckbox`, the `iconBuilder` on the bulleted and numbered builders,
  and the text style - and it is not worth taking before there is nesting.
- **`F057` owns the card.** Do not touch `documentPlainTextPreview` or
  `NoteCard`: a checklist's card shows its lines as text, as today.
- **`D008` owns ADR-0007.** Do not edit the ADR. `doc/prototype.md`'s
  checkbox bullet is reworded here rather than left false, but stays under
  *Planned, not built yet*, because `F010` is what finishes the feature.
- **Do not touch `TextMarkup`.** H1/H2/Aa already work correctly on a boxed
  line: `_restyled` copies `Attributes.from(node.attributes)`, so `checked`
  survives a block-style change and the box stays.
- **Do not touch the wire, the schema or the persistence funnel** -
  `NoteService.recordTransaction`, `EditorSession._onTransaction`,
  `documents`, the snapshot payload, `payload_format`. Every change here is
  inside `content_json`.
- **Do not introduce `todo_list`.** `grep -rn "TodoListBlockKeys"
  frontend/lib/` must return nothing when this is done. No migration for a
  node an old build could have produced: there is no production system.
- **Do not close the bullet gap, and do not rework lists.** A bulleted line
  made before the boxes went on keeps its `bulleted_list` block and the ~7dp
  break in its stroke. Keep's model - the marker as a character in the
  line's text, Enter continuing it, backspace eating both characters, a
  selection copying it as plain text - is `F062`, filed since this plan
  was first written and depending on this task, and it removes the break as
  a side effect. It bears on `F017` and `F045` too, which is why it is not
  folded in here.
- **Do not add a dependency.** Everything used here is in
  `appflowy_editor` 6.2.0 and Material.

# Definition of done

```sh
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze                    # no issues
cd frontend && fvm flutter test                       # all green
grep -rn "TodoListBlockKeys" frontend/lib/            # returns nothing
grep -rn "ChecklistView" frontend/lib/notes/presentation/note_editor/note_editor_screen.dart
                                                      # the screen answers NoteAddition.checkboxes
grep -n "showNotYetImplementedDialog" frontend/lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart
                                                      # three hits today - the class doc, _AddToNoteButton, _MoreButton.
                                                      # _AddToNoteButton's has to be gone; the other two stay
```

By hand on a device, because most of this is visual:

- turn checkboxes on over a note holding an H1, a bulleted line and a plain
  line with a bold word in it; every line gains a box and none of the three
  changes how it renders
- tick the bulleted line: the bullet is struck with the text, the box is
  not, and the gap between the two strokes reads as spacing rather than as a
  mistake
- tick the H1 and a body line: both strokes are the same weight
- tick a line long enough to wrap: one box beside its first line, and a
  stroke through every line of it
- tick two, close the note, reopen it: the boxes and the ticks are there
- hide, choose `Keep`: the lines are all still there, unboxed and unstruck
- show again: every box is empty
- type `[]` and a space on an empty line: the characters stay

# Risks

| Risk | What would show it |
|---|---|
| The root-attribute transaction does not rebuild the items, so the boxes appear only after the next keystroke | the widget test that flips the mode and expects boxes in the same pump. Lever: `EditorState.reload()` |
| The box makes a boxed line taller than a plain one, and a note's line pitch stops being uniform - the defect `B015` fixed | `note_editor_line_pitch_test.dart`, extended to a boxed line |
| A tap on the box moves the caret or opens the keyboard | the widget test that ticks a box and asserts the selection did not move |
| A future `appflowy_editor` gates `actionTrailingBuilder` on hover the way `actionBuilder` is gated, and every box vanishes on a phone | the widget test that finds a box without a pointer over the line |
| Taking over the heading's `textStyleBuilder` changes how a heading looks | the style test pinning 28 and 24, and the by-hand pass over a note with an H1 in it |
| `insertNewLine` carries `checked` onto the next line | the widget test for return at the end of a ticked line |
| `Opacity` over an editable block dims the caret and the selection highlight inside a checked line | the by-hand pass: tap into a checked line and look at the caret. If it reads as broken rather than as "this item is done", fall back to explicit colours, as under `F010` above |
