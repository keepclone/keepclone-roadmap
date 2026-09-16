# Result — F097: give the core the note document and its editor

## Commit

Proposed, not made:

```text
feat(editor): make a note one text the core edits, orders and undoes

A note's body is one Loro text; a line's heading, tick, indent and rank
are a mark on its newline naming that newline, since a bare mark takes
in a newline typed beside it concurrently and a map by character id
loses a line's attributes on undo. A checklist reads in rank order, so
a drag writes ranks and never text: an item dragged on two devices
comes out once, and an edit follows it, as on Keep. Every edit Keep's
editor makes is an operation over the text, typing is grouped into undo
steps, an empty checklist is an empty body, and ending a list takes its
spaces. The checkpoint is 1.31 times the body, a keystroke 103 bytes.

Closes F097
```

## Summary

A new crate, `core/crates/keepclone-document`, holds a note as a CRDT
document of ADR-0039's model as revised on 2026-09-16 and 2026-09-17:
one body text with per-line attributes (heading, tick, indent, rank), a
one-line title, registers, and two add-wins sets. Every operation of
Keep's editor is a function over a `Document` trait, a `Session` holds
what lives only while a note is open, and `LoroDocument` (Loro 1.16.0)
is the one implementation. The crate exports and imports the deltas and
checkpoints F098 will carry; nothing reaches it yet.

This round, after the maintainer's review of the second pass:

```yaml
order:     a rank per line (src/rank.rs, ADR-0015's rankBetween ported);
           model::order reads it; showing checkboxes mints ranks; every
           checklist rule reads Body::order
drag:      writes the moved lines' ranks, head first, then the level,
           never text; lands per 4.2 on rows of the unchecked view
hide:      moves the text into the order, clears ticks, indents, ranks
empty:     an empty checklist is an empty body; "add item" makes the
           first item; the X touches only its own lines
fixed:     4.1 return keeps the indent, 4.3 a family indents, 4.4 a
           context row for a ticked child's unticked parent, a ticked
           line's backspace writes nothing, a list ends with its spaces
```

Where to look first:

```yaml
R1, the family drag:  src/editor/checklist.rs drag(); the trap "A
                      family's drag has to write the same sequence on
                      every device" in document.md
minting and ties:     src/editor/ranks.rs
the order:            src/model.rs order(), Checklist::of; src/editor.rs
                      Body
the specification:    core/doc/architecture/document.md
```

## Changes

```yaml
core/crates/keepclone-document/:          new crate
  Cargo.toml:           loro "=1.16.0", thiserror
  src/rank.rs:          rank_between, RankError, is_insertable
  src/model.rs:         Note, Line (rank included), LineAttribute (Rank
                        included), order(), Checklist with context rows,
                        marks, RichText, Anchor, registers
  src/document.rs:      trait Document; lines() may be empty
  src/editor.rs:        Body (the order, family, head, an empty body),
                        whole-line inserts and deletes that touch only
                        their own lines, orphan repair in the order
  src/editor/ranks.rs:  placement between neighbours, tie re-ranking,
                        spread by halving
  src/editor/text.rs:   characters, marks, the bullet; a return's new
                        lines' attributes and ranks
  src/editor/lines.rs:  return, markers continued and ended with their
                        spaces, backspace at a line's start over the order
  src/editor/checklist.rs:
                        show (mints), hide (orders the text), tick,
                        indent (4.3), the drag over ranks (4.2), the X,
                        add item
  src/marker.rs:        markers after leading spaces, their arithmetic
  src/session.rs:       Session<D>, Clock, TYPING_STEP_MILLISECONDS; a
                        backspace on an empty body
  src/loro/{document,body,sets,tags}.rs:
                        LoroDocument, the body with its four line keys,
                        the observed-remove sets, set tags
  tests/:               checklist 52, convergence 31, document 18,
                        operations 38, rank 11, session 16,
                        sync_surface 10, undo 21; support/ builds notes,
                        empty bodies and device pairs
  examples/state_size.rs: ADR-0039's size gate (D9), ranks in its history
core/Cargo.lock:        the loro tree
core/CLAUDE.md:         the crate in the layout
core/doc/architecture.md:          the crate in the diagram and index
core/doc/architecture/document.md: the specification (below)
core/doc/slices/README.md, core/doc/slices/document/:
                                   the slice and its file list
doc/adr/0015-ordering-via-rank-strings.md: binds src/rank.rs
doc/adr/0039-a-note-is-a-crdt-document-of-our-own.md:
                        built: partial, built_note, r10 with ranks, a
                        Revisions entry for the built revision
doc/adr/0039-…/state-size.md:      the measurement with ranks, verdict
doc/adr/README.md:      the 0039 row
doc/adr/0007-checklists-are-a-view.md: a sentence in its Revisions
doc/architecture/versioning.md:    generation 1 is the CRDT note (D3)
doc/toolbox.md:         the state_size row
frontend/doc/architecture/{editor,editor-screen}.md:
                        a successor blockquote each, nothing else
```

