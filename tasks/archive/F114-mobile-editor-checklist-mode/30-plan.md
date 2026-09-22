# Plan

Prepared at `5acb828` with the maintainer absent, so every fork below is
closed with a default and stays open to veto. Read **Blocked on one core
change**, **Open to veto**, **Boundaries** and **Definition of done**;
the rest is the executor's.

---

# Blocked on one core change

The operations exist. The **answer** does not.

```yaml
needed:   which rows the unchecked section holds and which the checked
          one, in the checklist's order, each naming its line in text
          order, the flat row it renders under, and whether it is a
          context row
has it:   Checklist::of(&[Line]) and ChecklistItem in
          core/crates/keepclone-document/src/model.rs, reached by
          Session::checklist(); the card reads it in application/preview.rs
lacks it: the editor's answer. note_of / lines_of in
          core/crates/keepclone-core/src/application/editor.rs build
          Note.lines in TEXT order, and messages.rs's Line carries spans,
          heading, checked and indented — no key, parent, rank or position
undecidable in Dart:
          a drag writes placements and never text (document.md D11), so
          after one drag the text order is not the checklist's order; the
          document crate's own test
          `with_checkboxes_the_checklist_reads_in_rank_order_not_text_order`
          is the proof. Deriving it in Dart is also a checklist rule in
          the shell, which the editor slice forbids by name
the change:
          `ChecklistRow { line: u32, parent: Option<u32>, context: bool }`
          in application/messages.rs and two `Vec<ChecklistRow>` on `Note`,
          empty while boxes are hidden, filled in note_of from
          Checklist::of. api.rs gains nothing (bindings.md: "a new message
          costs zero lines in api.rs"); what moves is frb_generated.rs, the
          five committed Dart files, the golden-path fixture and
          FakeCoreClient's replay
verdict:  a task of its own, run alone, as B041 was — F100: "every later
          unit that needs a new message goes through a small change in
          F110's files". F114 depends on it and must not make it. It is
          **F122**, ready and placed between B041 and F114.
```

If the lead folds it into F114 instead, the boundaries below change
(`core/` becomes editable, the executor needs a Rust build, and the gate
grows `cd core && cargo test` and a regeneration) — say so before
execution starts, not during it.

---

# Open to veto

Defaults this preparation took because the maintainer was absent. Strike
a row and the executor takes the other side.

| # | Default taken | The other side, and why not |
|---|---|---|
| V1 | **Hiding checkboxes asks first when something is ticked**: a dialog `Delete checked items?` with `Delete` and `Keep`; dismissing cancels the hide and changes nothing. Nothing ticked, no dialog. The answer is `HideCheckboxes { delete_checked }`. | Always `delete_checked: false` and never ask — but `document.md` says "Asking is the shell's", and Keep and `frontend/` both ask. |
| V2 | **A drag sends one `Drag { line, gap }` on drop.** The lift, the rows shifted aside and the gap under the finger are view state and never cross. A drop on the row's own gap sends nothing. | A move per frame — each would be an undo step, and `document.md` D11 gives a drag one placement write. |
| V3 | **The menu is `frontend/`'s, verbatim**: `more_vert` beside the title, tooltip `Checkbox options`, shown only while boxes show. `Hide checkboxes` always; `Uncheck all items` and `Delete checked items` only while something is ticked — absent, not greyed. Neither of the last two asks anything. | Re-word, or grey instead of hide. |
| V4 | **Turning the mode on is the `Checkboxes` row of the bottom bar's existing add sheet** (`editor_bottom_bar.dart`, which already lists it as "not built yet" and names F114). The row goes while boxes show. | A second entry in the `more` sheet — two ways in for one register. |
| V5 | **The checked section's chrome is `frontend/`'s**: a rule, a chevron, and `1 checked item` / `N checked items`; tapping the header folds it. **The fold is view state** — not written, not synced, not undoable, always open when the note opens. | Persist the fold — it would be a note field nobody asked for. |
| V6 | **`+ List item` is a drawn row, never a line**: wording `List item`, semantic label `Add list item`, drawn after the last unticked row and in the footer when the note has no lines; absent while `readOnly`. It sends `AppendItem`, and the core places the item and the caret. | Insert an empty line directly — that is a checklist rule in Dart. |
| V7 | **Clearing a row is the `X` in its gutter**, shown only on the row the caret is in, sending `DeleteLine { line }`. Focus afterwards goes to the row above at its end; if it was the first row, to the row now first; if no row is left, nowhere, and the keyboard stays up. | The frontend's exact caret rule (start of the line the group read before it) — same idea, and the core does not answer where the caret went. |
| V8 | **Indent is a sideways drag on the same handle**, axis locked by the first movement past slop, one level, snapping on release; plus `Indent` / `Outdent` semantic actions on the handle for a screen reader. No on-screen indent button. | A swipe on the row itself — it collides with text selection. |
| V9 | **A refused checklist operation reconciles and is not retried.** Every checklist operation is line-indexed, and B041 refuses a line-indexed operation with `ViewOutOfDate` on *any* unseen change. The shell re-reads the note; the tap is lost. | Re-send against the fresh view — the shell would have to decide the tap still means the same row, which is the rule it may not hold. |
| V10 | **One `TextEditingController` and one `FocusNode` per row**, keyed by the row's line, rebuilt from the answer. F113's reconcile rules apply per row: no write to a row whose composition is open, and the generation guard counts what any row accepted. | One controller moved between rows — the composing region would cross rows. |
| V11 | **The markup toolbar and the headings keep working in checklist mode**, acting on the focused row with its line's start added. | Disable them while boxes show — Keep does not, and `ADR-0039` keeps heading and marks per line either way. |
| V12 | **The drag and the sideways indent stay in this task.** | Split them into a unit of their own. This is the row most likely to be struck: it is roughly a third of the work and the only part with no counterpart in F113. |
| V13 | **No entry is added to `mobile/pubspec.yaml`**, and the drag is hand-rolled rather than `ReorderableListView` — that widget cannot hold the checked section, the context rows or the drawn `List item` row. | — |

