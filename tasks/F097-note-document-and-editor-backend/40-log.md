# Log

## Baseline (branch `feat/F097-note-document` off `main` a3dd8fc)

The gate lines ran right after the branch was cut and before the first
edit. The run then stopped on an API usage limit, after `Cargo.toml`,
`model.rs` and `document.rs` of the new crate were written and before
this file existed. So the file was written after those three files, but
the output below comes from the run before any of them.

```text
cd core && cargo fmt --check                          exit 0
cd core && cargo clippy --all-targets -- -D warnings  exit 0, clean
cd core && cargo test -p keepclone-document           exit 101: "package ID
                                                      specification did not
                                                      match" (no crate yet)
cairn arch check      exit 0; 4 notices "may_depend_on …: no import goes
                      through any of its via" on application,
                      bindings-flutter, bindings-wasm, as F096 recorded
                      (no .rs import is read, R4)
cairn adr check       no findings
roady task check      no findings
grep loro Cargo.toml  nothing
grep loro *.rs        nothing
```

The Phase C lines (state_size example, ADR-0039 fields, the pages, the
slice directory) name files that do not exist yet. They were not run.

## Plan fact corrections (verifying F096's layout)

F096's layout is the one the plan names: `core/Cargo.toml`,
`rust-toolchain.toml` 1.98.1 with wasm32, the three crates, the two
bindings, `core/doc/architecture.md` with `architecture/` and `slices/`,
`core/CLAUDE.md` and the toolbox rows all exist under those names. Only
facts, not the plan's shape, differed:

- **The workspace has no members list to edit.** `members = ["crates/*",
  "bindings/*"]` is a glob, so the new directory joins by existing.
  `core/Cargo.toml` changes only if Phase C wants a
  `[workspace.dependencies]` entry; loro is pinned in the crate's own
  manifest, the one place the boundary allows it.
- **The toolbox's wasm row compiles the binding, not a crate.** It reads
  `cd core && cargo build --target wasm32-unknown-unknown -p
  keepclone-wasm`. Step 2's claim runs the same line with `-p
  keepclone-document`, as the Definition of done already says.
- **`cargo test -p <crate>` is spelled in the row** only as `-p
  keepclone-crypto`. The done gate's `-p keepclone-document` follows the
  same row.
- **Loro 1.16.0 is the newest release** on crates.io (checked today), so
  D1's "1.16.x pinned exactly" is `loro = "=1.16.0"`.
- **`cairn arch check` is not silent at the baseline.** It has four
  notices and no findings, exit 0. Step 1 says "clean", and it is clean
  in that sense.

## Plan correction: the block order holds ids, not the block maps

The Strategy put each block's Map *inside* the MovableList. This is a
fact about Loro 1.16.0 that the plan did not know: **one undo step that
holds two or more moves of container items in a movable list comes back
wrong.** Found when `set_checked`'s undo test lost a block: after the
tick moved `a` and `a1` past `b`, undo returned `[a, a1, b]` with `done`
gone. A probe (since removed) fuzzed random commits of two to four
`mov`s over six items, 2,000 trials in each mode:

```text
maps in the list, one commit, one undo           432 wrong, 149 panics
maps, one commit per move inside group_start/end 432 wrong, 149 panics
maps, one commit per move, undone move by move     0 wrong,   0 panics
plain values in the list, one commit, one undo     0 wrong,   0 panics
panic site: loro-internal-1.16.0/src/handler/movable_list_apply_delta.rs:117
```

A tick of a family and a family drag are several moves in one undo step,
and the Boundaries fix that shape. So the encoding changed, not the
operation:

```yaml
blocks:        LoroMovableList of strings, the block ids in order
block_fields:  LoroMap, id -> LoroMap {kind, indent, checked, text}
block id:      a fresh "<lamport:010>.<peer>.<n>" token (src/loro/tags.rs),
               the same generator the sets' tags use (D2)
