# Result

## Commit

```
feat(editor): turn a note's lines into a checklist, and back

Checkboxes are a rendering mode over the note rather than a second kind
of note (ADR-0007). Two attributes carry all of it, both inside the
document and therefore inside content_json: `checkboxes` on the root
says the mode is on, `checked` on a line says it is ticked. A line keeps
its own block type and gains a box in front of it, so an H1 stays H1 and
a bulleted line keeps its bullet, and turning the mode off leaves the
note exactly as it was.

Before this the add sheet's Checkboxes entry opened the placeholder
dialog, and AppFlowy's own `[] ` shortcut quietly made a todo_list node
the app had no other way to produce.

Closes F008
```

## Summary

The checkbox toggle Keep's users expect, built as a view over one content
model. The mode is turned on from the editor's add sheet and managed from a
new overflow menu that exists in the app bar only while it is on: hide,
uncheck everything, or delete what is ticked. Hiding a list that still has
ticks asks whether to delete those lines first.

Where to look, in the order the change reads:

- `notes/domain/checklist_view.dart` — the rules and the four commands, over
  an `EditorState` and nothing else. Everything below is thin over it.
- `note_editor_style.dart` — what a note's editor is configured with, which
  is now three things rather than two: the block builders (five of them now
  carry a checkbox slot and a struck style), the `blockWrapper` that dims a
  ticked row, and the character shortcuts.
- `note_editor_screen.dart` — the menu in the app bar, and the one add-sheet
  entry that leads somewhere.

Nothing crosses the wire that did not before: no schema change, no snapshot
payload change, no migration, and nothing a blind server could read.

## Changes

| File | What it now does |
|---|---|
| `frontend/lib/notes/domain/checklist_view.dart` | **new.** The mode's rules: `isShowing`, `hasCheckedItems`, `lines`, and `show` / `hide` / `uncheckAll` / `deleteCheckedItems` / `setChecked`. Each command is one transaction and a no-op when it would change nothing. Deleting the last line leaves an empty one, in the same transaction |
| `frontend/lib/notes/presentation/note_editor/note_editor_style.dart` | five text builders gain the box slot and a struck style for a ticked line; exports `dimCheckedLines` (the row's dim), `noteCharacterShortcutEvents` (Keep's set), `noteHeadingTextStyle`, `noteBodyFontSize`, `noteBodyLineHeight` |
| `.../widgets/note_checkbox.dart` | **new.** The box: one per line, on its first visual line, never taller than a body line, refusing the tap on a note that may not be written, and carrying its state in semantics |
| `.../widgets/checklist_menu.dart` | **new.** The app bar's menu, present only while the mode is on, watching the document root so it arrives with the boxes |
| `.../widgets/delete_checked_items_dialog.dart` | **new.** `Delete checked items?` — Delete, Keep, or dismissed, which cancels the hide |
| `.../note_editor_screen.dart` | the menu in the app bar; the editor gets `noteCharacterShortcutEvents` and `dimCheckedLines`; answers the add sheet, and omits its `Checkboxes` entry while the mode is on |
| `.../widgets/add_to_note_sheet.dart` | `NoteAddition` gains `writes`; the sheet takes `readOnly` and `omit` |
| `.../widgets/editor_bottom_bar.dart` | the add button reports the choice instead of opening the placeholder dialog |
| `frontend/lib/core/theme/app_theme.dart` | `checkedLineOpacity` and `noteCheckbox` |
| `frontend/doc/architecture/editor-screen.md` | a section on the mode, and four `trap:` blocks |
| `frontend/doc/architecture/editor.md` | the paragraph predicting a checklist might force an editor swap, brought in line with what was actually needed |
| `doc/prototype.md` | the checkbox bullet says what is true; it stays unchecked because `F010` finishes the feature |

Tests: `checklist_view_test.dart`, `note_checkbox_test.dart` and
`note_typing_test.dart` are new; `note_editor_style_test.dart`,
`note_editor_screen_test.dart`, `editor_bottom_bar_test.dart` and
`note_editor_line_pitch_test.dart` are extended.