---

# Boundaries

```yaml
the wire:
  - core/**, core/bindings/flutter/src/api.rs, the committed generated
    halves and mobile/packages/keepclone_core/** are NOT touched. The one
    change this unit needs is the core task above, which lands first. If
    the executor believes a second one is needed, it stops and says so
  - the executor compiles no Rust: no core/target, no cargo ndk, no
    linux/ runner, and `fvm flutter test` passes with no core library
    present
the seam:
  - mobile/lib/core/** is F110's and is shared. core_editor.dart already
    carries `edit`, and every checklist operation is an `Operation` on it.
    Do not add a typed extension there
  - mobile/test/support/fake_core_client.dart and core_harness.dart are
    the one shared fake and are not grown. FakeCoreClient answers
    Command.edit already; a double that withholds a reply is a decorator
    in the test file that needs it
  - mobile/lib/main.dart is not touched. After F112 it draws the list and
    the editor is pushed from a card and from the plus; this unit changes
    nothing about how the screen is entered
  - NoteEditorScreen's constructor does not change. It is called from
    mobile/lib/notes/list/notes_list_screen.dart, which is F112's
frontend/:
  - read-only. Nothing under frontend/ is edited and nothing imports from
    it. It is where Keep's behaviour is read off, not code to port
what must not move into Dart:
  - no Dart code decides what a checklist is, which rows a tick carries
    with it, where a dropped row lands, what level it lands at, which
    rows the checked section holds, or what order any of them read in.
    Every one of those is document.md's, and `mobile/doc/architecture/
    editor.md`'s "Where the rules are not" already says so
  - nothing under mobile/lib/notes/editor/ sorts, ranks, compares or
    mints a rank string. The core answers the order; the shell draws it
  - no operation is batched, debounced or coalesced before it is sent
the input layer:
  - mobile/lib/notes/editor/input/ stays free of Flutter, of the note and
    of the core client, and learns nothing about checklists. A row passes
    its line's start as `baseScalars` and that is the whole of it. The
    one thing that may be added there is a pure function answering each
    line's start in scalars
the text field:
  - TextEditingController.text is never assigned. Writes go through
    `controller.value`, and never while that row's composing range is
    valid (F113's two traps, per row now)
out of this unit, each a one-line follow-up:
  - pictures above the title — F116
  - the note's colour and the palette sheet — F112 brings note_palette
  - the sync strip and the copy notice — F115
  - search in note, Copy, Send, Drawing, Recording — they keep their
    "This is not built yet." placeholder
```

---

# Definition of done

## The executor's gate

The four greps, `cairn arch check` and `git status` were run at
`5acb828` and answer as the comments say; the three `fvm` lines are
`doc/toolbox.md`'s spellings and were not run here, because this
worktree has no pub cache. The executor establishes its own baseline
before the first edit (step 1).

