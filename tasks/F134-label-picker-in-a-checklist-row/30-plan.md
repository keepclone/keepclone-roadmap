# F134 — plan

## Open to veto

Defaults taken in preparation, under a lead, without the maintainer.

| # | Default | Why | The other way |
| --- | --- | --- | --- |
| 1 | Choosing a label in a row takes the `#token` off the row, as the body does | One picker, one behaviour; the body's rule is written in `editor.md` | Complete it to `#groceries`, as the old client did — then the body should change too, which is its own task |
| 2 | The picker stays in the body's slot, under the whole checklist (below the ticked section), until `B044` places it at the caret | Placement is `B044`'s; drawing inside the rows would cross the drag's measured rows | Draw it under the focused row now — a second placement for `B044` to undo |
| 3 | A ticked item offers the picker too | It has a field and is typed into; the `#` rule is the field's | Unticked rows only — a rule Keep does not show |
| 4 | The picker follows the focused row; a row losing the focus to another closes it unless the new row has a `#token` under its caret | The body's rule (focus and caret), applied per field | Keep the picker of the row last typed in — offers a token the caret is no longer in |
| 5 | Shell only; no core message | `LabelsMatching`, `CreateLabel`, `AddLabel` act on the note; the row's edits already reach the core as typing | — |

## Analysis

The picker today (`mobile/lib/notes/editor/note_editor_screen.dart`):

```yaml
_hashtag:          null unless the note takes edits and `_bodyFocus`
                   has the focus; then `hashtagUnderCaret` over
                   `_editor.body.text` at the body's collapsed caret
_bodyChanged:      listener on `_bodyFocus` and `_editor.body`; redraws
                   and asks the core when the token changed
                   (`_askedFor`, `_asks` drop overtaken answers)
_create / _pick:   capture the `HashtagUnderCaret` drawn, end in
                   `_label`: CreateLabel (LabelNameInUse → its id),
                   AddLabel, then `_takeOff`
_takeOff:          writes `_editor.body.value` without the `#token` if
                   the body still spells it at `hashtag.start`; the
                   field's listener sends the delete as typing would
_reaskForTheToken: after a create or the label sheet
build (`_note`):   `InlineLabelPicker` after NoteChecklistBody or
                   NoteBodyField, before NoteLabelChips
```

In checklist mode the body's field is not drawn, `_bodyFocus` never
has the focus, and `_hashtag` is always null. Each row has its own
`RowField` (`checklist_fields.dart`): a `NoteBodyController`, a
`FocusNode`, kept by the row's id. `OpenNoteEditor.rows` is public:
`rows.focused` is the row holding the focus, `rows.drawing(id)` the
field for a row id, `rows.holds(field)` whether a field is still drawn.

A row's value reaches the core through `OpenNoteEditor._rowReported`
→ `_acceptRow`: a diff against `row.shown`, `bodyOperations` with the
line's start as base. A write to `row.controller.value` from the
screen is sent the same way a backspace is. `_rowReported` calls
`_notify()`, so the editor's listeners run on every row text or caret
change.

What does **not** reach the screen today: the focus moving from one
row to another. The `Focus` around the rows (`_rowsFocus`) is a
common ancestor of both, and Flutter notifies only the nodes whose
focus changed (the symmetric difference of the two ancestor paths).
`_rowFocused` sends a `CaretMoved` and notifies nothing; a tap on the
offset a row already had reports no value either.

## Implementation Strategy

The picker reads "the field the caret is in": the body's in text mode,
the focused row's in checklist mode. Everything after the token is
found — the ask, the rows drawn, create, pick, the refusals — stays
the one path the body uses.

```yaml
the hashtag:  carries which field it was read from — the body, or a
              row's id — beside start and token. The screen's own
              pairing or a field on HashtagUnderCaret; the executor
              picks. `hashtagUnderCaret`'s rule does not change
reading:      checklist mode: `rows.focused`, its controller's text
              and collapsed caret, in the row's own units
asking:       on every change of the token under the caret, a row's
              text, caret or focus included. The screen needs a
              signal for focus moving between rows; the smallest is
              the editor notifying when a row gains or loses the
              focus. `_askedFor` keeps it to one ask per new token
taking off:   the row looked up by id when the label has been taken
              (`rows.drawing(id)`), never the RowField captured at the
              tap — a create is out for a round trip, and the row may
              be redrawn, moved or gone. Written only if that row
              still spells `#token` at `start`; nothing written when
              the row is gone
```

Rejected:

- **A picker inside each row** (`checklist_row.dart`): a second copy
  of the ask, the overtaken-answer guard and the create path, and a
  widget drawn between rows the drag measures.
- **Listening to each row's controller and focus node from the
  screen**: rows are made and retired with every answer, and the
  screen would track their lifetime a second time.
- **`FocusManager.instance` as the signal**: a global the tests reach
  only by the real focus system, and it reports every focus in the
  app.

## Files to Modify

```yaml
mobile/lib/notes/editor/note_editor_screen.dart:
  the picker section: reading the focused row, the field a hashtag
  came from, the ask on row changes, taking the token off a row
mobile/lib/notes/editor/open_note_editor.dart (or checklist_fields.dart):
  only for the signal that the focus moved between rows
mobile/lib/notes/editor/widgets/hashtag_under_caret.dart:
  only if the field travels on the value
mobile/test/notes/editor/note_editor_hashtag_test.dart (or a new file
  beside it):
  the row's claims; its `_Account` answers a checklist through
  `note_fixture.dart`'s `checklistOf`, `rowOf`
