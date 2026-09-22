# Result

## Commit

```text
feat(editor): answer the checklist in its own order, beside the text

The editor answered a note's body in text order alone, so a shell
drawing checklist mode could not tell which rows the unchecked
section holds and which the checked one -- and after one drag the
text order is not the checklist's, because a drag writes a
placement and never a character. A shell cannot work it out: the
lines carry no rank, and deriving it would put a checklist rule in
every shell.

So Note carries the two sections beside the text. A ChecklistRow
names a line of Note.lines, the flat line it hangs under, and
whether it is the unticked parent standing above its ticked
children; the body itself stays in text order and nothing is
reordered to make the answer. Both sections are empty while the
boxes are hidden, because the view over a body without them reads
every line as an unchecked row, which is a section no screen draws.

The sections, their order and the context rows stay the document
crate's answer: note_of copies Checklist::of across and restates no
rule. The row is three scalars and no handle, so the web shell can
consume it unchanged.

Closes F122
```

## Summary

`Note` gained `unchecked_rows` and `checked_rows`, both
`Vec<ChecklistRow>`, and `messages.rs` gained `ChecklistRow { line,
parent, context }`. They are filled in `note_of` from
`Checklist::of` while `shows_checkboxes` is true, and are two empty
vectors while it is false. `Note.lines` is untouched and still the body
in text order.

Where to look first: `rows_of` and `checklist_of` in
`core/crates/keepclone-core/src/application/editor.rs` are the whole
conversion — six lines that copy `ChecklistItem` across and decide
nothing.

**The answer is message-shaped.** A row is `u32`, `Option<u32>`, `bool`:
no handle, no id, no reference into the document. `F099`'s worker could
carry it over `postMessage` unchanged, which is what `U010` asked of the
whole vocabulary.

`api.rs` gained no line, as the plan expected, and no enum was added, so
the third-party attribute stubs and `tests/vocabulary_stubs.rs` were not
touched. Nothing under `mobile/lib/` names either field: `F114` draws
them.

## Changes

```yaml
core/crates/keepclone-core/src/application/messages.rs:
  ChecklistRow, and the two fields on Note. No document import and no
  cfg, as before.
core/crates/keepclone-core/src/application.rs:
  ChecklistRow in the module's re-export list.
core/crates/keepclone-core/src/application/editor.rs:
  checklist_of — the view while the boxes are shown, nothing while they
  are hidden; rows_of — one section's rows as the three numbers the wire
  carries; the two fields in note_of.
core/crates/keepclone-core/tests/application_editor.rs:
  six claims (see Tests) and two helpers, write_lines and naming.
core/crates/keepclone-core/fixtures/golden-path.json:
  "uncheckedRows": [] and "checkedRows": [] on the noteRead note.
core/bindings/flutter/src/frb_generated.rs
mobile/packages/keepclone_core/lib/src/rust/**:
  regenerated. messages.freezed.dart did not move: ChecklistRow is a
  struct, and only an enum with data needs freezed.
mobile/test/support/golden_path.dart:
  _note reads the two lists; _checklistRow beside _line.
mobile/test/notes/editor/note_fixture.dart:
  noteOfLines passes both empty, and the header says twelve required
  fields rather than eleven — it was already wrong at ten.
core/doc/architecture/application-api.md:
  "The checklist is answered, not derived" — what a row names, why a
  shell may not derive the sections, and what the empty case means.
```

## Tests

```yaml
core/crates/keepclone-core/tests/application_editor.rs (6 new):
  after a Drag the rows read in the new order while lines still reads in
  text order, in one answer; every line stands once in the section its
  box puts it in and in neither twice; a nested row names its parent's
  text index and a flat row names none, on a checklist whose order is
  not its text order; a run of ticked nested lines is headed by a
  context row for its unticked parent, which also stands in
  unchecked_rows; a note showing no checkboxes answers no rows; turning
  the boxes off empties both sections again in the same session.
core/crates/keepclone-core/tests/golden_path.rs:
  unchanged, and the fixture's two new keys are what it now replays.
mobile/test/core/golden_path_test.dart:
  unchanged; the Dart decoder reads the two keys and would throw on a
  missing one.
```

Every load-bearing claim was seen red under the defect it guards — the
rows sorted into text order, the context flag dropped, `parent` dropped,
the hidden-boxes branch removed, the checked section reading the
unchecked one, and the fixture's two keys taken away. `40-log.md` has
each with its output, including the control that shows the drag test's
order assertion is the line carrying the claim.

The whole done gate ran green, `tool/measure` included, against the
machine-wide stack on `:8080`. The keystroke over the bridge is 1003us
median before the change and 1008us after on an idle machine, both from
the release library; three earlier readings taken while the machine was
still busy scattered to 1323us, and the bridge floor scattered with them.
`Order::of` running twice per note read is off the keystroke path
anyway: `note_of` has one caller, `read_note`, and `Reply::Edited`
carries no `Note`.

## Documentation

Updated in the same pass: `core/doc/architecture/application-api.md`.
Deliberately left alone: `core/doc/architecture/bindings.md` — nothing
about the bindings changed and `api.rs` gained no line;
`mobile/doc/architecture/editor.md` — the shell draws nothing yet, which
is `F114`'s; `doc/toolbox.md` — no command was added or respelled.

## Follow-up

```yaml
the fixture exercises the two keys only empty:
  V8's cost, taken as the plan wrote it. The Dart decoder is proved to
  read the keys and to refuse a missing one, but no non-empty row
  crosses it. What would show a wrong Dart mapping is F114's first
  widget test over a real answer.
Order::of runs twice per note read:
  V6, unchanged: once in lines_of for `indented`, once inside
  Checklist::of. Nothing measured moved, and a note is read when it
  opens and when a remote change lands, never per keystroke.
```
