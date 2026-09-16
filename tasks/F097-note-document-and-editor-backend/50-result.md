# Result — F097: give the core the note document and its editor

## Commit

Proposed, not made:

```text
feat(editor): make a note one text the core edits, merges and undoes

A note's body is one Loro text; a line's heading, tick and indent are a
mark on its newline naming that newline, since a bare mark takes in a
newline typed beside it concurrently and a map by character id loses a
line's attributes on undo. Every edit Keep's editor makes is an
operation over it: markers after leading spaces, a tick that moves
nothing, a drag that cuts and reinserts, a join that keeps the first
line's attributes. Typing is grouped into undo steps, and two devices
converge on the maintainer's Keep experiment, keeping what was typed
into a line joined away. The checkpoint is 1.23 times the body, a
keystroke 103 bytes.

Closes F097
```

## Summary

A new crate, `core/crates/keepclone-document`, holds a note as a CRDT
document of ADR-0039's revised model: one body text with per-line
attributes, a one-line title, registers, and two add-wins sets. Every
operation of Keep's editor is a function over a `Document` trait, a
`Session` holds what only lives while a note is open (the pending mark
toggle, the armed automatic edit, the typing step, anchors), and
`LoroDocument` (Loro 1.16.0) is the one implementation. The crate
exports and imports the deltas and checkpoints F098 will carry; nothing
reaches it yet.

Where to look first:

```yaml
the carrier:   src/loro/body.rs — a line attribute is a mark over its
               \n whose value names that \n; the plan's default (a bare
               mark) and its named fallback (a map by \n id) both failed
               a claim, see Follow-up
the rules:     src/editor/{text,lines,checklist}.rs
the grouping:  src/session.rs — typing steps over an injected Clock
the anomalies: core/doc/architecture/document.md, "Accepted anomalies"
```

## Changes

```yaml
core/crates/keepclone-document/:          new crate
  Cargo.toml:           loro "=1.16.0", thiserror
  src/model.rs:         Note, Line, Heading, Indent, LineAttribute, marks,
                        RichText, Checklist (the view), Anchor, registers
  src/document.rs:      trait Document; DocumentError (BehindCheckpoint
                        among them), ImportOutcome {applied, pending}
  src/editor.rs, editor/{text,lines,checklist}.rs:
                        every operation of the plan's table, one commit
                        each, a no-op writing nothing
  src/marker.rs:        markers after leading spaces, continuation,
                        renumbering
  src/session.rs:       Session<D>, Clock, TYPING_STEP_MILLISECONDS
  src/loro/{document,body,sets,tags}.rs:
                        LoroDocument, the body and its line marks, the
                        observed-remove sets, set tags
  tests/:               operations 67, session 16, document 14,
                        convergence 22, sync_surface 10, undo 20;
                        support/ builds notes and device pairs
  examples/state_size.rs: ADR-0039's size gate (D9)
core/Cargo.lock:        the loro tree
core/CLAUDE.md:         the crate in the layout
core/doc/architecture.md:          the crate in the diagram, the page's
                                   index row, the traps sentence
core/doc/architecture/document.md: new: the specification (below)
core/doc/slices/README.md, core/doc/slices/document/:
                                   the sixth slice and its file list
doc/adr/0039-a-note-is-a-crdt-document-of-our-own.md:
                        built: partial, built_note, r10 on the one-text
                        numbers, a Revisions entry naming the carrier
doc/adr/0039-…/state-size.md:      the one-text measurement and verdict
doc/adr/README.md:      the 0039 row, partly built
doc/adr/0007-checklists-are-a-view.md: a sentence in its Revisions on
                        what replaced the block model it named
doc/architecture/versioning.md:    generation 1 is the CRDT note (D3)
doc/toolbox.md:         the state_size row
frontend/doc/architecture/{editor,editor-screen}.md:
                        a successor blockquote each, nothing else
```

## Tests

The Definition of done, run from the worktree root after the last edit,
judged against the Phase C baseline in `40-log.md`:

```text
cd core && cargo fmt --check                          pass, exit 0
cd core && cargo clippy --all-targets -- -D warnings  pass, clean
cd core && cargo test -p keepclone-document           pass, 149 passed:
                                                      convergence 22,
                                                      document 14,
                                                      operations 67,
                                                      session 16,
                                                      sync_surface 10,
                                                      undo 20
cd core && cargo build --target wasm32-unknown-unknown
  -p keepclone-document                               pass, builds
cd core && cargo run -p keepclone-document --release
  --example state_size                                pass, "gate: pass":
                                                      checkpoint 25,001
                                                      (1.22x), keystroke
                                                      103, tick 146,
                                                      snapshot 59,334
cairn arch check                                      pass, exit 0: F096's
                                                      4 notices, nothing
                                                      from this crate
                                                      (baseline: exit 2,
                                                      document.md bound
                                                      loro/blocks.rs)
cairn adr check                                       pass, no findings
roady task check                                      pass, no findings
grep BlockId|BlockKind|block_fields|MovableList|.mov( pass, nothing
cargo test -- --list | grep -c a_line_joined_away_…   pass, 1
grep -rl loro --include=Cargo.toml                    pass, only the
                                                      crate's manifest
grep loro:: outside src/loro/                         pass, nothing
grep "Measured on the block model" state-size.md      pass, nothing
grep "Superseded, and being rewritten" document.md    pass, nothing
                                                      (baseline: line 3)
grep "^built: partial" ADR-0039                       pass, line 7
grep core/doc/architecture/document.md editor pages   pass, one each
git diff --stat -- frontend/lib                       pass, empty
```