```sh
cd mobile && fvm flutter analyze                                   # No issues found!
cd mobile && fvm flutter test                                      # all green
cd mobile && fvm dart format --output=none --set-exit-if-changed . # clean
cairn arch check 2>&1 | grep "mobile/" | wc -l                     # 0
grep -rn "\.text = " mobile/lib/notes/editor | wc -l               # 0
grep -rnE "\.sort\(|compareTo" mobile/lib/notes/editor | wc -l     # 0
grep -rniE "checked|indent" mobile/lib/notes/editor/input | wc -l  # 0
grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l      # 1
git status --porcelain core mobile/packages frontend | wc -l       # 0
```

`fvm flutter test` is the line that matters most: it collects
`mobile/test` only and passes **with no core library built**. The three
narrow greps are about this change and nothing else — the first says no
row assigns a controller's text, the second that no ordering rule
reached Dart, the third that the pure input layer never learnt what a
checklist is. `tool/measure` and `cargo test` are **not** in this gate:
the executor compiles no Rust, and a gate naming a command it cannot run
is one nobody runs.

Claims the suite has to carry:

- a note whose `shows_checkboxes` is false draws one field over the body,
  and the same note with it true draws one field per row — the same
  `Note`, the two shapes;
- a character typed into a row reaches the core as an `InsertText` whose
  `at` is that row's line start plus the offset in the row;
- a return at the end of a row is a `SplitLine` at that offset, and a
  backspace at offset 0 a `JoinWithPrevious` for that row's line —
  both from key events, neither from a reported value;
- focus moving from one row to another sends `CaretMoved`, and two rows
  edited in turn undo one at a time;
- the rows drawn are the rows the answer names, in the order it names
  them, unchecked then checked, with the context row where it says —
  including a case where the checklist's order is **not** the text order;
- a tap on a box is `SetChecked { line, checked }` and moves no caret;
- a drop is one `Drag { line, gap }` with the gap counted in the
  unchecked rows, and a drop back on the row's own gap sends nothing;
- a ticked row offers no handle and cannot be dragged or outdented;
- the menu offers `Hide checkboxes` alone until something is ticked;
- hiding with something ticked asks, `Keep` sends
  `HideCheckboxes { delete_checked: false }`, `Delete` sends `true`, and
  dismissing sends nothing;
- `List item` sends `AppendItem` and is absent on a read-only note;
- the `X` sends `DeleteLine` for its own row and focus lands where V7
  says;
- a checklist operation answered `ViewOutOfDate` re-reads the note once,
  sends nothing further, and a second refusal does not loop;
- a remote `NoteChanged` redraws the rows without closing the note, and
  a row whose composition is open is not written over;
- a read-only note draws its boxes and refuses every one of them with
  the sentence the screen already uses.

## By hand, by the maintainer, on a physical Android phone

None of these can run here. **The shell runs no sync pass while the app
is open until F115**, so no check below involves a second device. The
editor is reached from the notes list F112 draws — a card, or the plus —
which is also what makes reading a note back possible for the first
time. The maintainer builds the APK from a checkout that already has a
core build, with `doc/toolbox.md`'s `cargo ndk` and `flutter build apk`
rows; none of these needs a server. Write the handset and the keyboard
down beside each verdict.

| # | Check |
|---|---|
| 1 | A composing region opens in a **row** field, and typing through it leaves the row and the core in agreement. Read back by leaving the note and opening it again |
| 2 | A return at the end of a row makes a new row and the keyboard stays up; a backspace at the start of a row joins it into the row above. Read back |
| 3 | An emoji from the keyboard's own picker round-trips in a row, and one backspace removes one grapheme |
| 4 | A drag reorders, a sideways drag nests one level, and both are still there after leaving the note and opening it again |
| 5 | Ticking sends the row to the checked section and unticking returns it to where it was; hiding the boxes then answers the dialog and the text reads in the order that was on screen before the ticks |

Whatever these find goes on `mobile/doc/architecture/editor.md` as a
`trap:`.

---

# Analysis

## What `mobile/` has at `5acb828`

The editor slice is F113's, unchanged by F112, and
`mobile/doc/slices/editor/editor.md` is its map. Four things decide this
unit's shape: `note_body_field.dart` is 48 lines around one `TextField`,
so a second body is a sibling and not a rewrite; `open_note_editor.dart`
is 772 lines holding the session, the reconcile, the generation guard,
the composing hold, the anchor and B041's `view`, and it gains
operations rather than rules; `input/`'s `bodyOperations` already takes
`baseScalars`, documented as what makes a checklist send the same
operations; and `test/notes/editor/note_fixture.dart` hard-codes
`showsCheckboxes`, `checked` and `indented` to false, so its builders
grow first.

Nothing under `mobile/lib/` calls a checklist operation today.

## The seam with F112

F112 is at review and lands first, and it touched nothing under
`mobile/lib/notes/editor/`. Three seams are left, and the executor
checks each against the new `main` before step 2:

