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
level and a nested row is one item, and a ticked item holds only ticked
nested items: a return on it makes a ticked item, and a merge that
breaks the rule is mended. Every edit Keep's editor makes is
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
tick rule (the maintainer's final review): unticking a nested row
                     unticks its ticked rendered parent in the same
                     commit; after an import, undo or redo the session
                     unticks a ticked item holding an unticked row, in a
                     commit outside undo; a return or pasted line break
                     on a ticked item makes a ticked item; a selection
                     deleted across items unticks an item it left
                     holding an unticked row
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
the tick rule:        src/editor/checklist.rs set_checked,
                      untick_items_holding_unticked_rows; src/editor/text.rs
                      tick_like, start_fresh, delete_text; src/session.rs
                      keep_ticked_items_whole; src/loro/document.rs
                      commit_outside_undo, undo_manager
E, F:                 src/editor/lines.rs renumber_below, join;
                      src/editor/text.rs split_attributes
the specification:    core/doc/architecture/document.md
```

## Changes

```yaml
core/crates/keepclone-document/:   new crate
  src/model.rs:         Line {key, parent, rank}, LineAttribute::{Key,
                        Placement}, Order, Checklist with context rows
  src/document.rs:      trait Document, newline_key, commit_outside_undo
  src/loro/document.rs: LoroDocument; the outside-undo origin excluded
                        from every undo manager it makes
  src/loro/body.rs:     the carrier: heading, checked, key, placement
  src/editor.rs:        Body over Order (data: parent, children, carried;
                        view: head, family)
  src/editor/ranks.rs:  placements, tie re-ranking
  src/editor/text.rs:   characters, marks, the bullet; a split's
                        attributes, keys and placements; F 5.1
  src/editor/lines.rs:  return, markers, renumbering (E), join (F 5.2),
                        forward delete (D), headings
  src/editor/checklist.rs: show, hide, tick, add item, indent, outdent,
                        the X, the drag, as_one_item (D24); the tick
                        rule and untick_items_holding_unticked_rows
  src/session.rs:       Session, delete_forward; the untick after an
                        import, undo and redo
  tests/:               266 tests + 1 doctest (checklist 91, convergence
                        39, document 22, operations 47, rank 11, session
                        17, sync_surface 10, undo 29)
  examples/state_size.rs: keys and placements in the history
core/playground/:       new workspace member keepclone-playground:
                        src/lib.rs (Pane over Session), www/index.html,
                        www/app.js, README.md, driver/package.json
                        (playwright-core 1.63.0 exactly), its lock,
                        driver/scenarios.mjs (fifteen scenarios)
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
cargo test -p keepclone-document          266 passed + 1 doctest
cargo build --target wasm32 -p keepclone-document    ok
state_size                                gate: pass (checkpoint 27,416 =
                                          1.34x; keystroke 103, tick 144)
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

The tick rule's tests, each checked to fail with the rule, the repair
on import, the repair on undo or the undo exclusion taken out:

```yaml
checklist.rs:   unticking_a_nested_item_of_a_ticked_item_unticks_that_item_alone
                an_item_stays_unticked_when_its_last_nested_item_is_ticked
                unticking_a_nested_item_unticks_the_item_it_renders_under_after_a_family_nest
                deleting_a_ticked_item_keeps_an_unticked_row_under_it_flat_in_its_place
                  (the defensive guard, on a written document)
                return_on_a_ticked_item_starts_a_ticked_one_after_it_in_the_order
                  (was …_starts_an_unticked_one_…)
                a_return_at_the_end_of_a_ticked_item_with_nested_lines_nests_a_ticked_item_first
                a_return_inside_a_ticked_nested_item_keeps_both_halves_ticked
                a_paste_with_two_line_breaks_into_a_ticked_item_makes_each_line_a_ticked_item
                a_selection_deleted_across_items_leaves_no_ticked_item_holding_an_unticked_row
convergence.rs: an_item_ticked_while_the_other_device_adds_under_it_ends_unticked
                an_item_ticked_while_the_other_device_unticks_under_it_ends_unticked
                  (both peer orders)
undo.rs:        one_undo_of_unticking_a_nested_item_ticks_it_and_its_item_again
                unticking_an_item_after_an_import_is_no_undo_step_of_this_device
                undoing_an_untick_after_a_row_was_added_under_the_item_keeps_it_unticked
confirmed:      a_join_of_an_item_with_nested_lines_onto_a_nested_item_gives_them_to_its_parent
                a_pasted_newline_at_the_end_of_an_item_with_nested_lines_nests_them_first
```

The driver, headless against the page served on 127.0.0.1:8765
(`node core/playground/driver/scenarios.mjs http://127.0.0.1:8765/`):
15 of 15 passed, no page error: merge-experiment ("Aliane1aBxb\nClicne3c"
on both), bug-6 (line1, line3, line2, 2.1, 2.2, a, 2.3 on both),
nest-versus-drag (whole, landed flat below C on both),
drag-nested-row-alone, cross-on-a-parent (and its undo),
untick-a-nested-item-of-a-ticked-item (food unticked, cheese ticked;
one undo ticks both), tick-against-an-added-nested-item (food and salt
unticked, bread and cheese ticked, on both), return-on-a-ticked-parent
(food, salt, bread, cheese all ticked, map alone unticked), b4.2, b4.1, b5.1, b5.2,
forward delete at a row end, return at a parent's end, g ("mobileweb"
on both).