`cairn context` on `src/loro/body.rs` and `src/session.rs` lists the new
traps. Nothing was checked on a device: no shell reaches the crate.
Keep's behaviour was not re-checked in this task; the maintainer's
experiment is the named convergence test.

## Documentation

- **`core/doc/architecture/document.md`**, rewritten as the
  specification of the one-text document as built: the model, why one
  text, how it sits in Loro, the line-attribute carrier and why the bare
  mark and the id-keyed map failed, every operation and its rule
  (markers after leading spaces, the backspace after an automatic edit,
  the join and D15's cut, the checklist view, the drag), undo grouping,
  what two devices converge to, the accepted anomalies, the sync
  surface, and the D-items marked maintainer or prep. Its eleven
  `trap:` blocks: a mark's range takes concurrent edge inserts; undo
  re-inserts text under new ids; an undo's restoring mark spills at a
  seam; Map is LWW per key; expansion and timestamps are runtime-only;
  the change merge interval and `updated_at`; cursor positions are
  event indices; a received note opens blank; the undo merge interval
  folds an automatic edit; an undo group ends on an import and cannot
  open twice; a checkpoint refuses older deltas. The first pass's
  multi-move trap is gone with the movable list; `one-text.md` keeps
  its evidence.
- **Left alone:** `one-text.md` and the design notes (Boundaries);
  ADR-0039's model yaml, its "The body is one text" paragraph and r5,
  which still describe a bare mark and name the map fallback (the
  Revisions entry states the departure); the Flutter pages beyond their
  blockquotes; ADR-0038.

## Follow-up

For the maintainer, plainly:

1. **The carrier was not the plan's.** A bare mark on the `\n` failed
   under concurrency (a return typed beside a tick came out ticked on
   both); the named fallback, a map from the `\n`'s id, loses a line's
   attributes on every undo of a join, deletion or drag, because Loro's
   undo re-inserts text under new ids. Built instead: the mark stays,
   and its value names its own `\n`. Taken without you; veto it, or
   ask for the map plus an undo-side re-keying (not started).
   ADR-0039's "A line's attributes sit on its newline" paragraph and r5
   now state this carrier.
2. **Accepted anomalies, all converging:** the same line dragged on two
   offline devices comes out twice; an edit concurrent to a drag stays
   at the old place (the start of the next line), and so does one
   concurrent to a D15 cut; a tick of the upper line is lost when the
   line below is joined onto it concurrently; a return typed at the
   seam of a concurrently undone join may read defaults for keys the
   undo re-wrote, differently by peer order. The tick loss and the
   seam case were not put to you before.
3. **Product defaults taken in preparation, open to veto:** D11 (a
   family drags with its checked members; a lone line takes the level
   below its landing place), D12 (one empty unchecked line is a
   checklist with no items; `+ List item` there writes nothing), D14
   (a caret crosses an import as an anchor), D15 (backspace at a flat
   item joins the item above in its own section, as a non-character
   cut across the other section).
4. **Unverified on Keep:** that a continued list line takes the leading
   spaces, and that a list ended by return keeps them. Also a
   literal-reading choice: deleting a whole line selected from its
   start gives the next line its tick and heading.
5. **ADR-0038's diagram** still names ProseMirror as the DOM shell's
   input and a "block editor" on Flutter, which ADR-0039's one text
   and r12 (one native editable) no longer match.
6. **For F098:** a checkpoint that keeps history back to the horizon;
   `export_checkpoint()` cuts at the frontier, so a device opened from
   it refuses an older delta as `BehindCheckpoint`.
7. **The Flutter pages' blockquotes** point at the core page, and
   `editor-screen.md`'s still says it "is to be" the specification;
   left as the plan said.
8. **No forward delete that follows the checklist view.** Found in the
   playground: with checkboxes shown, Delete at the end of an unchecked
   row joins the next line in text order, even when that line renders
   in the checked section. The crate has the view-aware backspace (D15)
   and not its forward counterpart; it belongs with F099's input
   mapping or a small task of its own.