```

Two gains. The id is the project's own string, so R9 is moot. And the
id survives an undo that re-creates a deleted block, where Loro would
have minted a new container id; `the_cross_on_a_line_takes_its_nested_
run_with_it` asserts it. `one_undo_restores_the_note_after_a_drop_into_
any_gap` drags five blocks into every gap and undoes each drop. The Loro
undo bug was not reported upstream from here; the reason for the
encoding is written at the top of `src/loro/blocks.rs`. Plan corrected
in the Strategy and R9.

## Plan correction: the trait-boundary grep line could not pass

`grep -rl "loro" … | grep -v src/loro/` always matched
`src/lib.rs`, which has to declare `mod loro;`. The line's intent is
"no module but `src/loro/` uses the crate". Corrected to
`grep -rlE '(^|[^:[:alnum:]_])loro::'`. It finds a `use loro::…` (checked
on a probe file) and passes over `self::loro::LoroDocument`. Now it
returns nothing. Plan corrected in the Definition of done.

## Escalations

- **The encoding above departs from the Strategy's sentence.** The plan's
  default encoding cannot meet the plan's own Boundary ("one operation is
  one undo step") without losing blocks. Taken: the id-list encoding. The
  maintainer may prefer an alternative: a custom undo stack, or waiting
  on a Loro fix. Neither was started.

## Choices inside the plan's latitude

- **`set_change_merge_interval(0)`.** Loro merges a peer's consecutive
  changes within the interval (default 1000 s) into one change stamped
  with the *first* timestamp (`change.rs` `can_merge_right`). D8's
  `updated_at` would then lag by up to 1000 s. At 0 it only merges changes
  within the same second. More change headers may cost bytes; Phase B's
  D9 measurement runs with it on.
- **Family = the block and the nested run right after it in document
  order.** The Dart tree found a child that had sunk alone through ranks;
  without ranks (D6) such a child is not carried when its parent is later
  ticked or deleted.
- **Return on a ticked check item** puts the unticked tail right after it,
  inside the ticked run; nothing sinks or rises. Not specified by the
  pages; left for document.md to state.
- **Nesting under any flat block.** `indent` needs a flat, unticked block
  above; that block may be a paragraph. `repair_orphans` also flattens
  a nested non-list block.
- **Session methods carry the table's names;** `editor::*` are the same
  operations as free functions over `&mut D`. A shell drives the session.

## Handoff after Phase A

**Builds and passes** (`cd core && cargo fmt --check && cargo clippy
--all-targets -- -D warnings && cargo test`): fmt clean, clippy clean,
117 tests workspace-wide, 71 in `keepclone-document` (`tests/document.rs`
6, `tests/operations.rs` 55, `tests/session.rs` 10). `cargo build
--target wasm32-unknown-unknown -p keepclone-document` succeeds (step
2). The corrected boundary grep and the Cargo.toml grep hold. No
file outside `core/crates/keepclone-document/` and `core/Cargo.lock`
changed. Nothing staged.

**The surface Phase B builds on** (`src/lib.rs` re-exports all of it):

```yaml
Document (trait, src/document.rs):
  reads:   title, blocks, block(id), meta(key), labels, attachments,
           updated_at, note()
  writes:  insert_title, delete_title, set_meta, add_label, remove_label,
           add_attachment, remove_attachment, insert_block(at, &NewBlock)
           -> BlockId, delete_block, move_block(id, to_index), set_kind,
           set_indent, set_checked, insert_text, delete_text,
           set_mark(id, range, mark, on)       # no title mark exists
  commit:  commit()                            # one commit = one undo step
  undo:    undo, redo, can_undo, can_redo      # Loro UndoManager, local-only
  sync:    version() -> Vec<u8>                # oplog_vv().encode()
           export_delta(&since) -> Vec<u8>     # ExportMode::updates
           export_checkpoint() -> Vec<u8>      # shallow_snapshot(oplog_frontiers)
           import(&bytes) -> ImportOutcome {applied, pending}
           from_checkpoint(&bytes) -> Self     # fresh peer, nothing to undo
LoroDocument::new()                           # the one impl, random peer
Session<D> (src/session.rs): every table operation by name, plus
  backspace(block, caret), caret_moved(), mark_is_on(block, range, mark),
  is_showing_checkboxes, import(bytes), document(), into_document(), note()