## Documentation

- `core/doc/architecture/document.md`: the model with keys and
  placements; the order and its reads; every changed operation (return,
  renumbering, headings, join, forward delete, indent, outdent, the X,
  the drag); two traps replace "A family's drag has to write the same
  sequence": "A line's placement is one value" and "The data nests
  deeper than the view"; convergence and anomalies; the D-items with
  who decided. The tick rule and the session's untick after an import,
  undo or redo (Checkboxes, D6, D23's guard, a convergence row), with a
  trap, "A write the session makes on its own has to be kept out of
  undo"; the join and paste rules marked as the maintainer's.
  A return or paste on a ticked item makes ticked items; a selection
  delete across items unticks; the delete guard is described as
  defensive code.
- `core/doc/architecture/playground.md`: the three tick scenarios listed.
- `doc/differences-from-keep.md`: "Pasting several lines into a ticked
  item makes ticked items" (the maintainer's intended difference).
- ADR-0039 corrected (the orchestrator lifted the boundary on its model
  and prose); `one-text.md` gains only the link. Its prose states no
  tick behaviour the tick rule changes, so it is unchanged by it.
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
   the highest ticked line above them stood (D23): now defensive code,
   since no local operation leaves an unticked row under a ticked item.
5. A return inside an item with lines under it makes its tail the first
   of them (D20).
6. F 5.1 also with checkboxes shown, and a paste's line breaks inside a
   heading keep the heading (D22).
7. F 5.2 for any lower line, not only a heading; a selection deleted
   over an empty line's newline still keeps the first line's
   attributes.
8. A nested landing goes right before the row below the gap (D11).
9. A paste with line breaks at an item's end copies the item's
   attributes as a return inside does.
10. Forward delete: a character is typing, a join or no-op an operation
    that disarms (D21).
11. The context row's shape, once per run (D18).
12. The playground: a workspace member, named `keepclone-playground`,
    `wasm-opt` off; `core/playground` added to the core registry's roots.
13. A selection deleted across items that leaves an unticked row under
    a ticked item (by the unreadable read) unticks that item in the same
    commit, rather than ticking the row.
14. The differences page's third entry (a trashed note's text can be
    selected), found by the plan's grep.

**Confirmed by the maintainer in the final review:**

- A join or cut removing a line places the lines under it under the
  survivor's family head (D23), also when that is a nested item: they go
  after the ones already there
  (`a_join_of_an_item_with_nested_lines_onto_a_nested_item_gives_them_to_its_parent`).
- A paste with line breaks at the end of an item with nested lines
  extends the item with the first line and nests each further one at
  the top of its nested items, in order
  (`a_pasted_newline_at_the_end_of_an_item_with_nested_lines_nests_them_first`).
- The tick rule, and the session's untick of a ticked item holding an
  unticked row after an import, undo or redo.
- A return, or each line break of a paste, on a ticked item makes a
  ticked item; the paste differs from Keep on purpose.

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