```yaml
main.dart's Phase.open arm:  F112 replaced the probe with the notes list
                             and deleted the `write a note` action that
                             was the only route into the editor. This
                             unit adds nothing back — the by-hand checks
                             go in through a card or the plus
NoteEditorScreen's call site: it moved from main.dart to
                             mobile/lib/notes/list/notes_list_screen.dart
                             (the card tap and the plus). Its constructor
                             — core, noteId, justCreated, readOnly — is
                             not changed here, so the call site is not
                             touched. If it has changed, stop and say so
shared doc files:            mobile/doc/architecture.md and
                             mobile/doc/slices/README.md both gained a
                             row from F112 and both may need one here.
                             F113's result names two stale sentences in
                             them that every sibling branch would fix
                             identically; leave them to the rebase
```

## What the core answers, and what the shell does with it

```yaml
already on the wire, already generated, never called:
  ShowCheckboxes · HideCheckboxes{delete_checked} · SetChecked{line,checked}
  UncheckAll · DeleteCheckedItems · AppendItem · Indent{line} ·
  Outdent{line} · Drag{line,gap} · DeleteLine{line}
already used by F113:
  InsertText · DeleteText · Backspace · DeleteForward · SplitLine ·
  JoinWithPrevious{line} · CaretMoved · ToggleMark · SetHeading{line}
the answer today:
  Note{view, title, lines[text order], shows_checkboxes, ...}
  Line{spans, heading, checked, indented}
what F122 adds:
  Note.unchecked_rows and Note.checked_rows (Dart uncheckedRows /
  checkedRows), each ChecklistRow{line, parent, context}
what an offset means:
  every `at` counts Unicode scalars from the start of the BODY, so a row
  adds its line's start; every `line` and `gap` is an index, and a
  line-indexed operation cannot be rebased and is refused on any unseen
  change (application-api.md, "An offset is counted in the view…")
what the shell must not compute:
  the order, the section, the context row, the gap's meaning, what a
  tick carries, what level a drop lands at
```

## Keep's behaviour, read off `frontend/`

What the V-rows do not already carry: the box is additive, so formatting
and headings survive the toggle in both directions; a drag targets gaps
between families and cannot cross into the checked section; the greyed
parent above a run of ticked children is a read-only echo and a tap on
it moves no caret; a row reserves a minimum height (~48dp) so a run of
boxes does not read as touching, and the drag must measure the **row**
and not the field. The *effects* carry over and the mechanism does not:
the frontend sank a line by moving document nodes, and here nothing
moves — the section is the core's view.

---

# Implementation Strategy

**One screen, two bodies.** `NoteEditorScreen` keeps its scaffold, bars
and dialogs. Where it puts `NoteBodyField` today it puts either that or
`NoteChecklistBody`, chosen on `Note.shows_checkboxes`. Everything above
and below the body is untouched.

**`NoteChecklistBody` draws the answer and nothing else.** It walks the
unchecked rows, then, if there is a ticked one, the section header, then
the checked rows. Each row is a `ChecklistRow` widget: gutter (handle,
box), a field, and the `X` when the caret is in it. A context row is the
same widget without handle, box or field. The `List item` row and the
header are drawn, never lines.

**Each row is a field, and the input layer is F113's.** A row holds a
controller and a focus node keyed by its line. A reported value goes
through `diffTexts` and `bodyOperations(..., baseScalars: start)`, where
`start` is that line's scalar start — a new pure function in `input/`
over `Note`, tested there. A return and a backspace at offset 0 come
from a `Focus` key handler, because the field reports no value for them.
Focus leaving a row sends `CaretMoved`.

**`OpenNoteEditor` grows the operations and keeps its rules.** Each new
operation is a one-line `_operation` send beside `toggleMark` and
`setHeading`, naming the view. The reconcile becomes per row: a write
skips a row whose composing range is valid, the generation guard counts
what any row accepted, and a `ViewOutOfDate` is a reconcile like a
refusal (V9).

**The drag is a value, not a widget.** A `ChecklistDrag` value answers
which gap the pointer is over, how far each row is drawn aside, which
axis the gesture turned out to be, and whether a drop would write
anything — all from the row rectangles and the pointer, with no core
call. It is unit-testable without a widget, which is where the frontend
put its own drag arithmetic and why that code has tests at all. On drop
the widget sends one `Drag`; on a sideways release, one `Indent` or
`Outdent`.

**Rejected on the way.** `ReorderableListView` (V13). A second slice for
the checklist — it is one screen and one session, and two slices would
split `OpenNoteEditor`. A `checklist` field on `OpenNoteEditor` computed
in Dart — the boundary above.

