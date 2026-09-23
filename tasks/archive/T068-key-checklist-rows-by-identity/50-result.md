# Result: T068

## Commit

Final: branch `review/T068`, one commit **044e912 (597f41c rebased onto 10e2b63, no conflict; both gates re-run green)** on 340f469 (the
executor's 697c7cd on `feat/T068-checklist-rows-keyed-by-identity`,
rebased without a conflict, the review's changes amended in; see
`40-log.md`, "Review"):

```text
feat(editor): keep a checklist row's field when lines move above it

Each row's field and widget were keyed by the row's line, so a line
another device added or removed above a focused row, or an undo,
handed that row's field to its neighbour: Android restarted the
keyboard and the word being composed was lost.

The core now names every row: ChecklistRow.id is the line's key, or
the key its newline would mint, unique per section and the same on
every device, sent as 16 hex digits so a JavaScript shell reads it
exactly. The shell keeps fields, row elements and the drag by it, and
carries a row's composing region through the row's own text. A drag,
or a drop held for its answer, whose rows change under it is let go
rather than painting one row's picture on another.

Closes T068
```

## Summary

A checklist row now has an identity from the core, and the shell keys
everything that belongs to a row by it. The id is `Order::key(line)`,
else the key the line's `\n` mints (read in one pass over the body and
carried on `Note.newline_keys`); a taken id is walked on through
`derived_key` until free, held keys first and keyless lines in text
order, so every device answers the same ids. On the wire it is a hex
string. The shell's `ChecklistFields` map, the row `GlobalKey`s, the
`DraggingRow` and context keys use it; the row's composing region is
carried through its own text (`carriedRegion`), and `carriedRowRegion`
is gone. A drag whose unchecked rows (id, parent) change before the
drop is let go without a send.

Where to look: `row_ids` in `model.rs` (the rule), `ChecklistFields.keep`
and `drawing`, `_writeRow`, and `_letGoOnceAnswered` in the body.

## Changes

```yaml
core/crates/keepclone-document:
  src/model.rs:          ChecklistItem.id; row_ids; Note.newline_keys;
                         Checklist::of(lines, newline_keys); derived_key
                         moved here (pub(crate)) from editor/text.rs
  src/document.rs:       Document::newline_keys (required); note() fills it
  src/loro/body.rs:      newline_keys: every \n's minted key, one pass
  src/loro/document.rs:  the Loro implementation
  src/session.rs:        Session::checklist passes the keys
  src/editor/text.rs:    uses model::derived_key
  tests/checklist.rs:    row-id tests; existing item comparisons read
                         (line, parent, context) through `placed`
  tests/undo.rs, convergence.rs, support/mod.rs: an undone deletion,
                         two synced devices; row_id helper; Recording
                         delegates newline_keys
core/crates/keepclone-core:
  src/application/messages.rs: ChecklistRow.id: String (no longer Copy)
  src/application/editor.rs:   rows_of writes {:016x}
  tests/application_editor.rs: id kept when a line is added above, hex;
                               a context row carries its line's id
generated (flutter_rust_bridge_codegen generate): frb_generated.rs,
  frb_generated.dart, third_party/.../messages.dart
mobile/lib/notes/editor:
  checklist_fields.dart:  RowField.id; map by id; keep((id, line));
                          drawing(id); holds by id; shiftAfter moves
                          line only; [](line) is the lookup by line
  open_note_editor.dart:  _showRows/_writeRow (region through the row's
                          text), _caretAfterDeleting, _rowWithCaret
  note_checklist_body.dart: keys by id, _liftedId, _liftedOver and the
                          cancel, pruning of keys of rows gone
  note_editor_screen.dart: one line: _handOffToTheBody by id
  input/composing_region.dart: carriedRowRegion removed
mobile/test: rowOf(line, id:) defaulting to '$line'; golden_path reads
  id; trash_view_test; rewritten and new editor and widget tests;
  carriedRowRegion unit tests removed
docs: core application-api.md, document.md; mobile editor.md
```

## Tests

```yaml
core gate:   cargo fmt --check clean; clippy --all-targets -D warnings
             clean; cargo test --no-fail-fast 1034 passed, 0 failed,
             39 ignored
bindings:    regenerated and committed; a second generate changes
             nothing; the collision check prints nothing
mobile gate: dart format 0 changed; flutter analyze no issues;
             flutter test 1318 passed (the baseline had 1318: six
             tests went with the body carry, six were added)
grep carriedRowRegion mobile/lib mobile/test: nothing
red first:   every new test was run against a broken rule; the table
             is in 40-log.md
```

On a phone (not run; no device in this session):

1. A checklist open and a word half typed in its third row (the
   suggestion strip showing); on another device add an item at the
   top. The row keeps the keyboard, the suggestion and the caret.
2. The same with an item above deleted on the other device, and with
   an undo on this device that brings a deleted row above back.
3. A return in the middle of a row: the head keeps its row, the caret
   moves to the tail, a new row below; typing continues without a
   keyboard flicker in the rows below.
4. Hold a row's handle, and while holding have the other device add
   an item above: the row drops back into the column, nothing moves,
   releasing sends nothing; a fresh drag works.
5. Hold a handle while the other device only edits a row's words:
   the drag stays in the hand; the drop is refused and the note
   redrawn (V9), as before.
6. Tick and untick a focused row: it keeps its field and focus across
   the sections, as before.

## Documentation

```yaml
core/doc/architecture/document.md: the model summary (id, newline_keys);
  "A checklist row is named by its line's key, never by its \n" (trap
  on model.rs, loro/body.rs)
core/doc/architecture/application-api.md: the row's id in "The
  checklist is answered, not derived"; "A row is drawn by its id; its
  line is only where it stands" (trap on messages.rs, editor.rs)
mobile/doc/architecture/editor.md: the rows yaml; "A row's line moves
  before the core answers" (fields keyed by id); new "A drag lifted
  over rows that change ends as a cancel"; "A row's composition is
  carried through the body, on its line" replaced by "A row is kept by
  its id, and its composition through its own text"
left alone: ADR-0039 (the id is a read of r20's key and changes no
  decision)
```

## Follow-up

- `Note.newline_keys` is read on every `note()`, card previews
  included: measured by the review at ~0.23 ms per read of a 200-line
  checklist on the host (release), a quarter of `note()`; left eager.
- A join keeps the upper row's id (its key), so the focus moves from
  the lower row's field, as it did with line keys; a keyless upper
  line takes the lower `\n`'s id, which keeps the focused field.
- The hex padding is pinned by the review (`row_id`'s unit tests).

## Review

Fresh review, 2026-09-23 (`40-log.md`, "Review"): gates green before
and after (core 1036 passed; mobile +1334); bindings regenerate byte
for byte; fifteen mutations, three of which survived the executor's
suite and now have a test each. One defect fixed: a note read before
the drop but drawn after the release, carrying a line added above,
painted the held drop's picture on other rows; the rows are now
compared for a held drop too. The padding is pinned.

## Device check, 2026-09-24, build 044e912

Walked by the maintainer on a Galaxy S23 with SwiftKey, with the emulator as the second device.

- Steps 1 and 2: broken. The row keeps its field, but its caret moves by the size of a line added or removed above; filed as B103.
- Step 3: pass. A return in the middle of a row moves the caret to the tail; a backspace at the start joins the row back.
- Steps 4, 5 and 6: pass.