editor::* (src/editor.rs + editor/): the same operations over &mut D,
  returning Edit {changed, automatic, created}
errors: DocumentError {UnknownBlock, RangeOutOfBounds, PositionOutOfBounds,
  NoSuchGap, MalformedVersion, MalformedBytes, Refused}
tests/support/mod.rs: session_with(&[plain/nested/ticked(..)]), ids, id,
  texts, shapes, shape, reopened, wrote_nothing(session, version)
```

**Step 5's claims with tests:** all eight bullets, plus one test per
Analysis-table row. Step 4: id across a checkpoint, the registers, every
model field through `note()`; the `\n` title claim is in operations.rs.
Step 6: all five claims, and the pending toggle's undo step. **Not yet
tested, Phase B's:** convergence of any kind, including the sets under
concurrency (R3) and D7; undo with a remote edit in between; redo after
the automatic-edit backspace (R5, accepted in session.rs's doc and
not asserted); every sync-surface claim, `pending` included; the D9 gate.

**Loro facts learned** (Cargo.lock: loro 1.16.0, loro-internal 1.16.0,
loro-common 1.16.0, loro-delta 1.13.0):

- **Marks.** `LoroDoc::config_text_style(StyleConfigMap)` with
  `StyleConfig { expand: ExpandType::After }` per key. Keys may not
  contain `:`, or it panics. The config is runtime-only, re-applied by
  `configure()` on every document, like `set_record_timestamp`.
  `unmark` stores a `null` value, so `to_delta` attributes are read as
  "on only when `Bool(true)`". Text indices, `mark` included, are Unicode
  scalar positions (`PosType::Unicode`). Typing at the end of a bold run
  comes out bold, and a mark forced off over the typed range in the same
  commit keeps the next keystroke plain (session tests).
- **Movable list.** `mov(from, to)`: `to` is the index after the move.
  The container-item undo bug is above. `get` returns `ValueOrContainer`.
- **Undo.** `UndoManager::new(&doc)` subscribes to local events for its
  bound peer. Its merge interval defaults to 0, so every commit is a step.
  `group_start/group_end` does not avoid the multi-move bug.
- **Changes.** `get_change(id)` gives `lamport` and `timestamp`
  (seconds). The newest timestamp over `oplog_frontiers()` is
  `updated_at`. `ImportStatus { success: VersionRange, pending:
  Option<VersionRange> }`.
- **Maps.** `for_each` hands `(key, ValueOrContainer)`; a deleted key is
  absent. The D2 set keys are `<id>/<tag>`, split with `rsplit_once('/')`,
  so an id may contain `/` (tested).

**Settled, not to be re-decided (R10):** D1–D10 as in `30-plan.md`, and
the two escalations above until the maintainer answers.

**Proposed commit (Phase A, not made):**

```text
feat(editor): give the core a note document and every edit keep makes

A note becomes a CRDT document of the project's own model (ADR-0039):
the operations of the two editor pages written once over a Document
trait, a session for the pending mark and the backspace that takes an
automatic edit back, and Loro 1.16.0 behind the trait. The block order
holds ids rather than the block maps, because Loro's undo loses or
panics on several container moves in one step.

Part of F097, phase A.
```

## Baseline for Phase B (Phase A's uncommitted tree)

```text
cd core && cargo fmt --check                          exit 0
cd core && cargo clippy --all-targets -- -D warnings  clean
cd core && cargo test                                 117 passed; document 71
                                                      (document 6, operations 55,
                                                      session 10)