---

# Files to Modify

```yaml
new, mobile/lib/notes/editor/:
  note_checklist_body.dart      the rows, the section, the drawn rows
  widgets/checklist_row.dart    gutter, box, field, the X
  widgets/checklist_menu.dart   the three items and when each shows
  widgets/checked_section.dart  the header, the count, the fold
  widgets/delete_checked_items_dialog.dart   V1's dialog
  drag/checklist_drag.dart      the drag as a value: gaps, offsets, axis
  drag/dragging_row.dart        the lifted row's overlay
new, mobile/lib/notes/editor/input/:
  line_starts.dart              each line's start in scalars, over Note
changed:
  note_editor_screen.dart       chooses the body; hosts the menu and the
                                dialog; the add sheet's Checkboxes row
  open_note_editor.dart         the ten operations, the per-row
                                reconcile, ViewOutOfDate
  widgets/editor_bottom_bar.dart  the Checkboxes row wired and hidden
                                while boxes show
new, mobile/test/notes/editor/: one file per new source file, plus the
                                claims listed in the done gate
changed, mobile/test/notes/editor/note_fixture.dart:
                                checklist-aware builders
docs:
  mobile/doc/architecture/editor.md      checklist mode, and what this
                                unit learns as trap: blocks
  mobile/doc/slices/editor/editor.md     the tree, and F114 in the past
                                tense
```

No new slice and no new edge: everything is inside
`mobile/lib/notes/editor/**`, which the `editor` slice already owns, and
its one edge to `core` is unchanged. **Do not declare an edge that no
import goes through** — `cairn arch check` reports it and the gate
counts it.

---

# Task Checklist

1. Establish the baseline: run every gate line at the branch point and
   write the numbers down.
2. `input/line_starts.dart` and its tests — the only pure piece, and the
   one everything else counts in.
3. `OpenNoteEditor`: the ten operations, each naming the view; the
   `ViewOutOfDate` reconcile; tests.
4. `NoteChecklistBody` and `ChecklistRow` over a static answer: the rows,
   the context row, the section, the count, the fold, `List item`, the
   `X`. No input yet.
5. The per-row input: controllers, focus, the key handler for return and
   backspace-at-0, `CaretMoved`, the per-row reconcile and composing
   hold.
6. The menu, the add sheet's row, and the hide dialog.
7. `ChecklistDrag` as a value, with its tests, before any widget uses it.
8. The drag and the sideways indent on the handle, and the semantic
   actions.
9. Read-only: boxes drawn, every control refusing with the screen's
   existing sentence, `List item` absent.
10. The docs, then the whole gate, then `50-result.md` with the by-hand
    table left for the maintainer.

---

# Risks

```yaml
the task is large:
  per-line fields, the section, the menu, the clear, the drag and the
  sideways indent. F112 was split when it came to three reviewable
  diffs; this is plausibly two. V12 is the seam to cut on, and steps 7-8
  are the piece that comes out whole. What would show it: step 5 landing
  with the diff already past F113's size
the reconcile per row is where the defects are:
  F113 needed nineteen mutation tests to pin one field's write-back
  rules; N fields multiply the states, not the rules. What would show
  it: a row written over while its composition is open, or a late answer
  rewinding a row the person has moved on from — both already have a
  claim in the gate
a lost tap (V9):
  every checklist operation is line-indexed and refusable. Today the
  window is one round trip and no pass runs while the app is open, so it
  should be unreachable by hand; it becomes reachable when F115 lands
  the timer. What would show it: the loop test, and a by-hand tick that
  does nothing
the drag's geometry:
  the frontend hit "a line's block is not the row it stands in" as a
  real regression — drag targets ran away from the finger. Measuring the
  row rather than the field is the guard, and ChecklistDrag being a
  value is what lets a test say so without a gesture
the core task slips:
  F114 cannot start without it. It is small and its tests already exist
  one layer down, but it is serial with every other branch touching the
  generated halves
```

---

# Corrected at execution

`40-log.md` says why; the rows above stand otherwise.

```yaml
Blocked on one core change:  F122 landed it as sketched — resolved
V6, V7 — the caret:          Reply.edited carries `caret` for a return, a
                             join and AppendItem; the rows follow it. V7
                             stands for DeleteLine, which answers none
V7 — the keyboard:           with no row left there is no field to hold
                             it, and it drops
V10 — composing:             the write-back is held while any row
                             composes, not skipped for that row alone
line_starts.dart:            over the body text, not Note
"no sync pass while open":   stale since F115
```