## Tests

The plan's done gate, all of it:

```
cd frontend && fvm dart format .                     clean
cd frontend && fvm flutter analyze                   No issues found!
cd frontend && fvm flutter test                      All tests passed!  (1486)
grep -rn "TodoListBlockKeys" frontend/lib/           nothing
grep -rn "ChecklistView" .../note_editor_screen.dart 2 hits
grep -n "showNotYetImplementedDialog" .../editor_bottom_bar.dart
                                                     2 hits (class doc,
                                                     _MoreButton) — the
                                                     add button's is gone
```

The baseline before the first edit was 1392 passing and analyze clean
(`40-log.md`); this branch adds 64 tests and `F061` landed on `main` with 30
more while it was open. **The figures above are from after the rebase onto
`0a21fa1`**, so they are the tree this lands on rather than the one the work
was written against. The rebase took no conflicts; regenerating `lib/_gen`
was needed, because `F061` added a field to a `@freezed` class.

What they cover, beyond the plan's list: a nested line is a line; unticking
removes the attribute rather than storing false; deleting every ticked line
leaves one to type into; the add sheet's entry is absent-while-on and
greyed-while-read-only, which are two different statements; a note frozen by
sync disables the menu without a notice, where the trash disables it with
one.

**The by-hand pass in the plan's done gate has not been run.** It needs a
device and most of it is visual — the two stroke weights, the gap between a
bullet's stroke and its words, the caret inside a dimmed line. Everything it
asks about that can be asserted is asserted above; what is left is judgement
about how it looks. The one item it lists that the tests cannot stand in for
is the last risk in `30-plan.md`: whether `Opacity` over an editable block
makes the caret in a ticked line read as broken rather than as "this item is
done". If it does, the route out is written down there.

## Documentation

Updated:

- `frontend/doc/architecture/editor-screen.md` — a new section, *Checkboxes
  are a mode over the note, not a kind of note*, and four traps: the
  always-visible slot is `actionTrailingBuilder`; a `blockWrapper` is applied
  outside the block's own `Consumer`; AppFlowy's standard shortcuts turn
  `[] ` into a checkbox; `ThemeData.textTheme` has no font sizes until
  `Theme.of` localises it. The app-bar paragraph and the bottom-bar
  placeholder paragraph are corrected — checkboxes are no longer one of them.
- `frontend/doc/architecture/editor.md` — the ADR-0006 paragraph. It expected
  the checklist to be app-layer work built on AppFlowy's `todo_list` node;
  half of it is now built, and deliberately not on that node.
- `doc/prototype.md` — the checkbox bullet.

Deliberately left alone:

- **`doc/adr/0007`** — `D008` owns it, and nothing here contradicts it.
- **No new ADR.** Every judgement call this task made was one the plan
  already framed; nothing was settled with the user during execution that
  outlives the task.
- **`doc/toolbox.md`** — no command was added or changed.
- **`documentPlainTextPreview` and `NoteCard`** — `F057`'s, per the plan's
  boundaries. A checklist's card shows its lines as text, as before.

## Follow-up

- **`F010`** (order and nesting) inherits one consequence of the dim, already
  written down in the plan's boundaries: `blockWrapper` is applied per
  top-level item and `Opacity` dims a subtree, so once lines nest, a ticked
  parent will dim its unticked children. The route out is explicit colours in
  three places rather than an opacity.
- **`F062`** (list markers as text) removes the ~7dp break between a struck
  bullet and its struck words as a side effect. It is the block model, not
  the rendering, and was left alone here on purpose.
- **The heading table is now in two packages.** `note_editor_style.dart`
  carries AppFlowy's `[32, 28, 24, 18, 18, 18]` so that the stroke weight can
  be computed from the same numbers the heading is sized with. An
  `appflowy_editor` upgrade that restyles headings will not move ours;
  `note_editor_style_test.dart` pins 28, 24 and 18, so it fails as a
  difference rather than drifting.
