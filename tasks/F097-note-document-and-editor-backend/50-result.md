# Result — F097: give the core the note document and its editor

## Commit

```text
feat(editor): give the core a note document and every edit keep makes

A note becomes a CRDT document of the project's own model (ADR-0039):
the operations of the two editor pages written once over a Document
trait, a session for the pending mark and the backspace that takes an
automatic edit back, and Loro 1.16.0 behind the trait. The block order
holds ids beside a map of fields, because Loro's undo loses or panics
on several container moves in one step; the sets are add-wins over
tagged keys, because Loro's map is last-writer-wins per key.

Two devices converge under every row of the design note's table, undo
stays local around remote edits, and a device opened from a checkpoint
tells a delta behind it from corrupt bytes. The state size passes the
gate: a checkpoint is 1.40 times the body, a keystroke 106 bytes.
core/doc/architecture/document.md is now the editor's specification.

Closes F097
```

## Summary

A new crate, `core/crates/keepclone-document`, holds a note as a Loro
document behind a `Document` trait, with the editing rules in `editor`
over the trait and a `Session` a shell drives. Nothing reaches it yet:
the facade, the sync (F098) and the shells (F099/F100) are next.

Where to look first:

- `src/loro/blocks.rs` and `src/loro/sets.rs`: the two encodings that
  depart from the obvious one, each for a Loro fact (the traps on
  `document.md`).
- `src/editor/blocks.rs` `split_block`: the numbered return as two
  commits (the orchestrator's decision, Phase B).
- `src/editor/checklist.rs`: the sink without ranks (D6) and the drag.
- `core/doc/architecture/document.md`: the specification, as built.

## Changes

```yaml
core/crates/keepclone-document/:
  Cargo.toml:           loro =1.16.0 and thiserror
  src/model.rs:         the note as plain values; plaintext, is_empty
  src/document.rs:      the trait; DocumentError (BehindCheckpoint
                        among it), ImportOutcome
  src/editor.rs, editor/{blocks,checklist,text}.rs:
                        every operation, one commit each, no-op writes
                        nothing, orphan repair
  src/marker.rs:        "* " / "- " recognition, numbered arithmetic
  src/session.rs:       pending toggle, armed automatic edit, backspace
  src/loro/{mod,document,blocks,sets,tags}.rs:
                        LoroDocument; the id-list block order, the
                        tagged-key sets, the runtime configuration
  tests/:               operations 55, convergence 22, session 10,
                        undo 10, sync_surface 10, document 6
  examples/state_size.rs: the D9 history and table
core/Cargo.lock:        loro 1.16.0 and its tree
core/CLAUDE.md:         the crate in the layout block
core/doc/architecture/document.md:  new; the specification, five traps
core/doc/architecture.md:  what is built, the diagram, the index row,
                        where the traps are
core/doc/slices/document/{meta.yml,document.md}:  new slice, owns the
                        crate, may_depend_on []
core/doc/slices/README.md:  the row, six slices, the edge
doc/adr/0039-…md:       built partial + built_note, r10 with evidence,
                        revised, Revisions, binds and detail
doc/adr/0039-…/state-size.md:  new; the measurement and verdict
doc/adr/README.md:      the 0039 row, partly built
doc/architecture/versioning.md:  D3's sentence
doc/toolbox.md:         the state_size row
frontend/doc/architecture/editor.md, editor-screen.md:  a successor
                        blockquote under the title; nothing else
```

## Tests

The done gate, run at the end of Phase C, against the log's baselines:

```text
cd core && cargo fmt --check                          exit 0, clean
cd core && cargo clippy --all-targets -- -D warnings  exit 0, clean
cd core && cargo test -p keepclone-document           113 passed, 0 failed
cd core && cargo run -p keepclone-document --release \
    --example state_size                              table printed,
                                                      checkpoint 1.40x,
                                                      keystroke 106 B,
                                                      gate: pass
cairn arch check      exit 0; 4 notices "may_depend_on …: no import
                      goes through any of its via" on application,
                      bindings-flutter, bindings-wasm: F096's, at the
                      baseline (R4); no finding from this task
cairn adr check       no findings
roady task check      no findings
grep loro Cargo.toml  core/crates/keepclone-document/Cargo.toml only
grep loro:: *.rs      nothing outside src/loro/, tests, examples
grep loro editor.rs session.rs model.rs     nothing
test -s state-size.md                       exit 0
grep built: partial / id: r10 / crate path  lines 7, 79, 129
grep document.md in editor.md, editor-screen.md, core/doc/architecture.md
                                            one line each
grep -c "generation 2"  versioning.md 0; ADR-0026 1, pre-existing line
                        183, not this task's (log, Phase C)
grep CRDT versioning.md                     one line (17)
ls slices/document/meta.yml, document.md    both present
cargo build --target wasm32-unknown-unknown -p keepclone-document  ok
```

Nothing was checked on a device or in a browser: no shell renders the
document yet.

## Documentation

- **Written:** `core/doc/architecture/document.md`, the slice page, the
  ADR-0039 revision and `state-size.md`, the versioning sentence, the
  index rows and the two blockquotes.
- **Traps recorded on `document.md`:** several container moves in one
  Loro undo step; Loro's Map LWW per key; mark expansion and timestamps
  not serialised; the change merge interval and `updated_at`; a
  checkpoint refusing older deltas.
- **Left alone on purpose:** every word of `editor.md` and
  `editor-screen.md` below the blockquote (the Flutter tree still runs
  AppFlowy); ADR-0039's model yaml and rationale claims r1–r9;
  ADR-0026; the design notes.

## Follow-up

- **R6, for F098: a checkpoint has to reach back to the horizon.**
  `export_checkpoint()` cuts history at the current frontier, so a
  device opened from it refuses (`BehindCheckpoint`) any delta written
  against an older version. ADR-0040's ninety-day horizon needs a
  checkpoint cut at a given version (`export_checkpoint_since(version)`
  or a frontier argument). Not added: the brief fixed the signature.
- **Product defaults the maintainer has not confirmed:** D4 (`* `/`- `
  make a list item, `1. ` stays text), D5 (checkbox mode derived; a
  heading loses its level under it; Keep's behaviour unverified), D6
  (sink to the head of the ticked run, no rank), plus D7 (a delete wins
  over a concurrent edit) and D9 (the gate's bound).
- **A child that sank alone is not carried with its parent.** Without
  ranks a family is read from note order, so a nested item ticked on
  its own is left behind when its parent is later ticked or deleted.
- **A family can in principle split under a concurrent move**, since
  Loro decides each block's move separately and `place_run` skips a
  member already in place. Not observed, not tested.
- **Registers are LWW by Loro's (lamport, peer), not by the (hlc,
  device) ADR-0039's yaml names.** Accept and reword at the record's
  next revision, or give the registers an HLC. Escalated.
- **The block encoding departs from the plan's Strategy** (ids in the
  list, fields in a map), confirmed by the orchestrator in Phase B, not
  by the maintainer. The Loro undo bug was not reported upstream.
- **The automatic-edit backspace leaves a redo** that re-applies the
  edit (R5, accepted and documented, not dropped).
- **`cairn arch check` reads no `.rs` import** (R4): the `loro`
  boundary and `may_depend_on: []` are held by the grep lines and by
  Cargo, not by the registry.
- **Search** gets `plaintext()` only (D10); an index is F099's or a
  task of its own.