`doc/adr/0038-…` is modified in the tree by the maintainer's review
(its diagram), not by this task.

## Tests

The Definition of done, run after the last edit and judged against the
third round's baseline in `40-log.md`:

```text
cd core && cargo fmt --check                          pass, exit 0
cd core && cargo clippy --all-targets -- -D warnings  pass, clean
cd core && cargo test -p keepclone-document           pass, 197 tests and
                                                      1 doctest: checklist
                                                      52, convergence 31,
                                                      document 18,
                                                      operations 38, rank
                                                      11, session 16,
                                                      sync_surface 10,
                                                      undo 21
cd core && cargo build --target wasm32-unknown-unknown
  -p keepclone-document                               pass, builds
cd core && cargo run … --example state_size           pass, "gate: pass";
                                                      thirteen runs:
                                                      checkpoint 1.29-1.35x,
                                                      keystroke 103
cairn arch check                                      pass, exit 0, F096's
                                                      4 notices only
cairn adr check                                       pass, no findings
roady task check                                      pass, no findings
grep -c 'pub fn rank_between' src/rank.rs             pass, 1
test-name count (the four names)                      pass, 5
withdrawn test names                                  pass, nothing
block grep                                            pass, nothing
grep -rl loro --include=Cargo.toml                    pass, only the
                                                      crate's manifest
grep loro:: outside src/loro/                         pass, nothing
'line ranks and the drag over them' in ADR-0039       pass, 0
'^built: partial' in ADR-0039                         pass, line 7
cairn adr for src/rank.rs | grep -c ADR-0015          pass, 1
stale phrases in document.md                          pass, nothing
'src/rank.rs' in the slice page                       pass, 1
git diff --stat -- frontend/lib                       pass, empty
```

The tests the orchestrator named, each passing on both peer orders
where two devices take part:

```yaml
R1:            the_same_item_dragged_to_two_places_offline_comes_out_once
               (a family of three), a_family_dragged_on_two_devices_with_
               unequal_histories_lands_whole, a_family_dropped_nested_on_
               one_device_and_flat_on_the_other_keeps_one_drag
single item:   a_single_item_dragged_on_two_offline_devices_ends_in_one_place
edit follows:  an_edit_follows_an_item_dragged_on_the_other_device, and
               …_the_other_way_round
hide:          hiding_checkboxes_after_a_drag_keeps_the_dragged_order_in_
               text_mode; hiding_checkboxes_after_a_drag_elsewhere_orders_
               the_text_by_rank
markers:       the_backspace_right_after_a_continued_marker_leaves_an_empty_
               line; a_return_on_the_continued_marker_line_leaves_an_empty_
               line; return_on_a_line_of_only_spaces_and_a_marker_ends_the_list
4.1:           return_at_the_end_of_a_nested_item_gives_a_nested_unticked_
               item_below_it
4.3:           indenting_a_flat_item_with_children_nests_its_family_under_
               the_item_above
4.4:           a_ticked_nested_item_shows_its_unticked_parent_as_context_
               once_per_run
empty:         removing_the_last_item_leaves_an_empty_body_and_no_items
the X:         the_cross_changes_no_other_line_the_last_one_included;
               the_cross_on_one_while_the_line_above_is_ticked_on_the_
               other_keeps_the_tick
```