cairn arch check      23 findings: 19 "no slice owns this path" on
                      core/crates/keepclone-document/** (the slice is
                      Phase C's) and F096's 4 notices. The command exits
                      2 with findings; Phase A's "exit 0" was read through
                      a pipe
```

## Orchestrator decisions applied (not the maintainer's)

Both came from the orchestrator running this phase, not from the
maintainer, who was not available.

1. **The numbered return is two undo steps.** The acceptance criteria
   bind the operations to the editor pages, and `editor-screen.md` says
   the backspace right after that return "empties the line without
   removing it". `split_block` on a numbered line now commits the split,
   then writes the marker and renumbers the run below as a second,
   automatic commit. The armed backspace undoes only that second commit:
   `1. milk|` return, backspace reads `1. milk`, `` (empty, same block
   id), `2. tea`. An ordinary undo takes the marker and its renumbering
   back together, as the page says, and a second undo rejoins the lines.
   This matches `* ` + space, which Phase A already made two commits.
   Phase A's `the_backspace_after_a_numbered_return_takes_the_whole_return_back`
   is replaced by `the_backspace_after_a_numbered_return_empties_the_line_and_keeps_it`;
   `return_in_a_numbered_line_continues_and_renumbers_in_one_undo_step`
   became `…_and_its_numbering_is_one_undo_step` with both undos
   asserted. Plan corrected: the Analysis table row, the paragraph under
   it, step 5's bullet, R5. Escalation 2 dropped from the list above.
2. **Phase A's block encoding stands**: ids in the movable list, fields
   in a map keyed by id. The convergence tests cover what it makes new
   (below).

## Plan correction: the re-add set scenario

Step 8's "a remove on one side and a re-add on the other" cannot be
driven: the other side still holds the member, so its add writes
nothing (`editor::add_label` refuses a no-op), and the remove wins. The
scenario that tests the claim (a re-add mints a tag the concurrent
remove never saw) is a remove *and* a re-add on one side against a
remove on the other. The first run failed on the literal reading; the
plan's bullet is corrected.

## Choices inside the plan's latitude (Phase B)

- **`DocumentError::BehindCheckpoint`.** A device opened from a
  checkpoint cannot import a delta written against a version before it:
  Loro refuses with `ImportUpdatesThatDependsOnOutdatedVersion` and
  applies nothing. Phase A mapped every import error to `MalformedBytes`,
  which would have told F098 "corrupt" where the answer is "behind the
  horizon, take the keep-both path" (ADR-0040). A variant, not a
  signature change, so R6's rule (keep the brief's signatures) holds.
- **`LoroDocument::export_snapshot()`**, inherent and not on the trait:
  D9 reports the full snapshot and nothing else reaches Loro's.
- **The state-size text is random letters.** A 24-word vocabulary, run
  first, gave checkpoint 0.92× and snapshot 1.98×; that flatters Loro's
  encoding. The recorded run uses 2-9 random lowercase letters.

## Dead ends (Phase B)

- **An undo loop over no-op steps.** Probing D7 showed an undo on the
  editing side returning `false` while `can_undo()` had been true. A
  loop in `LoroDocument::undo` to pass over such steps was written and
  then removed: the test written for it passed without it. Loro's
  `UndoManager` already skips steps that change nothing when a real step
  lies below them; `false` only comes back when none does, and that
  press clears the stack. `tests/undo.rs` holds both.
- **The example's first run failed** ("the note has no block"): the
  first session's initial block was committed before the device took its
  push baseline, so no delta carried it and the replaying session opened
  an empty note. The first session's baseline is now the empty version.

## Loro 1.16.0 facts learned in Phase B

- **Delete against a concurrent edit (D7).** `delete_block` deletes the
  id from the order list and the id's key from `block_fields`. An edit
  on the other device lands in the fields map or text container under
  that key, which the merged document no longer reaches: the block is
  gone on both, nothing renders it, re-importing the old delta or a
  later checkpoint reports `applied: false` and changes nothing.
  No orphan entry is left in `block_fields`, because no writer but the
  deleter touches the key itself.
- **Undo around a deleted block.** The editing side's steps that only
  touched the deleted block are no-ops: `can_undo()` stays true until a
  press, which returns `false` and clears them. A real step below them
  is undone by the same press. The deleting side's undo brings the block
  back with the same id and its pre-delete content, and the other
  device's concurrent edit stays lost, on both devices after sync.
- **Moves.** A move against a concurrent delete: gone. One block moved
  to two places at once: one place, the same on both. Concurrent
  reorders of a checklist: every block once, one order. Each element's
  move is decided separately by (lamport, peer). A family ticked on one
  side and dragged on the other stayed whole in the test, because both
  sides moved every member in sequence with consecutive lamports. A
  family can in principle split when `place_run` skips a member already
  in place on one side. Neither observed nor tested; a fact for
  document.md.
- **Import outcomes.** Bytes already held: `applied: false, pending:
  false`. A delta ahead of its predecessor: `pending: true, applied:
  false`, `version()` unchanged; the predecessor's import reports
  `applied` and both apply. An unchanged document's delta is 22 bytes
  and imports as nothing. Garbage: `MalformedBytes`, nothing applied.
- **Concurrent inserts at one position** order by peer id, so which of
  two appended phrases comes first differs from run to run. Tests assert
  presence and equality across devices, never the order.
- **Sizes vary slightly between runs**: peer ids are random and encode
  at different lengths, and changes carry timestamps. Checkpoint
  28,448-28,599 bytes and snapshot 62,773-62,922 over six runs.

## The measurement (D9)

```text
history: 25,450 characters typed, 5,076 backspaced, 30,633 operations,
         5 sessions (new note; delta stream; checkpoint; delta stream;
         checkpoint), 40 blocks, 4 check items ticked, unticked, dragged,
         a push every 20 operations

| measure                      | bytes   | × body | gate              |
| body, UTF-8 (40 blocks)      | 20,413  | 1.00   |                   |
| full snapshot                | 62,922  | 3.08   | not gated         |
| checkpoint                   | 28,599  | 1.40   | ≤ 4× body: pass   |
| delta stream (1,535 deltas)  | 180,253 | 8.83   | not gated         |
| one keystroke's delta        | 106     |        | ≤ 512: pass       |
| one tick's delta             | 121     |        | not gated         |
```

**Verdict: the gate passes.** Written to
`doc/adr/0039-a-note-is-a-crdt-document-of-our-own/state-size.md`;
toolbox row added under "Is the code still good?" before the first run.

## Escalations (Phase B)

- **R6 stands, now with a test.** `export_checkpoint()` is a shallow
  snapshot at the current frontier: a device opened from it refuses
  (`BehindCheckpoint`) any delta written against an older version, while
  a device with history merges the same delta
  (`a_device_opened_from_a_newer_checkpoint_refuses_a_delta_from_before_it`).
  F098 will need a checkpoint whose history reaches back to the horizon
  (`export_checkpoint_since(version)` or a frontier argument). Not added:
  the brief fixed the signature.

## Handoff after Phase B

**Passes** (`cd core && cargo fmt --check && cargo clippy --all-targets
-- -D warnings && cargo test`): fmt clean, clippy clean, 159 tests
workspace-wide, 113 in `keepclone-document`: convergence 22, document 6,
operations 55, session 10, sync_surface 10, undo 10. `cargo run -p
keepclone-document --release --example state_size` prints the table and
exits 0 (gate: pass). `cargo build --target wasm32-unknown-unknown -p
keepclone-document` succeeds. The trait-boundary greps return what the
Definition of done expects. `cairn arch check`: 27 findings, 23 of them
"no slice owns" the crate's files (Phase C's slice) and F096's 4
notices. Nothing staged, nothing committed.

**Changed in Phase B:**

```yaml
src/editor/blocks.rs:     the numbered return commits twice
src/editor.rs, session.rs: module docs say so
src/document.rs:          DocumentError::BehindCheckpoint; import's doc
src/loro/document.rs:     the import error mapping; export_snapshot()
tests/support/mod.rs:     Devices (phone, laptop, base), sync() checking
                          both devices and both arrival orders,
                          delta_since, block_texts
tests/convergence.rs:     new, 22
tests/undo.rs:            new, 10
tests/sync_surface.rs:    new, 10
tests/session.rs, operations.rs: the numbered-return tests above
examples/state_size.rs:   new
doc/toolbox.md:           the state_size row
doc/adr/0039-…/state-size.md: new
```

**For Phase C's `core/doc/architecture/document.md`:**

- **The encoding and why.** `blocks` is a `LoroMovableList` of id
  strings; `block_fields` a `LoroMap` from id to a `LoroMap {kind,
  indent, checked, text: LoroText}`. Maps in the list break Loro
  1.16.0's undo of a step with several moves (Phase A's fuzz above). It
  keeps concurrent reorders duplicate-free and an operation one undo
  step. A block id and a set tag are `<lamport:010>.<peer>.<n>`
  (`src/loro/tags.rs`). Root containers: `title`, `meta`, `labels`,
  `attachments`, `blocks`, `block_fields`. Configuration Loro does not
  serialise, re-applied on every open: marks `ExpandType::After`,
  `set_record_timestamp(true)`, `set_change_merge_interval(0)`.
- **The D-items as built.**
  - D1: `loro = "=1.16.0"` in the crate manifest only.
  - D2/D2a: one key `<id>/<tag>` per add, value `true` or the reference;
    remove deletes the keys present now; the newest tag's reference is
    read. Converges add-wins in all four scenarios, both sets. The
    `trap:` block belongs here: never one key per id.
  - D3: nothing in the crate; the versioning.md sentence is Phase C's.
  - D4: `* `/`- ` + space → `list_item`, two commits (typing, then the
    automatic conversion). `N. ` stays text; the return on it is two
    commits (split, then the automatic marker and renumbering). The armed
    backspace undoes the automatic commit only.
  - D5: `show_checkboxes`/`hide_checkboxes` as Phase A built them.
  - D6: a tick moves the family right after the last unticked block, an
    untick to the same place; no rank.
  - D7: a delete wins over a concurrent edit or move; nothing
    resurrects it but the deleting device's own undo, which restores the
    pre-delete block under the same id without the concurrent edit.
  - D8: `updated_at` is the newest frontier change's timestamp.
  - D9: passes, see `state-size.md`.
  - D10: `Note::plaintext()`.
- **Sync surface as built.** `version()` = encoded oplog version vector,
  unchanged by a pending import. `export_delta(since)` = updates since;
  `MalformedVersion` on bad bytes. `export_checkpoint()` = shallow
  snapshot at the oplog frontier, no history. `from_checkpoint` = a new
  peer, nothing to undo. `import` → `ImportOutcome {applied, pending}`,
  or `BehindCheckpoint` / `MalformedBytes` with nothing applied.
- **Undo as built.** Loro's `UndoManager`, local-only. A remote edit in
  between survives an undo and a redo, the tick's move included. Redo
  is cleared by any new operation. A session over imported or checkpoint
  bytes starts empty. The automatic-edit backspace is one undo step and
  leaves a redo that re-applies the automatic edit (R5: accepted, not
  dropped; document.md should say so). The no-op-step behaviour around a
  deleted block is above.
- **Still open for the maintainer:** escalation 1 (the encoding, now
  confirmed by the orchestrator, not the maintainer), R6, and the veto
  items D4-D7 and D9.

**Proposed commit (Phase B, not made):**

```text
test(editor): prove the note document converges, undoes locally and fits

Two devices editing one note now converge under every row of the design
note's table, the deleted and moved blocks the id-list encoding makes
new, and the add-wins sets; undo is local around remote edits; the sync
surface's bytes are tested, pending deltas included. A device opened
from a checkpoint now tells a delta behind it from corrupt bytes. A
numbered return is two undo steps, so the backspace after it empties
the line as Keep does. The state size passes ADR-0039's gate: the
checkpoint is 1.40 times the body, a keystroke 106 bytes.

Part of F097, phase B.
```

## Baseline for Phase C (Phases A and B uncommitted)

```text
cd core && cargo fmt --check                          exit 0
cd core && cargo clippy --all-targets -- -D warnings  clean
cd core && cargo test -p keepclone-document           113 passed
cargo run … --example state_size                      gate: pass
cargo build --target wasm32-unknown-unknown -p keepclone-document  ok
cairn arch check      exit 2: 23 "no slice owns" on the crate, 4 F096
                      notices
cairn adr check       no findings
roady task check      no findings
```

## Plan fact corrections (Phase C)

- **`grep -c "generation 2"` cannot read 0 on ADR-0026.** Line 183
  ("Dormant machinery. Until generation 2 exists, the ladder never
  fires.") predates this task. ADR-0026 is not edited (D3); the line's
  intent, that nobody reserved a generation 2, holds: versioning.md
  reads 0.
- **`core/doc/architecture.md` links its pages relatively**, so the
  index row alone does not match the done gate's repo-root grep. The
  "What is built" blockquote names the page by its repo path.
- **The brief named only `editor.md` for the blockquote**; the plan's
  Files to Modify and the done gate name `editor-screen.md` too. Both
  have one.
- **The state size moves more than state-size.md said.** Two Phase C
  runs gave checkpoints of 28,660 and 28,613 bytes, above Phase B's
  28,599; ratios unchanged at 1.40. The range sentence was widened.

## Found while writing the specification

- **A register is LWW by Loro's (lamport, peer), not by the (hlc,
  device) ADR-0039's model yaml names.** Every device resolves a
  concurrent write the same way, but a write made later by wall clock on
  a device that has seen less can lose. `document.md` says so; the yaml
  is not edited (Boundaries). Escalated below.

## Escalations (Phase C)

- The register order above: accept Loro's order and reword the yaml at
  the next revision of ADR-0039, or add an HLC to the registers.
- R6, D4–D7 and D9 as before; nothing in Phase C settled them.

## Sent back: the body becomes one text (maintainer, 2026-09-16)

**Status review → in-progress → backlog.** Review did not accept the
first pass, and not for its code: after trying the block model in an
editor playground, the maintainer changed the foundation. **A note's
body is one text with per-line attributes, not a list of blocks.** The
approach changed, so the task goes back to backlog to be re-prepared
rather than continued; `30-plan.md` and `10-description.md` are
rewritten for the new model, and `50-result.md` is removed because it
described a result that no longer stands (its text is in the store's
history at `chore(roadmap): review F097`). ADR-0039 is revised in place
the same day: r11-r16 added, r4 and r8 withdrawn, the block model moved
to its alternatives, `built` back to `none`.

What decided it, in the maintainer's words turned into claims:

- **Keep merges characters across lines.** On Keep, "line1\nline2\nline3";
  the phone offline makes it "Aliane1a\nBlixne2b\nClicne3c"; the web
  deletes line2's text and backspaces the empty line away; after sync
  Keep showed "Aliane1aBb\nClicne3c". One text CRDT keeps every
  character the phone typed and gives "Aliane1aBxb\nClicne3c"; the
  missing "x" is Keep or a transcription slip, flagged and not chased.
  **The block model lost all of line2's edits**, reproduced in the
  playground: this pass's D7 ("a block deleted while edited is gone,
  edit included") is exactly that loss, and it was accepted here on the
  argument that Keep merges nothing there. Keep does merge there; the
  argument was wrong.
- **One text is one native editable.** Selection, IME and spellcheck are
  the platform's on the web and in one Flutter text field; checklist
  mode is one field per line, as Keep's is.
- **The moves were the fragile part.** This pass's Phase A fuzz (432
  wrong orders, 149 panics in 2,000 trials) is the evidence. With a tick
  that moves nothing, only a manual drag moves, and a cut and reinsert
  serves it.

**The veto items were answered.** D4 confirmed, with markers recognised
after typed leading spaces (the playground ignored manual indentation;
Keep respects it). D5 vetoed: "show checkboxes" is a register, not
derived. D6 replaced: a tick keeps position, the checked section is a
view, no ranks. D7 becomes the join rule (the survivor keeps the first
line's attributes). D9 stands, with copying a note as the escape hatch
for one grown large. The register-order escalation is settled: Loro's
Lamport clock then peer id. R6 goes to F098 as settled context.
Undo is to group typing; the playground made every keystroke a step.

**What survives the rewrite** is listed in the new plan's Analysis: the
crate and its manifest, the sets, the registers, `Session`'s pending
toggle and armed automatic edit, the sync surface with `ImportOutcome`
and `BehindCheckpoint`, the state-size example and the test harness.
The "Loro facts learned" entries above stay true and are the next
executor's starting point; the block-encoding correction and the
family-split notes are history.
