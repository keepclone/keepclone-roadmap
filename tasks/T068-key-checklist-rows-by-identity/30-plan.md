# Plan: T068, key checklist rows by identity

## Analysis

```yaml
core (5b6e62a), keepclone-document:
  model.rs     Order::key(line): Line.key with a shared key dropped;
               ChecklistItem {line, parent, context}; Checklist::of(lines)
  document.rs  newline_key(line): the key the \n mints, one body scan per
               call; note() is the one place a model Note is built
  editor/text.rs  derived_key (splitmix64's finaliser), private
keepclone-core application/editor.rs: rows_of copies the items across
mobile (B070's 0750adb on top):
  checklist_fields.dart     line -> RowField; drawing(answeredLine);
                            holds; shiftAfter re-keys by new index
  note_checklist_body.dart  _rowKeys, DraggingRow and context row keys
                            by line
  open_note_editor.dart     _writeRow carries the region through the
                            body (carriedRowRegion); rows[line] lookups
```

## Implementation strategy

- **Core: `ChecklistItem.id: Key`**, read by `Checklist::of`. It is
  `Order::key(line)`, else the line's newline key. If that id is already
  given, apply `derived_key` until it is not. Held keys go first, then
  keyless lines in text order, so every device gives the same answer.
  A context row carries its line's id. `derived_key` moves to
  `model.rs` so there is one copy.
- **The newline keys come in one pass.** A new `Document::newline_keys()
  -> Vec<Key>` walks the body once. `Document::note()` stores the
  result on the model `Note`, and `Note::checklist()` and
  `Session::checklist()` pass it to `Checklist::of`. Calling
  `newline_key` per line would scan the body once per line.
- **Wire: `ChecklistRow.id: String`**, 16 lowercase hex digits (veto
  1). It is a new field on an existing type, so no stub is needed.
- **Shell: the map is keyed by id.** `ChecklistFields.keep` takes
  `(id, line)` pairs. A kept field has its `line` and `answeredLine`
  reset to the answer's line. `drawing(id)` becomes a map lookup, and
  `holds` checks by id. `shiftAfter` moves `line` only and never
  re-keys. Lookups by line (`_placeCaret`, the screen's first row,
  `_rowKey`'s callers) go through `atLine(line)`.
- **A row's region is carried through its own text**:
  `carriedRegion(was.composing, before: was.text, after: text)`, as the
  title does, and `carriedRowRegion` goes. `_rowKeys`, the
  `DraggingRow` key and the context row's key use `row.id`.
- **Drag (after F132):** the drag records the ids of the unchecked rows
  when it is lifted. An answer that draws a different list of ids ends
  the drag as a cancel, through F132's cancel path: nothing is sent and
  the picture is released (veto 3). The drop would be refused anyway,
  because the view has moved (V9).
- Rejected: the `\n`'s Loro id (an undo re-creates it, and a join keeps
  the lower line's `\n`); a movable list of lines (ADR-0039 r13).

**What stays keyed by line:** `RowField.line` and the caret arithmetic
(`lineStartUnits`, `_rowUnits`), every operation's line and gap,
`DrawnRow` and the gap arithmetic in `checklist_drag.dart`, and
`inStep`. These are positions in the view, not identities.

## Open to veto

| # | question | default | alternative |
|---|---|---|---|
| 1 | id on the wire | `String`, 16 hex digits: crosses FRB and a future `postMessage` shell unchanged | `i64` bits: `int` on Android, but a `BigInt` or a rounded number in JS (> 2^53) |
| 2 | the body's one field (boxes hidden) | nothing changes | none |
| 3 | an answer that changes the rows mid-drag | the drag ends as a cancel | measure again by id and keep the drag in the hand; the drop is still refused (V9) |
| 4 | order against F132 | F132 first, on line keys; T068 then re-keys it | T068 first: F132's plan is re-read, and it waits for T068's slot after F142 |
| 5 | test rows from `rowOf` | the id defaults to the line (`'$line'`); tests that move lines pass ids | every call names an id (29 sites) |

## Files

```yaml
core/crates/keepclone-document/: src/model.rs (the id, Note's keys,
  derived_key), document.rs, loro/{document,body}.rs (one-pass read),
  editor/text.rs, session.rs; tests/{checklist,convergence,undo}.rs,
  tests/support/mod.rs (Recording delegates the new method)
core/crates/keepclone-core/: application/{messages,editor}.rs; a test
core/doc/architecture/{document,application-api}.md: the id, a trap
generated (never by hand): core/bindings/flutter, mobile/packages
mobile/lib/notes/editor/: checklist_fields, open_note_editor,
  note_checklist_body, note_editor_screen, input/composing_region
mobile/test/: note_fixture.dart, support/golden_path.dart, editor tests
mobile/doc/architecture/editor.md: B070's per-row section and "A row's
  line moves before the core answers" rewritten; a trap
```

## Task checklist

- [ ] On B070 and F132 as landed: re-read the shell phase against the
      drag code F132 left.
- [ ] Core: `newline_keys()`, `ChecklistItem.id`, unique; tests red,
      then green.
- [ ] Facade: `ChecklistRow.id` in hex, a test, the doc; regenerate and
      run the collision check.
- [ ] Shell: fields, regions, widget keys and the drag's cancel by id;
      widget tests red, then green.
- [ ] Docs with traps (editor.md, application-api.md, document.md);
      gates below.

## Load-bearing tests (a reviewer repeats each mutation and sees red)

| claim | mutation |
|---|---|
| the id survives an insert and a delete above, a tick and a drag | `id = line as Key` |
| a join keeps the upper row's id; an undone deletion restores it | ids from `newline_keys` alone |
| no section repeats an id (keyless and shared-key lines included) | fallback dropped, `key.unwrap_or(0)` |
| two synced devices answer the same ids, keyless rows included | fallback minted from the local peer |
| a focused, composing row keeps its controller, focus and region when a line is added above, and when one is removed | `keep` keyed by line again; the region carried through the body |
| a drag lifted when a line arrives above ends without a send, and no row is drawn in another row's place | `_rowKeys` by line; the cancel removed |

## Boundaries

- Do not change any operation's arguments or `Reply`. The id is only
  something to draw by, and the core never takes it back.
- Do not touch how the body field (boxes hidden) carries its region or
  caret, or the title's (B070's).
- The id is only read: no key is written on read and no keyless line
  is repaired. `Order`, the ranks, the placement and `Line.key`'s
  minting stay as they are (ADR-0039 r20).
- Nothing generated is edited by hand, and `frontend/` is not touched.

## Definition of done

```sh
export CARGO_TARGET_DIR={keepclone}/agent2/core/target
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate 2>&1 \
  | grep 'randomly pick one' \
  | perl -ne 'my ($k) = /\(key="([^"]+)"/; my %n; $n{$1} = 1 while /"name":"([^"]+)"/g; print "$k\n" if keys %n > 1'
                                       # prints nothing
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze       # no issues
cd mobile && fvm flutter test          # all green
grep -rn "carriedRowRegion" mobile/lib mobile/test   # nothing
```

## Risks

- Newline keys cost one cursor lookup per line on every answer. A long
  note's facade test would show it as time.
- F132's cancel may be reachable only from the gesture. If so, the
  cancel belongs in the body's state, next to `_drag`.
- B070's per-row region tests are written against the body carry.
  Rewrite them, because deleting them loses the case where the row's
  own text changes.
