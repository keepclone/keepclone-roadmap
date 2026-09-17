# Result — F097: give the core the note document and its editor

## Commit

Proposed, not made:

```text
feat(editor): make a note one text the core edits, orders and undoes

A note's body is one Loro text; a line's heading, tick, key and
placement are a mark on its newline naming that newline. A checklist
line names the line it is placed under by key, and parent and rank are
one value, so a line added under a dragged item follows it and two
moves of one family never split it, as on Keep. The view shows one
level and a nested row is one item. Every edit Keep's editor makes is
an operation, typing is grouped into undo steps, and the document
exports the deltas and checkpoints sync will carry; the checkpoint is
1.36 times the body, a keystroke 103 bytes. The playground that
reviewed it moves into core/playground with a headless driver, and
doc/differences-from-keep.md lists what differs on purpose.

Closes F097
```

## Summary

`core/crates/keepclone-document` holds a note as a CRDT document of
ADR-0039's model as corrected in this round: one body text with
per-line attributes (heading, tick, key, placement `{parent, rank}`), a
one-line title, registers, two add-wins sets. Every operation of Keep's
editor is a function over the `Document` trait, a `Session` holds what
lives only while a note is open, `LoroDocument` (Loro 1.16.0) is the one
implementation, and the crate exports and imports deltas and
checkpoints. No shell reaches it yet.

This round, after the maintainer's review of the third:

```yaml
Bug 6 (executor 1):  keys minted from a newline's id; one placement value
                     per line; model::Order reads families by key, with
                     the unreadable, shared-key and cycle reads; moving,
                     nesting or indenting a family writes its head alone
C, D (executor 1):   a return at an item with lines under it makes the
                     first of them; forward delete, a no-op at a row's end
E, F (executor 2):   renumbering stops at a number already past the new
                     one; a return inside a heading keeps both halves
                     headings; an empty line above a line simply goes on
                     backspace or Delete
D24 (executor 2, the maintainer's correction): a nested row is one item
                     (as_one_item before drag, tick, untick, outdent, X);
                     the X on a top-level row takes every row under it
I, H (executor 2):   core/playground/ (crate, page, driver, README, slice,
                     toolbox rows, page); doc/differences-from-keep.md
ADR-0039:            model yaml and prose corrected to the placement, r20
                     restated, r21 added, the two-attribute shape in
                     alternatives, the round's Revisions entry extended
```

Where to look first:

```yaml
the order:            src/model.rs Order::of, Checklist::of
one placement write:  src/editor/ranks.rs; src/loro/body.rs PLACEMENT
one item:             src/editor/checklist.rs as_one_item, drag
E, F:                 src/editor/lines.rs renumber_below, join;
                      src/editor/text.rs split_attributes
the specification:    core/doc/architecture/document.md
```

## Changes

```yaml
core/crates/keepclone-document/:   new crate
  src/model.rs:         Line {key, parent, rank}, LineAttribute::{Key,
                        Placement}, Order, Checklist with context rows
  src/document.rs:      trait Document, newline_key
  src/loro/body.rs:     the carrier: heading, checked, key, placement
  src/editor.rs:        Body over Order (data: parent, children, carried;
                        view: head, family)
  src/editor/ranks.rs:  placements, tie re-ranking
  src/editor/text.rs:   characters, marks, the bullet; a split's
                        attributes, keys and placements; F 5.1
  src/editor/lines.rs:  return, markers, renumbering (E), join (F 5.2),
                        forward delete (D), headings
  src/editor/checklist.rs: show, hide, tick, add item, indent, outdent,
                        the X, the drag, as_one_item (D24)
  src/session.rs:       Session, delete_forward
  tests/:               252 tests + 1 doctest (checklist 82, convergence
                        37, document 22, operations 47, rank 11, session
                        17, sync_surface 10, undo 26)
  examples/state_size.rs: keys and placements in the history
core/playground/:       new workspace member keepclone-playground:
                        src/lib.rs (Pane over Session), www/index.html,
                        www/app.js, README.md, driver/package.json
                        (playwright-core 1.63.0 exactly), its lock,
                        driver/scenarios.mjs (twelve scenarios)
core/Cargo.toml, core/Cargo.lock: members gain playground
.gitignore:             playground/www/pkg, playground/driver/node_modules
doc/architecture/slices/schema.yml: core's source_roots gain core/playground
core/doc/slices/playground/: the slice; slices/README.md table and edges
core/doc/slices/document/document.md: the file list
core/doc/architecture/document.md: the specification as built
core/doc/architecture/playground.md: new; indexed in core/doc/architecture.md
                        and core/CLAUDE.md
doc/differences-from-keep.md: new; linked from README.md, ADR-0039 and
                        one-text.md
doc/adr/0039-…md:       built_note, model yaml, prose, r10, r20, r21,
                        alternatives, Revisions
doc/adr/0039-…/state-size.md: the table (executor 1), the rerun range
doc/adr/0039-…/one-text.md: the link to the differences page
doc/adr/README.md:      ADR-0039's row
doc/toolbox.md:         state_size, playground build, serve and drive rows
earlier rounds, unchanged here: ADR-0007, ADR-0015, ADR-0038,
                        versioning.md, the successor notes in
                        frontend/doc/architecture/editor{,-screen}.md
```

