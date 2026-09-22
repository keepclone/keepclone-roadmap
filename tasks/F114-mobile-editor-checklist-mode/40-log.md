# Log

## Baseline at `d14fa4f` (branch point)

```text
cd mobile && fvm flutter analyze                          No issues found!
cd mobile && fvm flutter test                             All tests passed! (704)
cd mobile && fvm dart format --output=none ... .          Formatted 118 files (0 changed)
cairn arch check | grep mobile/ | wc -l                   0
grep "\.text = " lib/notes/editor                         0
grep "\.sort\(|compareTo" lib/notes/editor                0
grep -i "checked|indent" lib/notes/editor/input           0
grep "^import 'package:keepclone_core" lib                1
git status --porcelain core mobile/packages frontend      0
```

Every `fvm` line ran in this worktree; the guard denied none of them.

## Plan corrections

- **F122 landed the plan's sketch as written**: `ChecklistRow { line,
  parent, context }` and `Note.uncheckedRows` / `Note.checkedRows`, both
  empty while the boxes are hidden. Nothing to rename.
- **The caret does cross, as `Reply.edited.caret`.** The plan (V6, V7)
  assumed the core never says where the caret went. `Edited` carries
  `caret: int?`, set by split, join, cut and `append_item`. The shell
  reads it while the rows are drawn and puts the focus in the row whose
  line holds it — which is how a return's new row and `List item`'s new
  item take the caret without a rule in Dart. `DeleteLine` answers no
  caret, so V7 stands for the `X`: an anchor is held at the V7 target
  before the delete and the core carries it through.
- **V7's "the keyboard stays up" when no row is left cannot be kept**:
  with no row there is no field to hold the focus, and the keyboard goes
  with it. `List item` is what is left.
- **V10 read as one hold, not a per-row skip.** The write-back is held
  while any row composes. Writing the others and skipping one would
  leave `_shown` naming text no field shows. The claim ("a row whose
  composition is open is not written over") holds either way.
- **`input/line_starts.dart` takes the body text, not `Note`**, so the
  input layer stays free of the note as the Boundaries ask;
  `note_text.dart` (which already read `Note`) gained `textOfLine` and
  `runsOfLine`.
- **Files beyond the plan's list**: `checklist_fields.dart` (a
  controller and a focus per row, and their lifetime); the handle lives
  in `drag/dragging_row.dart` beside the lifted row; `List item` and the
  context row are in `widgets/checklist_row.dart`.
- **F115 has landed**, so the plan's "no sync pass while the app is
  open" is stale: V9's lost tap is now reachable by hand, and the
  by-hand checks can involve a second device.

## What was not obvious

- **A row's index moves before the answer.** A `\n` typed into a row
  (by key or as text) goes into `_shown` at once, so every row below it
  is one line further down until the note is read back; the fields map
  is re-keyed on the spot. A join is not drawn ahead — its effect is the
  core's — and the core counts what it wrote as unseen, which is what
  rebases a character typed in the window.
- **A return at the very end of an item is counted by the core as a
  change the shell did not make.** Checklist mode inserts the new `\n`
  after the item's own `\n`, one past `SplitLine { at }`, and
  `view_log.rs`'s `matches` compares positions, not the text made. The
  shell has drawn the `\n` at `at`, so for one round trip an offset typed
  in a row **below** the split lands one scalar late. Out of this task's
  boundary (core); written down as a trap on `editor.md` and as a
  follow-up.
- **Two `CaretMoved`s for one tap.** Focus then selection each report;
  the second is dropped when the last operation sent was already a
  `CaretMoved`. Only the row path does this; the body's field is as F113
  left it.
- **A widget-level read-only guard is not what refuses a box.** The
  editor's `_checklist` and `_operation` both refuse on `readOnly`, so
  the mutation had to remove all three guards to see the test go red.

## Which test carries which claim, each seen red

Every line below was broken in the source and the named test run
against it (a scratch script, the source restored after each run). All
went red.

```text
M1   row offsets from 0          a character lands at the line start plus the offset
M2   line start in units         the start is counted in scalars, so an emoji above counts once
M3   return not read from key    a return is read from the key, as a split at the caret
M4   backspace@0 not from key    a backspace at a row's start joins it, from the key
M5   focus sends no CaretMoved   focus landing on another row sends CaretMoved, even with no value reported
M5b  no CaretMoved at all        two items typed in turn are two undo steps
M6   rows drawn in text order    unchecked rows read in the answer's order, not the text's
M7   context row as an item      the greyed parent stands where the answer puts it
M8   a tick takes the focus      a tap on an unticked box sends SetChecked for its line
M8b  untick sends true           a tap on a ticked box unticks it
M9   a Drag per move             a drop sends one Drag, the gap counted in the rows
M9b  own gap writes              a drop back on the row's own gap sends nothing
M9c  carried rows not skipped    past the next row, the gap skips over what it carries
M10  ticked row has a handle     a ticked row offers none
M11  menu shows all three        offers Hide checkboxes alone until something is ticked
M12  hide never asks             Keep hides and keeps the ticked items
M12b dismiss hides anyway        dismissing sends nothing
M13  List item when read-only    offers no handle, no List item and no working menu
M14  X holds no caret            it sends DeleteLine, and the caret goes to the end of the row above
M14b X ignores the family        the rows a flat row takes with it are not the row now first
M15  refused op re-sent          ViewOutOfDate reads the note again and sends nothing else
M16  composing row written over  a row whose composition is open is not written over
M17  remote redraws no row       the rows are drawn again and the note stays open
M18  stale answered caret kept   an older answer does not move a caret typed since
M19  rows below keep old index   a line break a keyboard typed as text moves every row below down one
M20  one shape for both          boxes shown, every row is a field of its own
M21  read-only box ticks         draws its boxes and refuses them with the sentence
M22  answered caret ignored      sends AppendItem, and the item takes the caret
M23  add-sheet row unwired       it sends ShowCheckboxes
```

Four were green on the first pass, and each was a weak test or a dead
line rather than a pass: M5b (the tap's selection report also sends one,
so the mutant had to silence both paths), M8 (the mutation did not apply
after formatting), M14b (no family in the fixture — a test was added),
M18 (a sequence-number guard the ordered bridge made dead — the guard was
removed and the claim re-pinned on "every answer sets it, null
included").

## Follow-ups for the lead to file

- core: `SplitLine` at the very end of an item with the boxes shown is
  counted as unseen (`view_log.rs`, `matches` compares the position), so
  a character typed below the split before the read-back lands one
  scalar late.
- mobile: the `#` label picker is not offered in a checklist row.
- mobile: a drag does not scroll the note when the finger nears an edge,
  so a long checklist cannot be reordered past the screen.
- mobile: clearing the last item drops the keyboard (V7 wanted it up);
  keeping it would need a field where `List item` stands.
