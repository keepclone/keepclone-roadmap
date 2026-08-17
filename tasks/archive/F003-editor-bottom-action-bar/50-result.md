# Result

## Commit

```
feat(editor): give the editor its bottom bar, placeholders and all

The editor had five app-bar actions and nothing else. `EditorBottomBar` adds
the bar from the product spec — add, colour, undo, redo, more, left to right
— with three bottom sheets behind it.

Most of what it offers is not built: attachments and checkboxes behind the
plus, note colour behind the palette, search, delete, copy and send behind
the more button. Each opens one plain not-yet-implemented dialog rather than
being absent, which is the point of the task: the shape of the editor is
decided once, and each entry is wired by the task that builds its feature
(F007, F008, F013, F014, F015, F022). Only labels leads anywhere today.

Undo, redo and labels leave the app bar, which keeps pin and archive. One
screen with two controls for one action is worse than either alone.
```

## Summary

The editor now has the bar the product spec describes, and it is mostly
promises — deliberately. **The placeholders are the deliverable**: they make
the shape of the finished editor visible while the features behind them are
still six separate tasks.

**Left to right: add, colour, undo, redo, more.** Undo and redo appear as a
pair once there is any history and are otherwise absent. `canRedo` is only
ever true directly after an undo, so showing each with its own stack would
shift the rest of the bar sideways on every undo and redo.

**Each sheet returns the choice; the bar decides what a choice can do.**
`showAddToNoteSheet` and `showNoteActionsSheet` pop with an enum value, the
way the notes list's `showSortOrderSheet` pops with a sort order. "Which of
these is built" is one exhaustive `switch` in the more button rather than
five `Navigator` calls spread through sheet rows — so when `F007` wires
delete, the compiler names the place.

**The more sheet is titled with when the note was last edited**, through the
same `relativeTime` sync uses for its last successful sync. One phrasing for
"how long ago", and no second opinion about when a note changed.

**The palette sheet is empty on purpose.** Where the palette lives is settled
here; which colours it holds and where one is stored on the record is `F014`.
Swatches that did nothing would prejudge both and would be the one
placeholder in this editor that looks like a working control.

**Read-only reaches the bar.** A note this device may not write hides undo
and redo — undoing writes the document back, so it belongs to the same
refusal as the title, the body and the labels — and disables the labels
entry. The placeholders stay offered: they write nothing on any note.

**The app bar keeps pin and archive.** Undo, redo and labels moved into the
bar and its more sheet; leaving the app-bar copies would have given one
screen two controls for each of three actions. Not stated in the acceptance
criteria either way, so it is recorded as a decision in `40-log.md` rather
than as an instruction followed. `F005` moves labels once more, under the
note body.

## Changes

**New**

| file | what |
|---|---|
| `frontend/lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart` | the bar and its five buttons, each a small private widget |
| `frontend/lib/notes/presentation/note_editor/widgets/add_to_note_sheet.dart` | `NoteAddition` and the plus sheet |
| `frontend/lib/notes/presentation/note_editor/widgets/note_colour_sheet.dart` | the colour sheet, with nothing to pick in it |
| `frontend/lib/notes/presentation/note_editor/widgets/note_actions_sheet.dart` | `NoteAction` and the more sheet, titled with the edit time |
| `frontend/lib/notes/presentation/note_editor/widgets/not_yet_implemented_dialog.dart` | the one answer every unbuilt entry gives |

**Changed**

| file | what |
|---|---|
| `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` | hosts the bar as `bottomNavigationBar`; app bar loses undo, redo and labels |
| `frontend/lib/core/util/relative_time.dart` | doc comment: sync is no longer its only caller |

The bar takes facts — `noteId`, `lastEditedAt`, `canUndo`, `canRedo`, the two
callbacks and `readOnly` — rather than the `EditorSession` that holds them,
matching `LabelChipInput` beside it and letting the whole bar be tested
without a session, a database or a sync module.

No ADR was edited; nothing here decides anything an ADR covers. No domain,
data or sync code was touched.

## Tests

`fvm flutter test` — **608 passed, 9 skipped**. The skips are
`test/integration/`, which skips itself when no backend is listening. The
baseline before the first edit was 592 passed, 9 skipped, so the 16 new tests
are the whole difference. `fvm flutter analyze` — no issues. `fvm dart format
.` — 202 files, 0 changed.

> A fresh checkout has no `lib/_gen`, so `fvm flutter analyze` reports 881
> issues until `fvm dart run build_runner build --delete-conflicting-outputs`
> has run. Generated code is not committed; this is not a defect, but it is
> the first thing to do in a new worktree.

**New** — `frontend/test/notes/editor_bottom_bar_test.dart`, 13 tests: the
left-to-right order, undo and redo absent without history and disabled
without their own stack, both callbacks, both sheets offering exactly their
five entries and nothing else, every unbuilt entry naming itself in the
dialog, the colour sheet, the title over a three-hour-old timestamp, labels
reaching the labels screen, and labels refused on a note this device may not
write.

**Changed** — `frontend/test/notes/note_editor_screen_test.dart`, 3 added:
the app bar down to two actions with the bar present, the more sheet titled
from the note the screen was opened on, and delete opening the placeholder
while the note stays in the database.

## Documentation

- `frontend/doc/architecture.md` — a new **"The editor's bottom bar, and its
  deliberate placeholders"** section: what the bar holds, why the
  placeholders are the deliverable, why each sheet returns a choice, why the
  palette sheet is empty, why the app bar lost three actions, how read-only
  reaches the bar, and why the bar takes facts rather than the session.
- `doc/prototype.md` deliberately unchanged: colour, search, attachments and
  the trash are still unbuilt, and a placeholder that says so does not make
  its checklist wrong. `D004` owns that sweep.

## Follow-up

- **`F004`** adds the markup toolbar in the same strip. The bar is one widget
  in its own file, so that task builds beside it rather than inside it.
- **`F005`, `F007`, `F008`, `F013`, `F014`, `F015`, `F022`** each own one
  entry. `NoteAction` and `NoteAddition` are enums with an exhaustive
  `switch` behind them, so wiring one is a compile-time conversation, and
  `F005` removing labels from the sheet is the same.
- **The more sheet's clock is read at the point of use**, not injected. The
  fact worth testing is which timestamp the title is built from, and a note
  created in a test's own body is "just now" without a fake clock. A task
  that needs a formatted absolute time — `F024`, localisation — will want an
  injected clock and `intl` together, not one without the other.