Two negative controls, run and reverted: writing the drag's level only
when it changes fails the nested-and-flat R1 test (verbatim in
`40-log.md`); removing the carrier's one-`\n` read fails the undone
join, deletion and hide tests. Nothing was checked on a device or on
Keep: no shell reaches the crate.

## Documentation

- **`core/doc/architecture/document.md`** specifies the crate as built:
  the model with ranks and the order, the empty body, the carrier with
  its fourth key, every operation (return and 4.1, markers ended with
  their spaces, the ticked backspace, the rank order with minting and
  ties, show and hide, the context row, add item, indent 4.3, the X,
  the drag with 4.2 and a figure), undo of a hide, what two devices
  converge to, the accepted anomalies (the drag's two gone; the hide's
  move, the D15 cut, two first lines in an empty body and Keep's
  dropped "x" in), and D1-D18 marked maintainer or prep. One new
  `trap:` block: a family's drag has to write the same sequence on
  every device.
- **ADR-0039**: `built_note`, r10's numbers, a Revisions entry;
  **ADR-0015**: one `binds` line; **`state-size.md`**: the table, the
  range over thirteen runs, the verdict, what ranks cost.
- **Left alone:** ADR-0039's model yaml and prose, `one-text.md` and the
  design notes (Boundaries); the Flutter pages beyond their blockquotes.

## Follow-up

For the maintainer, plainly.

1. **Escalation — R1.** The orchestrator preferred a drag that writes
   only the head's rank, nested lines ordered relative to their head.
   That needs the head found without the order it defines: by a line
   identity (the Boundaries forbid one; a `\n`'s id changes under undo)
   or by text position (then a nested line cannot change parent, nor 4.2
   land, without moving text). So the plan's shape is built, and holds:
   the family of three came out once and whole in both peer orders, at
   the higher peer's place. It holds only because every drag writes the
   same sequence; any future writer of ranks has to keep it (trap in
   `document.md`).
2. **A plan correction you may veto:** the drag writes the head's level
   always, not "if it changes". Written only on change, a nested drop on
   one device and a flat drop on the other gave one drag's place with
   the other's level.
3. **Defaults taken in preparation, open to veto:** the hide clears the
   ranks; a line without a rank sorts right after the line before it;
   tied lines are re-ranked by the operation that places a line between
   them; a backspace at the start of any ticked line writes nothing
   (Keep was seen on an empty one); showing checkboxes on one empty line
   gives one empty item; the context row's shape
   (`ChecklistItem.context`); `rank.rs` lives in this crate.
4. **Defaults taken in execution, open to veto:**
   - a drag's gap counts rows of the unchecked view, every unticked line
     one row;
   - a nested drop at the top lands right before the first row; a flat
     drop below a nested row lands after that row's whole family, ticked
     members included;
   - "add item" ranks after the family of the last unticked line, so its
     ticked children keep their parent;
   - a return at the end of a flat item that has nested lines gives a
     flat item that takes those nested lines (the plan's rule, read
     literally; what Keep does was not checked);
   - on an empty body a return writes two lines (the first line's `\n`,
     then the return), and typing with checkboxes shown gives that first
     line a rank;
   - the hide leaves the longest run already in order in place and cuts
     and reinserts the rest; showing checkboxes re-ranks tied lines too;
   - a context row's run is consecutive rows of the checked section
     under one parent;
   - `Checklist::of` reads ranks whatever the register (it is the
     checkbox view); every editor rule reads the text order while
     checkboxes are hidden.
5. **New accepted anomaly, not put to you:** two devices typing into the
   same empty body get a line each, since each writes its own `\n`.
6. **Open, not this round:** a forward delete that follows the checklist
   view (with checkboxes shown, Delete at the end of an unticked row
   joins the next line in text, even one shown elsewhere); a whole line
   selected from its start and deleted hands its tick and heading to the
   next line.
7. **For F098:** a checkpoint that keeps history back to the horizon;
   `export_checkpoint()` cuts at the frontier, so a device opened from
   it refuses an older delta as `BehindCheckpoint`.
8. **The Flutter pages' blockquotes** point at the core page, and
   `editor-screen.md`'s still says it "is to be" the specification; left
   as the plan said.