mobile/doc/architecture/editor.md:
  "The `#` picker decides no name's sameness" — a `#` in the body or a
  row; `asked:` names a row's focus; a trap if the focus fact above is
  what the code leans on (heading stating the claim, `trap:` binding
  the screen and the file that sends the signal)
```

## Task Checklist

1. Check the assumptions below against the tree; a broken one is a
   line in `40-log.md`.
2. Write the row tests; run them red and quote the failure lines in
   `40-log.md`. Claims, one test each where it fits:
   - `#` and letters typed in an unchecked row ask the core about the
     token, and draw `Create "<token>"` above its answer.
   - The same in a ticked row.
   - A pick sends `AddLabel` for that label, and the row's text loses
     its `#token`; the other rows' text is unchanged.
   - The token's removal reaches the core as an edit, as typing does
     (no label taken, no edit; a label taken, an edit).
   - A create answered `LabelNameInUse` puts the id it carries on the
     note and takes the token off the row.
   - A create the core refuses otherwise is said in labels.md's words,
     and the row keeps its token.
   - Focus moving to a row with no `#` under its caret closes the
     picker; to a row with `#x` under its caret, `x` is asked and drawn.
   - A row deleted by another device while a create is out: the label
     goes on, and no other row's text changes.
3. Make them green in the screen (and the signal).
4. The body's existing hashtag tests pass without an edit to what they
   assert (a shared harness may change).
5. Draw the frames (below) and write their path in `40-log.md`.
6. `editor.md`, and the code docs on what changed.
7. The done gate.

### Frames for the maintainer

The emulator never composes, so a throwaway widget test draws the
real editor: a checklist of several items, a few ticked, the caret in
an unticked item after `milk #gro`, the picker open with a create row
and two matches; one more with the caret in a ticked item. Phone
width, light and dark.

```yaml
out:   artifacts-<sha>/   # in the task directory; sha: the commit
                          # the frames are drawn from, short
files: light.png, dark.png (more if a frame is crowded), and the
       scratch test beside them, prefixed F134-
never: a golden file, a font, or the scratch test under mobile/
```

A veto from a frame becomes a follow-up task, not a reopening.

## Boundaries

- **No core change.** Nothing under `core/`, no `Command`, no change to
  `mobile/packages/keepclone_core/` or `lib/core/`. If a row turns out
  to need something the core does not answer, stop and say so in the
  log: that is a core slot and a regeneration, not this task.
- **`InlineLabelPicker` and where it is drawn** stay as they are: its
  rows, their order, the create row first, its slot in `_note`. The
  placement is `B044`'s.
- **The body's picker does not change.** `_bodyChanged`'s behaviour,
  `_takeOff` on the body, `_reaskForTheToken` after the label sheet.
- **The rows' keystroke path does not change**: `_rowReported`,
  `_acceptRow`, `_rowKey`, `_splitRow`, `_joinRow`, and the one
  `CaretMoved` `_rowFocused` sends — two items typed in turn must
  still undo as two. A signal for focus may be added; what is sent is
  not.
- **The token comes off through the row's controller**, as typing
  would. The screen sends no operation of its own.
- **No name is compared or folded in Dart** (`editor.md`, "Where the
  rules are not"). The matches are `LabelsMatching`'s.
- **Nothing is drawn inside `NoteChecklistBody`** or the row widgets:
  the drag measures those rows.
- **`hashtagUnderCaret`'s rule** (`#` opens a word; space, line break
  or caret leaving ends it) stays.
- **Not here:** a picker following a label renamed elsewhere (`B192`),
  the caret placement (`B044`).
- `frontend/` is read, never edited.

## Definition of done

Product checks, from `mobile/`, then the root:

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

The frames under `artifacts-<sha>/` in the task directory.

Assumptions about the tree at `8d61bb13`:

- `OpenNoteEditor.labelsMatching`, `createLabel` and `addLabel` take
  no line or row; the core is asked about the note only.
- A write to a row's `controller.value` from outside the editor
  reaches the core through `_rowReported` as an `Edit`, as a backspace
  would.
- `_rowsFocus`'s listener does not run when the focus moves between
  two rows, and `_rowFocused` notifies nothing.
- `rows.focused` and `rows.drawing(id)` are reachable from the screen.
- A tap on a picker tile does not take the focus from the row it was
  read from, as it does not from the body (the body's pick test).
- Every row that is not a context row, ticked or not, has a field;
  a context row has none.
- `note_fixture.dart`'s `checklistOf` and `rowOf` build the note the
  fake core answers for a checklist.

## Shared with tasks in flight

```yaml
T064:  core, in review; no message change — nothing shared
B179:  core picture transfer, in review — nothing shared
T085:  core, ready; no mobile/ change — nothing shared
on the board, not in flight:
  B044: same picker, its placement. Its description names the body
        only; with this task in, the placement has to hold for a row
        too, which its preparation should take up
  B192: the same `_askAbout` / `_reaskForTheToken` lines; a merge of
        neighbouring code, no shared decision
```

## Risks

- **The field the token was read from is gone or moved when the label
  comes back** — another device's edit, a return typed meanwhile.
  Shown by the deleted-row claim; a lookup by id and a spelling check
  answer it.
- **A signal added for focus re-runs listeners that do work**: the
  editor's listeners (`_followTheTrash`, `_closeOnceGone`, …) each
  return early on nothing new. A listener that does not would show as
  a sentence said twice in the existing editor tests.
- **The picker sits below the ticked section** on a long list, off
  screen while the person types. That is the body's defect on a long
  note, and `B044`'s to fix; the frames show how far it is.