## Tests

The whole done gate, run at the close:

```text
cargo fmt --check                         clean
cargo clippy --all-targets -D warnings    clean
cargo test -p keepclone-document          252 passed + 1 doctest
cargo build --target wasm32 -p keepclone-document    ok
state_size                                gate: pass (checkpoint 27,958 =
                                          1.37x; five reruns 27,588 to
                                          27,799; keystroke 103, tick 144)
wasm-pack build playground                ok
cairn arch check                          5 notices, no error: the four
                                          pre-existing unused-edge notices
                                          and the same notice for
                                          playground -> document (no .rs
                                          is read)
cairn adr check, roady task check         no findings
named tests (3, 5)                        3, 5
withdrawn names, indent, block, loro:: greps   nothing
loro in Cargo.toml                        the document crate's only
ADR greps                                 0; built: partial; README 1, ADR 2
document.md stale phrases                 nothing
playwright pin, .gitignore, playground refs    1; 2; 1 and 10
git diff --stat -- frontend/lib           empty
```

The driver, headless against the page served on 127.0.0.1:8765
(`node core/playground/driver/scenarios.mjs http://127.0.0.1:8765/`):
12 of 12 passed, no page error: merge-experiment ("Aliane1aBxb\nClicne3c"
on both), bug-6 (line1, line3, line2, 2.1, 2.2, a, 2.3 on both),
nest-versus-drag (whole, landed flat below C on both),
drag-nested-row-alone, cross-on-a-parent (and its undo), b4.2, b4.1,
b5.1, b5.2, forward delete at a row end, return at a parent's end, g
("mobileweb" on both).

## Documentation

- `core/doc/architecture/document.md`: the model with keys and
  placements; the order and its reads; every changed operation (return,
  renumbering, headings, join, forward delete, indent, outdent, the X,
  the drag); two traps replace "A family's drag has to write the same
  sequence": "A line's placement is one value" and "The data nests
  deeper than the view"; convergence and anomalies; the D-items with
  who decided.
- ADR-0039 corrected (the orchestrator lifted the boundary on its model
  and prose); `one-text.md` gains only the link.
- Left alone: `frontend/doc/architecture/editor.md` and
  `editor-screen.md` (the Boundaries).

## Follow-up

**Open to veto** (taken without the maintainer):

1. Keys minted from a newline's id (FNV-1a), a split's tail key derived
   from the inserted newline's key (D19).
2. The unreadable, shared-key and cycle reads of the order (D19).
3. Outdent places the rows below it in its family under it, and may
   change the checked section's context row of ticked rows it adopts
   (D23).
4. Deleting ticked items places a deleted line's unticked lines where
   the highest ticked line above them stood (D23).
5. A join or cut removing a line places the lines under it under the
   survivor's family head (D23).
6. A return inside an item with lines under it makes its tail the first
   of them (D20).
7. F 5.1 also with checkboxes shown, and a paste's line breaks inside a
   heading keep the heading (D22).
8. F 5.2 for any lower line, not only a heading; a selection deleted
   over an empty line's newline still keeps the first line's
   attributes.
9. A nested landing goes right before the row below the gap (D11).
10. A paste with line breaks at an item's end uses the inside rule.
11. Forward delete: a character is typing, a join or no-op an operation
    that disarms (D21).
12. The context row's shape, once per run (D18).
13. The playground: a workspace member, named `keepclone-playground`,
    `wasm-opt` off; `core/playground` added to the core registry's roots.
14. The differences page's third entry (a trashed note's text can be
    selected), found by the plan's grep.

**Resolved by the maintainer this round, no longer open:** executor 1's
"the X on a nested row holding lines under it rewrites their placements"
is now the rule (D24), and "dragging such a row carries them" was
reversed (the row moves alone). The X on a top-level row taking every
row nested under it is the maintainer's rule.

**Recorded, not built:**

- Which of two concurrent placements of one family wins follows Loro's
  order, where Keep let the offline device win; accepted by the
  orchestrator, on the differences page.
- A whole line selected from its start hands its attributes on to the
  next line (the join rule read literally), unconfirmed as product
  behaviour.
- No escalation is open: executor 1's (ADR-0039's model and prose) was
  answered by the orchestrator lifting that boundary.
