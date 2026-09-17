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

## Second pass, Phase A: baseline (the first pass's uncommitted tree)

```text
cd core && cargo fmt --check                          exit 0
cd core && cargo clippy --all-targets -- -D warnings  exit 0, clean
cd core && cargo test -p keepclone-document           113 passed (convergence 22,
                                                      document 6, operations 55,
                                                      session 10, sync_surface 10,
                                                      undo 10)
cargo build --target wasm32-unknown-unknown -p keepclone-document   ok
cairn arch check      exit 0, 4 notices (F096's), no finding
cairn adr check       no findings
roady task check      no findings
grep BlockId|BlockKind|block_fields|MovableList|.mov(   154 lines (expected)
grep loro Cargo.toml  only the crate's manifest
grep loro:: outside src/loro/   nothing
```

The Phase C lines (state_size's gate, the ADR fields, the pages) are
not Phase A's and were not judged.

## Step 3: a newline mark does not hold under concurrency

Probed on Loro 1.16.0 with the keys `heading`, `checked`, `indent`
configured `ExpandType::None`, from `"ab\ncd\n"` with `heading` marked
on the first `\n`, peers fixed at 1 and 2 in both orders:

```text
claim                                              result
typed beside the \n, on the marking device         holds (never inherits)
typed beside the \n, received after the mark       holds
typed beside the \n CONCURRENTLY with the mark     FAILS, by peer order:
  b inserts "new\n" at the start of line 2          a=2,b=1: "\nnew\n" all
                                                   carry heading 1, so the
                                                   new line is a heading
  b inserts "Q" at the start of line 2              a=2,b=1: "\nQ" marked
  b inserts "P" at the end of line 1                a=1,b=2: "P\n" marked
checkpoint round trip (shallow, unconfigured peer) holds
deleting the \n                                    holds (the mark covers
                                                   only stray characters)
two concurrent writes of one key on one line       converge (Lamport, peer)
```

**Claim 1 fails**: a mark's anchors sit beside the `\n` as elements of
the sequence, and a concurrent insert at either boundary interleaves
with them by peer id. A return typed at the start of the next line while
the other device ticks the line above makes the new line ticked on both.

**The named fallback was probed too, and it breaks undo.** A root map
from the `\n`'s character id to the attributes needs that id to be
stable, and it is not across an undo: deleting a `\n` and undoing it
re-inserts a `\n` with a new id (`2@peer` became `9@peer`), so every
join, line deletion and drag would lose the line's attributes on undo.
A mark, by contrast, comes back with the text: Loro's undo restored
`heading` on the re-inserted `\n`, on this device and on a peer that
imported the undo. The fallback's description ("the same model, the
join rule and the checkpoint round trip") did not claim undo, which the
acceptance criteria require.

**Taken: the mark stays the carrier, and its value names its `\n`.** A
line attribute is a mark over exactly the `\n`, `ExpandType::None`, whose
value is `{value, line: "<counter>@<peer>"}`, the id of the `\n` it was
written on. Reading takes, per key, each maximal run of characters that
carry one identical value:

```yaml
a run holding one \n:     that \n takes the value (an undo-restored \n,
                          whose id changed, is this case)
a run holding several:    only the \n whose id the value names takes it;
                          the rest read the default
characters other than \n: never read for a line attribute
```

A default is written as a value too (`0`, `false`), never as an unmark,
so a stray range reads as its own `\n`'s. The one case this misreads is
two anomalies at once (a concurrently-inserted `\n` inside a mark whose
own `\n` was later deleted, or restored by undo while disturbed); it is
accepted and goes into document.md in Phase C. Plan corrected: the
fallback paragraph in "What Loro 1.16.0 offers here" and R1.

**Escalation (maintainer unavailable):** this departs from the plan's
named fallback, which the brief also named. The fallback was not built
because the probe shows it loses attributes on undo; the maintainer may
veto the identity-carrying mark in favour of the map plus an undo-side
re-keying, which was not started.

## Choices inside the plan's latitude (second pass, Phase A)

- **A new note writes its `\n`; a received one starts blank.**
  `LoroDocument::new()` commits the body's final `\n` before the undo
  stack exists. `LoroDocument::blank()` writes nothing, and is what
  `from_checkpoint` and a device receiving deltas open: importing into
  `new()` would give the body two final `\n`s from two peers. A body
  write on a blank document adds the `\n` first (`writable_body`).
- **`LoroDocument::set_peer(u64)`**, inherent: the step-3 claims and the
  convergence harness run both orders of a peer-id tie deterministically.
  It restarts the undo stack, which is bound to the peer.
- **The trait gained `begin_undo_group`/`end_undo_group`** over Loro's
  `group_start`/`group_end`, and `anchor`/`resolve` over its cursor
  (D14). `insert_text`, `delete_text`, `set_mark` and
  `set_line_attribute(line, LineAttribute)` are the body primitives.
- **The typing step (D13) is the session's, with a `Clock` injected**
  (`Session::new(document, Box<dyn Clock>)`; no default clock, since
  `std::time` panics on wasm32-unknown-unknown). Character edits
  (`insert_text`, `delete_text`, a backspace that deletes a character)
  open or extend a group; every other operation, `caret_moved`, undo and
  redo end it; the editor ends it before an automatic commit. An import
  ends it when the lines read differently afterwards, which is how the
  session tracks Loro ending the group on a conflicting import.
- **A default line attribute is written as a value, never an unmark**
  (`body.rs`), and `give_attributes` writes only attributes that differ.
- **Return and a pasted `\n`** reset the tail's heading, tick and indent
  (the table: "starts with none"), in checklist mode too, so a return on
  a nested item gives a flat one.
- **`delete_text` across lines keeps the first line's attributes**,
  including a whole-line selection deleted from its start, so selecting
  and deleting a checked line gives the next line its tick. Literal
  reading of the table's "a deleted `\n` joins as below"; for Phase C to
  state, or to change if the maintainer reads it otherwise.
- **Markers:** `• `, `* `, `- ` and `N. ` are recognised after spaces
  (not tabs). Return continues only when the caret is at or past the
  marker's end; the line-of-only-a-marker rule applies wherever the
  caret is. The return commit carries the leading spaces, the automatic
  commit only the marker and the renumbering, which stops at the first
  line not numbered at the same indentation.
- **D15 for checked lines too:** backspace at the start of a flat line
  joins the line above it in its own section, checked or unchecked; a
  nested line, checked or not, outdents.
- **The drag's gap position** is right after the upper unit: its family
  for a family drag, the line itself for a lone line. A lone flat line
  dropped between a flat line and that line's checked nested member
  becomes the member's parent (R4); left for document.md.
- **`indent`** needs the nearest flat line above in text order to be
  unchecked, and the line to head no nested run. `set_checked`,
  `indent`, `outdent` and `drag` write nothing while checkboxes are
  hidden; `delete_line` works either way.
- **`append_item` on an empty checklist (D12) writes nothing** and hands
  back caret 0: that one empty line is the item the shell types into.
  Otherwise any second empty line would read as two items.

## Handoff after Phase A

**Builds and passes** (`cd core && cargo fmt --check && cargo clippy
--all-targets -- -D warnings && cargo test -p keepclone-document`): fmt
clean, clippy clean, **127 tests** in `keepclone-document`:
operations 67, session 16, document 14, convergence 13, sync_surface 10,
undo 7. `cargo build --target wasm32-unknown-unknown -p
keepclone-document` succeeds. The block grep returns nothing; loro is
named only in the crate's manifest and `src/loro/`. `git diff --stat --
frontend/lib` is empty. Nothing staged.

**Step 3: newline marks failed claim 1; the named map fallback was not
taken** (see "Step 3" above, escalated). Built: a mark over the `\n`,
`ExpandType::None`, value `{value, line: <counter>@<peer>}`, read by the
one-`\n`-per-run rule. `tests/document.rs` holds every claim, the
concurrent one in both peer orders, and the undo that rules the map out;
removing the id check fails
`text_typed_beside_a_newline_while_it_is_marked_elsewhere_stays_plain`.

**The public surface** (`src/lib.rs` re-exports it):

```yaml
Document (trait):
  reads:   title, lines() -> Vec<Line>, meta, labels, attachments,
           updated_at, note()
  writes:  insert_title, delete_title, set_meta, add/remove_label,
           add/remove_attachment, insert_text(at, text),
           delete_text(range), set_mark(range, mark, on),
           set_line_attribute(line, LineAttribute)
  anchors: anchor(at) -> Anchor, resolve(&Anchor) -> usize
  undo:    commit, begin_undo_group, end_undo_group, undo, redo,
           can_undo, can_redo
  sync:    version, export_delta, export_checkpoint, from_checkpoint,
           import -> ImportOutcome {applied, pending}   # unchanged
LoroDocument: new() (body "\n"), blank(), set_peer(u64), export_snapshot()
model: Note {title, meta, labels, attachments, lines, updated_at},
       Line {text: RichText, heading, checked, indent}, Heading
       {None, One, Two}, Indent, LineAttribute, Mark, Marks, RichText,
       Span, Checklist {unchecked, checked: Vec<ChecklistItem {line,
       parent}>}, Anchor, MetaKey (+ ShowCheckboxes), MetaValue,
       AttachmentRef
editor::* over &mut D -> Edit {changed, automatic, caret}:
  insert_text(at, text, pending), delete_text, split_line(at),
  join_with_previous(line), toggle_mark, clear_marks, set_heading,
  show_checkboxes, hide_checkboxes(delete_checked), set_checked,
  uncheck_all, delete_checked_items, append_item, indent, outdent,
  drag(line, gap), delete_line, title_insert, title_delete, set_meta,
  labels and attachments
Session<D>: the same by name, plus backspace(caret), caret_moved,
  mark_is_on, checklist, shows_checkboxes, anchor, resolve, import,
  undo/redo; Clock, TYPING_STEP_MILLISECONDS = 1000
errors: DocumentError {RangeOutOfBounds, NoSuchLine, NoSuchGap,
  MalformedAnchor, MalformedVersion, MalformedBytes, BehindCheckpoint,
  Refused}
tests/support: Line builders (plain, heading, checked, nested,
  nested_checked), session_with, checklist_with, session_over ->
  (session, ManualClock), shapes/shape, texts, wrote_nothing, Devices
  (phone peer 1, laptop 2; devices_over(doc, phone_peer) for the other
  order) with sync() checking both arrival orders
```

**Kept tests that still pass, re-addressed to lines:** all ten of
`sync_surface.rs` (BehindCheckpoint included); the nine set tests and
the four text rows of `convergence.rs` (pin while typing, lines added
against an edit, the same line typed on both, the watching device);
from `undo.rs`: remote insertion kept, remote edits never undone, redo
only after undo, redo around a remote edit, a session over the same
bytes, the automatic-edit backspace and its redo; the registers, labels,
attachments and model-rendering tests of `document.rs`.

**Removed, block-model only:** from `convergence.rs` the eight
deleted-block and move rows and the checklist reordered on both (9);
from `undo.rs` the tick-order undo, the two deleted-block undo tests and
the numbered-return backspace (4; `session.rs` now holds that claim).
`undo.rs` gained `an_undone_line_deletion_brings_back_its_attributes`.
Nothing is left red, and no Phase-B test is deferred as red.

**For Phase B:**

- Step 7's rows are not written: the maintainer's experiment
  (`a_line_joined_away_keeps_the_characters_typed_into_it_elsewhere`),
  tick, drag and join against a concurrent edit, the double drag. The
  `Devices` harness takes `devices_over(document, 2)` for the other peer
  order.
- Step 8: only two grouping tests exist (`session.rs`: a word inside the
  interval, a pause past it). Not yet asserted: a mark, tick or return
  between runs making three steps; a remote body edit ending the step
  (the session's lines comparison on import); undo around it. Typing in
  tests groups unless the clock moves or `caret_moved()` is called,
  which is why some tests call it.
- Step 10: `examples/state_size.rs` is ported to lines (checkboxes shown,
  every eighth line a heading, clock 150 ms a keystroke) so the crate
  compiles. A smoke run printed checkpoint 24,989 bytes (1.22x of
  20,413), keystroke 103, tick 146, snapshot 2.94x, gate pass; not
  written to `state-size.md`, whose history and verdict are Phase B's.
- `cairn arch check` now reports one more finding than the baseline:
  `core/doc/architecture/document.md:108` binds the removed
  `src/loro/blocks.rs` (the multi-move trap). The page is Phase C's.
- Loro facts learned here: a mark's anchors interleave with concurrent
  inserts by peer id (both sides of the range); undo restores marks on
  re-inserted text under new character ids; `get_cursor` and
  `get_cursor_pos` speak event indices, Unicode here only while loro's
  `wasm` feature is off, so both go through `convert_pos`; Loro rejects
  `group_start` while a group is open (`UndoGroupAlreadyStarted`), so
  `begin_undo_group` ends first.

**Settled, not to be re-decided (R6):** D1-D15 as in `30-plan.md`; the
step-3 carrier and the choices above until the maintainer answers.

**Proposed commit (Phase A, not made):**

```text
feat(editor): make a note's body one text with attributes per line

The body is one Loro text; a line's heading, tick and indent are a mark
on its newline naming that newline, since a bare mark takes text typed
beside it concurrently and a map by character id loses a line on undo.
Every edit Keep's editor makes is an operation over it: markers after
leading spaces, a tick that moves nothing, a drag that cuts and
reinserts, a join that keeps the first line's attributes, typing grouped
into undo steps, and anchors that survive an import. The block model,
its movable list and its ids are gone.

Part of F097, phase A of the second pass.
```

## Second pass, Phase B: baseline (Phase A's uncommitted tree)

```text
cd core && cargo fmt --check                          exit 0
cd core && cargo clippy --all-targets -- -D warnings  clean
cd core && cargo test -p keepclone-document           127 passed (convergence 13,
                                                      document 14, operations 67,
                                                      session 16, sync_surface 10,
                                                      undo 7)
cargo build --target wasm32-unknown-unknown -p keepclone-document   ok
cargo run … --example state_size    gate: pass (checkpoint 24,964 = 1.22x,
                                    keystroke 103, tick 145, snapshot 2.87x)
cairn arch check      exit 2: 5 findings, F096's 4 notices and
                      document.md:108 binding the removed loro/blocks.rs
                      (Phase C's page)
cairn adr check       no findings
roady task check      no findings
```

## Orchestrator decision (Phase B; not the maintainer's)

Phase A's carrier, a mark on the `\n` whose value names that `\n`'s id,
is accepted for now as a technical choice inside ADR-0039's model and
stays listed for the maintainer. The orchestrator made its acceptance
conditional on the case it worries about: Loro's undo restores a
deleted `\n` under a new id, so a restored mark naming the old id might
no longer apply. Phase B proves heading, checked and indent surviving
the undo of a join, of a multi-line deletion and of a drag; each undo
again after the other device imported the original change and then
the undo; and a redo after each. A failure changes the carrier, and
the concurrent-typing test from Phase A stays green.

## The carrier through undo: proven, unchanged

The orchestrator's cases are `tests/undo.rs`, each run on both peer
orders over a checklist whose five lines differ in heading, tick and
indent, through `undo_and_redo_restore_the_lines_on_both`: the phone
operates, the laptop imports, the phone undoes, the laptop imports the
undo, the phone redoes, the laptop imports the redo, and after every
step both devices read the whole note equal to before or after.

```text
an_undone_join_restores_both_lines_attributes_on_both_devices      pass
an_undone_deletion_across_lines_restores_every_lines_attributes    pass
an_undone_drag_restores_the_family_and_the_lines_around_it         pass
an_undone_drag_of_a_nested_line_restores_its_indent                pass
```

**No carrier change.** The tests do reach the new-id path: with the
one-`\n` case removed from `body.rs`'s reader (every run made to match
the named id), those four, `an_undone_line_deletion_brings_back_its_
attributes` and `document.rs`'s undone-join test fail; restored, all
pass. Phase A's concurrent-typing test stays green.

**Found beyond the asked cases: an undo's unmark spills onto a `\n`
typed concurrently at its boundary.** Loro undoes a mark written where
the key was absent by writing `null` over the range, and that range
interleaves with a concurrent insert at its edge like any mark. Probed
(`an_undone_join_restores_its_lines_against_a_return_typed_at_the_seam`):
the phone joins "rope" onto "pegs", the laptop imports it and types a
return and "s" at the seam, the phone undoes. Both orders converge and
restore "pegs" and "rope"; the laptop's new line reads, verbatim:

```text
phone peer 1: ("s", None, checked, flat)      # its heading 2 and indent
                                              # gone from the delta; read
                                              # as the undo's null (inferred)
phone peer 2: ("",  Two, checked, nested)     # what the laptop gave it
```

Writing defaults as values on every new `\n` would not help: a spilled
*value* hides the new `\n`'s own value the same way, since Loro's delta
shows one winner per key. It is the "two anomalies" case Phase A
accepted (a mark concurrent with an insert at its edge, the new `\n`
reading its default), now reached by an undo. The test asserts the two
lines the undo is about and not the new one. For document.md.

## Phase B: what the convergence rows showed (Loro 1.16.0)

Every row runs both peer orders, and `Devices::sync` both arrival
orders.

- **The maintainer's experiment passes as written:** "Aliane1aBxb" and
  "Clicne3c" on both devices, both orders. The phone's keystrokes are
  the nine inserts at 0/3/7, 9/12/16, 18/21/25; the web's are
  `delete_text(6..11)` and `backspace(6)`.
- **A drag against an edit:** the typed characters stay where the line
  was, which after the cut is the start of the next line: `eggs` dragged
  to the end while the laptop appends " x6" gives `milk`, ` x6tea`,
  `eggs` (H2 kept).
- **The same line dragged to two gaps offline** comes out twice (five
  lines, `milk` twice), both orders. Asserted: convergence and the other
  lines once each; the duplicate is not asserted (plan step 7).
- **A join against a tick of the joined line:** the survivor ends on the
  joined line's `\n`, the join writes the first line's attributes there
  only where they differ, so the concurrent tick stands: `milkeggs`, H1
  and checked. **Against a tick of the first line:** that `\n` is the one
  the join deletes, so the tick is lost on both.
- **A join against typing into both lines** keeps every character, the
  first line's heading.
- **Two attributes of one line from two devices** both stand; one
  attribute written twice resolves to one value.
- **A tick against typing at both ends of its line:** both kept, checked,
  nothing moved.

## Phase B: the undo grouping (D13), as tested

`tests/undo.rs`, the session's clock injected: typing, a backspace and
typing inside the interval are one step; a step ends a full interval
after its first edit (250 ms keystrokes: `abcd` then `ef`); a mark, a
tick or a return between two runs makes three steps; `* milk` is three
steps (`* `, the bullet, `milk`); the backspace after a bullet takes the
bullet and leaves the typing and the return as two further steps; a
remote body edit between keystrokes ends the step; a remote pin does
not; undoing a typing step leaves the characters the other device typed
inside it. All passed on the first run; no session change.

## Plan corrections (Phase B)

None to the plan's shape. `examples/state_size.rs` printed the constant
`LINES` in the table's body row; it now prints the note's line count
(40, the same).

## Escalations (Phase B)

- **The carrier (Phase A's step 3)** stays the maintainer's to veto; the
  undo cases the orchestrator named hold without change.
- **The undo-unmark spill above** is accepted as the known anomaly, not
  fixed: no fix inside Loro's one-winner-per-key delta was found.

## Handoff after Phase B

**Passes** (`cd core && cargo fmt --check && cargo clippy --all-targets
-- -D warnings && cargo test -p keepclone-document`): fmt clean, clippy
clean, **149 tests**: convergence 22, document 14, operations 67,
session 16, sync_surface 10, undo 20. The wasm build succeeds. The block
grep returns nothing, the experiment's name counts 1, loro is named
only in the crate's manifest and `src/loro/`, `frontend/lib` has no
diff. Nothing staged.

**The size (D9): pass.**

```text
body 20,413 (40 lines)   checkpoint 25,033  1.23x  (<= 4x: pass)
keystroke 103 (<= 512: pass)   tick 145   snapshot 59,001 2.89x
delta stream 184,313 (1,535 deltas) 9.03x
nine runs: checkpoint 24,935-25,368, snapshot 58,588-59,548, tick 144-146
```

Written to `doc/adr/0039-…/state-size.md`: table, history, verdict, a
paragraph against the block model's numbers; the "Measured on the block
model" blockquote is gone. ADR-0039's r10 still carries the block
model's numbers and is Phase C's (1.23x, 103 bytes).

**Changed in Phase B:** `tests/convergence.rs` (+9 rows),
`tests/undo.rs` (+13: grouping, the carrier through undo),
`examples/state_size.rs` (the line count), `state-size.md`. No `src/`
change.

**The carrier as finally built, and why** (for document.md): a line
attribute is a mark over exactly its `\n`, key `heading`/`checked`/
`indent`, `ExpandType::None`, value `{value, line: "<counter>@<peer>"}`
naming that `\n`. Read per key over maximal runs of one value: a run
holding one `\n` gives it the value, a run holding several gives it only
to the `\n` the value names. Defaults are written as values. Why: a bare
mark takes a `\n` typed concurrently at its edge (step 3, claim 1); a
map keyed by the `\n`'s id loses attributes on undo, since Loro's undo
re-inserts a `\n` under a new id and restores its marks with the old
value, which the one-`\n` rule still reads. Known anomaly: a mark (an
undo's `null` included) written concurrently with a `\n` inserted at its
edge makes that new `\n` read its default for that key.

**Every D-item as built:**

- D1 `loro = "=1.16.0"` in the crate manifest only.
- D2/D2a the sets as the first pass built them: key `<id>/<tag>` per
  add; converged in four scenarios each.
- D3 nothing in the crate; versioning.md's sentence stands.
- D4 markers are text after spaces (not tabs): `• `, `* `, `- `, `N. `.
  `* ` + space becomes `• ` as a second, automatic commit; a return
  continuing a marker commits the return with the leading spaces, then
  the marker and renumbering (same spaces, consecutive) as an automatic
  commit; the armed backspace undoes that commit; return on a line of
  only spaces and a marker deletes the marker, keeps the spaces, inserts
  no line. None of it while checkboxes show.
- D5 `show_checkboxes` register; hide clears every tick and indent (and
  optionally deletes checked lines) and the register in one commit.
- D6 a tick sets `checked` on the line and its nested run; nothing moves;
  `Checklist::of` is the view (unchecked, checked, each in text order, a
  nested checked item naming its parent).
- D7 a join (backspace, or a deletion across `\n`) keeps the first
  line's attributes; concurrency as above.
- D8 `updated_at` the newest frontier change's timestamp; merge
  interval 0.
- D9 passes, above.
- D10 `Note::plaintext()`.
- D11 drag: cut and reinsert of the family (checked members included) in
  one commit; a lone line takes the level of the unit below its gap; own
  gap writes nothing; duplicates under concurrent drags, an edit lands at
  the old place.
- D12 one empty line with checkboxes shown reads as no items;
  `append_item` there writes nothing and returns caret 0.
- D13 the session's typing group over `group_start/group_end`, injected
  `Clock`, `TYPING_STEP_MILLISECONDS = 1000` from the step's first edit;
  ended by any other operation, `caret_moved`, undo/redo, the editor
  before an automatic commit, and an import that changes the lines.
- D14 `anchor(at)`/`resolve` over Loro's cursor; tested across an import
  and on a deleted character.
- D15 with checkboxes, backspace at a flat line's start joins the line
  above in its own section (checked or unchecked); across lines of the
  other section it cuts the text onto that line; a nested line outdents.

**Loro traps that bind the document page** (Phase C's `trap:` blocks):

- Style expansion and `set_record_timestamp` are runtime-only; every
  opened document is configured (`configure()`).
- A mark's anchors interleave with inserts concurrent at its edge: the
  reason the value names its `\n`, and the anomaly above.
- Undo re-inserts deleted text under new ids and restores its marks; an
  undone mark over an absent key reads absent again and spills onto a
  concurrent insert at its edge (inferred from the probe, not the source).
- `unmark` stores `null`; read absent-or-null as default.
- `get_cursor`/`get_cursor_pos` speak event indices (Unicode only while
  loro's `wasm` feature is off): convert through `convert_pos`.
- `group_start` inside an open group errors; an import touching a
  grouped container ends the group.
- `set_merge_interval` measures from a step's first commit and folds
  whatever lands inside it, an automatic edit included: why the session
  groups.
- Loro's Map is LWW per key (the sets); the change merge interval and
  `updated_at`; a checkpoint refusing older deltas (`BehindCheckpoint`).
- Stale page: `core/doc/architecture/document.md:108` binds the removed
  `src/loro/blocks.rs`; the multi-move trap no longer applies to the
  crate and belongs to history (`one-text.md` keeps its evidence).

**Settled, not to be re-decided:** D1–D15 as in `30-plan.md`; the
carrier until the maintainer answers.

**Proposed commit (Phases A and B together, not made):**

```text
feat(editor): make a note's body one text with attributes per line

The body is one Loro text; a line's heading, tick and indent are a mark
on its newline naming that newline, since a bare mark takes text typed
beside it concurrently and a map by character id loses a line on undo.
Every edit Keep's editor makes is an operation over it, typing is
grouped into undo steps, and two devices converge on the maintainer's
Keep experiment, keeping the characters typed into a line joined away.
The checkpoint is 1.23 times the body, a keystroke 103 bytes.

Part of F097, phases A and B of the second pass.
```

## Second pass, Phase C: baseline (Phases A and B uncommitted)

```text
cd core && cargo fmt --check                          exit 0
cd core && cargo clippy --all-targets -- -D warnings  exit 0, clean
cd core && cargo test -p keepclone-document           149 passed (convergence 22,
                                                      document 14, operations 67,
                                                      session 16, sync_surface 10,
                                                      undo 20)
cargo build --target wasm32-unknown-unknown -p keepclone-document   ok
cargo run … --example state_size    gate: pass (checkpoint 25,004 = 1.22x,
                                    keystroke 103, tick 146, snapshot
                                    59,673 = 2.92x, stream 184,343)
cairn arch check      exit 2: 5 findings, F096's 4 notices and
                      document.md:108 binding the removed loro/blocks.rs
cairn adr check       no findings
roady task check      no findings
block grep            nothing
experiment name       1
loro in Cargo.toml    only the crate's manifest
loro:: outside loro/  nothing
"Measured on the block model"      nothing
"Superseded, and being rewritten"  document.md:3 (expected; Phase C's)
"^built: partial"                  nothing (expected; Phase C's)
document.md in editor pages        one each
git diff --stat -- frontend/lib    empty
```

## Phase C: what the pages record, and what they leave

- **document.md binds no removed file.** The multi-move trap went with
  the movable list; its evidence stays in ADR-0039's `one-text.md`. The
  page's traps now bind `loro/body.rs`, `loro/document.rs`,
  `loro/sets.rs`, `loro/tags.rs`, `editor.rs` and `session.rs`;
  `cairn arch check` is back to F096's four notices, exit 0.
- **Two traps not in Phase B's list were added**, both from this log:
  a received note opens `blank()`, never `new()` (two final `\n`s
  otherwise), and the undo-restoring mark spilling at a seam, filed as
  a trap because writing defaults onto new `\n`s looks like a fix and
  is not.
- **ADR-0039's prose still describes the bare mark and the map
  fallback** ("The body is one text", r5). The Boundaries allow only
  r10, `built`, `built_note` and a Revisions entry, so the departure is
  stated in the new Revisions entry and left for the maintainer.
- **state-size.md's range sentence widened**: this phase's two runs gave
  snapshots of 59,673 and 59,334 bytes, the first above Phase B's
  59,548; checkpoint 25,004 and 25,001, keystroke 103, tick 146, all
  inside. Verdict unchanged.
- **The ADR-0038 diagram** still names ProseMirror and a Flutter "block
  editor" (line 146). Not in this task's files; follow-up.
- **The Flutter pages' blockquotes** stay as Phase A of the first pass
  wrote them (plan: "stay as they are"); editor-screen.md's says the
  core page "is to be" the specification.

## Review of the second pass (maintainer, 2026-09-17)

**Status review → in-progress → backlog.** The maintainer reviewed the
one-text crate in a playground and against Google Keep. The foundation
stands; one model decision changes and six behaviours are wrong, so the
task goes back to be re-prepared for a third round over the same crate.
`50-result.md` stays as it is, true of what is built, and is rewritten
in place when this round finishes. ADR-0039 is revised the same day
(r17, r18; the cut-and-reinsert drag moved to `alternatives`), and
ADR-0038's diagram corrected.

**Confirmed, no longer prep:** D11's family carriage, D13's grouping,
D14's anchors, D15's view-aware join and cut, the line-attribute carrier
of Phase A's step 3, and the anomalies not put to the maintainer before
(a tick lost to a concurrent join, the undo seam case, an edit
concurrent to a D15 cut).

**Changed:**

- **A checklist's order is a rank per line, not the text.** The
  maintainer checked on Keep: an item dragged on two offline devices
  comes out once, and an edit made on either device travels with the
  dragged item, in both directions. The cut and reinsert did neither
  (Phase B's convergence rows recorded the duplicate and the edit left
  behind). So the "no ranks" boundary and D11's accepted anomalies of
  both passes are withdrawn; ranks are ADR-0015's strings on the line
  carrier. The core had no rank function; the Dart one and its tests are
  the reference.
- **D12: an empty checklist is an empty body**, not one empty unchecked
  line read as none. The prep rule made "no items" and "one empty item"
  the same state, and `append_item` on it wrote nothing.
- **D4: ending a list removes the marker and its leading spaces.** The
  prep default kept the spaces, in both the armed backspace and the
  return on a marker-only line. The maintainer's example also settles
  the continuation: it does carry the leading spaces.

**Bugs found** (each present in the first pass too): return on a nested
item gave a flat one (a Phase A choice read from "starts with none"); a
family could not be dropped into a nested position; a flat item with
children could not be indented; the checked section did not show a
ticked nested item's unticked parent as context. And on Keep, a ticked
item emptied by backspacing stays, where D15 as built joined a checked
line onto the checked line above; the X on Keep changes no neighbour,
where `delete_line_at` for the last line deletes the `\n` above it and
re-writes that line's attributes.

**Stays as built:** the phone's "x" in the maintainer's experiment.
Keep drops an insert strictly inside a concurrently deleted range; doing
that needs each character's insertion origin, which Loro does not
expose. Recorded in `one-text.md` as a known difference, accepted for
now.

**Still open, not raised in the review:** a forward delete that follows
the checklist view (the second pass's result, follow-up 8), and a whole
line selected from its start and deleted handing its attributes to the
next line (follow-up 4); neither is in this round.

## Third round: baseline (the second pass's uncommitted tree)

Run before the first edit of this round, on `feat/F097-note-document`.

```text
cd core && cargo fmt --check                          exit 0
cd core && cargo clippy --all-targets -- -D warnings  exit 0, clean
cd core && cargo test -p keepclone-document           149 passed (convergence 22,
                                                      document 14, operations 67,
                                                      session 16, sync_surface 10,
                                                      undo 20)
cargo build --target wasm32-unknown-unknown -p keepclone-document   ok
cargo run … --example state_size    gate: pass (checkpoint 25,086 = 1.23x,
                                    keystroke 103, tick 146, snapshot
                                    59,222 = 2.90x, stream 184,339)
cairn arch check      exit 0, F096's 4 notices, no finding
cairn adr check       no findings
roady task check      no findings
grep 'pub fn rank_between' src/rank.rs     no such file (red, expected)
test-name count (four names)               1 (the experiment only; red)
withdrawn test names                       4 hits: session.rs:65,
                                           operations.rs:580,
                                           convergence.rs:164, :192 (red)
block grep            nothing
loro in Cargo.toml    only the crate's manifest
loro:: outside loro/  nothing
'line ranks and the drag over them' in ADR-0039   1 (red; built_note)
'^built: partial'                                 line 7
cairn adr for src/rank.rs | grep -c ADR-0015      0 (red)
document.md stale phrases                         lines 564, 864, 880, 883 (red)
'src/rank.rs' in the slice page                   0 (red)
git diff --stat -- frontend/lib                   empty
```

Every red line is one this round exists to turn; none contradicts its
own expectation.

## R1: the family drag keeps the plan's shape, and the level is always written

**The orchestrator's preferred shape was not workable inside the plan.**
A drag that wrote only the head's rank, with nested lines ordered
relative to their head, needs the head found without the order it
defines: either by an identity (a line id, which the Boundaries forbid,
or the `\n`'s character id, which an undo re-creates, see the carrier
trap) or by text position (then a nested line cannot change parent
without moving text, which the Boundaries also forbid, and 4.2's nested
landing cannot be written). So the plan's shape is built: every member's
rank, head first, consecutive, then the level.

**Plan corrected: the head's level is written always, not "if it
changes".** Per-member last-writer-wins stays consistent because both
drags write the same keys in the same sequence and one commit's writes
take consecutive Lamport numbers; a write present on one device only
breaks that for the keys after it. Negative control on Loro 1.16.0: with
the level written only when it changed, the phone dropping a family
(`food`, `bread`) into a nested gap and the laptop into a flat one gave,
for phone peer 1, verbatim:

```text
phone peer 1: [("tent", false), ("pegs", true), ("rope", true), ("map", false), ("food", true), ("bread", true)]
```

the laptop's place at the phone's level. With the level always written,
`a_family_dropped_nested_on_one_device_and_flat_on_the_other_keeps_one_drag`
passes on both peer orders. The plan's table row now says "always".

**The required two-device test, observed verbatim** (family of three,
`food` with nested `bread` and `cheese`, phone to gap 0, laptop to the
end, `the_same_item_dragged_to_two_places_offline_comes_out_once`):

```text
phone peer 1: [("milk", false), ("tea", false), ("jam", false), ("food", false), ("bread", true), ("cheese", true)]
phone peer 2: [("food", false), ("bread", true), ("cheese", true), ("milk", false), ("tea", false), ("jam", false)]
```

One copy of every line, the family whole, the same place on both
devices; the higher peer's drag wins. A third test gives the laptop a
longer history before its drag (typing, a heading) so the two devices'
Lamport numbers differ: the family lands whole at the laptop's place on
both peer orders. **Escalated** as the orchestrator asked: the per-line
registers hold only while every device writes a drag in this sequence;
a future writer of ranks (a shell, the facade) that interleaves other
writes between a family's ranks would split it. That is filed as a
`trap:` on `document.md`.

## Choices inside the plan's latitude (third round)

- **A drag's gap counts rows of the unchecked view**, every unticked line
  one row, in the order. The second pass counted family units, which
  cannot express 4.2's landing between two nested items. The own gaps
  are the ones above, between and below the moved rows.
- **Landing places the plan does not name:** a nested landing at gap 0
  (the first row nested under a ticked parent) lands right before that
  row; a flat landing below a nested row lands after the family of that
  row's head, ticked members included, so no ticked sibling changes
  parent.
- **`append_item` ranks after the family of the last unticked line**,
  not right after the line: after the line would give its ticked nested
  lines to the new item. In the text it goes right after the line, as
  the plan says. Open to veto.
- **An empty body is written only by the editor.** `writable_body` adds
  a `\n` only after trailing characters (the concurrent case), never to
  an empty body, or "add item" would give two lines. `insert_text` and
  `split_line` on an empty body write the first line's `\n` (and, with
  checkboxes shown, its rank) after validating; an operation naming a
  line on an empty body is `NoSuchLine`; the session's backspace at 0
  writes nothing.
- **The hide moves the fewest lines**: the longest run already in order
  stays, the others are cut and reinserted after their predecessor, with
  the text-mode attributes written directly.
- **`show_checkboxes` also re-ranks lines tied on one rank**, with the
  rankless ones, between the ranks around them.
- **`Checklist::of` reads ranks whatever the register**: it is the
  checkbox view. `Body::order`, which every editor rule reads, is the
  text order while checkboxes are hidden.
- **A context row's run** is consecutive rows of the checked section
  under one unticked parent.
- **`delete_line` runs no orphan repair**: removing a whole family can
  leave no nested line under nothing, and the repair would be a write
  outside the family.
- **Tests:** the checklist rows moved from `operations.rs` to a new
  `tests/checklist.rs`; `tests/rank.rs` ports the Dart tests with a
  seeded xorshift where Dart used `Random(seed)`. In `undo.rs` the
  camping list gained `stove`, since a ticked line's backspace no longer
  joins, and the seam test runs with checkboxes hidden for the same
  reason.

## Loro facts learned (third round)

- **Two devices writing the same keys in the same sequence resolve
  alike, key by key** (above). Not read in Loro's source; shown by the
  negative control.
- **R4 held**: undoing a hide, which cut and reinserted lines, restores
  their ticks, indents and ranks on both devices. With the one-`\n` case
  removed from the reader, the undone hide, join and deletion tests and
  both hide tests of `checklist.rs` fail; the undone drag no longer
  reaches that case, since a drag deletes no text.
- **Typing into an empty body on two devices gives two lines**, one per
  device's own `\n`, both peer orders.

## Review of the third round (maintainer, 2026-09-17)

**Status review → backlog**, re-prepared for a fourth round run by two
executors in sequence. The maintainer reviewed the third round in the
playground (a wasm build of the crate driven by Playwright, then in the
scratchpad) and against Google Keep; the orchestrating session relayed
the decisions. `50-result.md` stays true of the third round until
executor 2 rewrites it.

**Confirmed, no longer prep:** drop positions count unchecked rows;
"add item" after the last unticked family; hide reorders only the lines
out of order and clears ranks; a rankless line sorts after the line
above, ties re-ranked; showing checkboxes on one empty line makes one
item; a backspace at the very start of a ticked item writes nothing
(characters to its left delete normally); a multi-line paste into an
item makes one item per line (as Keep); undo after synced remote edits
looked right in happy-path tests.

**Bug 6, must be fixed.** line1 / line2 (nested 2.1 2.2 2.3) / line3;
offline device drags line2 below line3; online device adds "a" between
2.2 and 2.3. Keep: line1, line3, line2, 2.1, 2.2, a, 2.3. Ours: "a"
stays at the old place nested under line1. The cause is the R1 shape:
the drag writes the members it knows, "a" is not one, and nesting read
from position hands it to whichever flat line precedes it. **The fix is
the orchestrator's design, on the maintainer's "whatever it takes"**: a
line key and a nested line's `parent` on the carrier (ADR-0039 r19, r20,
the third 2026-09-17 revision; the rank per line with positional
nesting moved to `alternatives`). The plan's "no line id" boundary is
lifted for checklist order only; the escalation in the third round's R1
entry (the head found without an identity) is what this answers.

**Changed rules:** a return at the end of an item with nested lines
makes the first nested line (C; the third round's default, a flat line
taking the children, was wrong); forward delete at a row's end is a
no-op whatever the next item (D); renumbering stops at a number already
past the new one (E, bug 4.2 of this review); a return inside an H1
keeps both halves H1 (F, 5.1; the plan's "the tail plain" was wrong); a
backspace at a heading's start below an empty line removes the empty
line (F, 5.2), and so does a forward delete at that empty line's end.

**Intended differences from Keep:** "1. a / 2. b| / 3. c", Enter Enter
Backspace gives ours "2. b|" then "4. c", where Keep leaves "3. " and an
empty line before "4. c" (B4.1); two devices typing the first item of a
new checklist, one offline, keep both texts in one item ("mobileweb")
where Keep keeps one (G); Keep's dropped "x". A page indexing them is
asked for (H), and the playground moves into the repository as a
maintained tool (I).

## Fourth round, executor 1: baseline (the third round's uncommitted tree)

Executor 1's gate lines, run before the first edit:

```text
cd core && cargo fmt --check                          exit 0
cd core && cargo clippy --all-targets -- -D warnings  exit 0, clean
cd core && cargo test -p keepclone-document           197 passed + 1 doctest
                                                      (checklist 52, convergence 31,
                                                      document 18, operations 38,
                                                      rank 11, session 16,
                                                      sync_surface 10, undo 21)
cargo build --target wasm32-unknown-unknown -p keepclone-document   ok
cargo run … --example state_size    gate: pass (checkpoint 26,622 = 1.30x,
                                    keystroke 103, tick 146, snapshot
                                    61,645 = 3.02x, stream 186,573)
test-name count (three names)       0 (red, expected)
'LineAttribute::Indent|Indent::Nested|"indent"' in src   hits (red, expected)
block grep                          nothing
```

The size numbers differ from the plan's "1.31x" by a byte count only;
the third round's last run and this one replay one history. Nothing
contradicts its own expectation.

## Plan correction: a line's placement is one value, and a family never splits (orchestrator, on the maintainer's objection, 2026-09-17)

Relayed mid-execution by the orchestrating session, applying the
maintainer's objection to the plan's accepted split (a family nested on
drop on one device while its head is dragged flat on the other could
split). **Not accepted.** The design changes, whose reason is the
maintainer's: concurrent moves of one family must never split it.

```yaml
placement:   one line attribute {parent, rank} (parent absent for a flat
             line), written as one value, so last-writer-wins picks one
             device's whole placement for a line; replaces the plan's two
             attributes parent and rank written as a consecutive pair
nest drop (4.2), family indent (4.3):
             write only the head's placement (parent = the new head's
             key); its nested lines keep parent = the head. The data may
             nest deeper than one level; the view renders every line
             under a flat line at one level, a nested head's lines right
             after it in their own sibling order
outdent:     writes the placements it needs; the item's own nested lines
             already follow it
family reads (context row, D11 carriage, drop gaps, hide, untick):
             through the rendered one-level view; hide clears key and
             placement
test:        "the accepted split" row is replaced by a named two-device
             test, both peer orders: A (a1), B (b1 b2), C; one device
             nests B under A on drop, the other drags B below C; B, b1,
             b2 end together in one place, every line once
```

Superseded in the plan by this: the table's "parent then rank" pairs
(each is one placement write), every "each nested line in order" write
of 4.2 and 4.3, D11's "nesting a family writes every member, its
concurrent split accepted", the write rule paragraph and R1 (the pair
rule is no longer relied on). The plan text is left as prepared; this
entry and the handoff say what was built instead.

## Amendment to the nest-versus-drag test (orchestrator, from the maintainer's check on Keep, 2026-09-17)

On Keep, a family dropped after the *last* nested line of an item does
not nest (4.2), so the test's nesting drop uses the gap between A and
its first nested line a1. Keep showed the offline device's nesting win;
ours may pick either by Loro's order, which is accepted. Built as
`a_family_nested_on_one_device_and_dragged_flat_on_the_other_stays_whole`
(`tests/convergence.rs`). Observed on Loro 1.16.0 with equal histories:
the two placements tie on the Lamport clock and the higher peer wins,
phone peer 1 the laptop's flat drag, phone peer 2 the phone's nesting;
the test asserts exactly that, and says so in its doc comment.

## Handoff after executor 1

### What passes

```text
cd core && cargo fmt --check                          clean
cd core && cargo clippy --all-targets -- -D warnings  clean
cd core && cargo test -p keepclone-document           235 passed + 1 doctest
                                                      (checklist 76, convergence 36,
                                                      document 22, operations 38,
                                                      rank 11, session 17,
                                                      sync_surface 10, undo 25)
cargo build --target wasm32-unknown-unknown -p keepclone-document   ok
cargo run … --example state_size    gate: pass (below)
three named tests (--list count)    3
'LineAttribute::Indent|Indent::Nested|"indent"' in src   nothing
block grep, loro:: outside src/loro/                     nothing
```

Bug 6 (`a_nested_line_added_while_its_item_is_dragged_elsewhere_follows_the_item`)
gives line1, line3, line2, 2.1, 2.2, a, 2.3 on both devices, both peer
orders. Replaced tests: `a_family_dropped_nested_on_one_device_and_flat_on_the_other_keeps_one_drag`
(by the amended test above); renamed: `a_nested_line_left_first_in_the_order_is_outdented_in_the_same_step`
to `deleting_a_ticked_item_leaves_its_unticked_nested_lines_flat_in_its_place`,
and the ranks-and-level/indent names in `checklist.rs` and `undo.rs` to
key-and-placement names.

### What was built (as corrected)

```yaml
carrier:     line marks heading, checked, key, placement (src/loro/body.rs).
             key: i64 bits of the u64, 0 = none. placement: one map value
             {parent: i64 key or 0, rank: string or ""}. The reading rule
             is unchanged; the keys are new names on it
minting:     Document::newline_key(line): FNV-1a over the \n's peer and
             counter, little-endian, never 0. The tail of a split inside
             an item takes a key derived (splitmix64 finaliser) from the
             key of the \n the split inserted, so that \n's own later mint
             can never equal it
the order:   model::Order. Parent resolved by the first holder of the key
             in text; unreadable (no rank, or no holder) takes the
             placement of the nearest readable line above in text; a cycle
             of parents reads its first line in text as flat; the view is
             flat lines by (rank, index), each followed depth first by
             everything under it, rendered one level in (ChecklistItem.
             parent = the flat line of the family)
Body:        order/heads/head (the view's), parent/children/siblings (the
             data's), family (view: a flat line and all its rows; a nested
             row alone), carried (the line and everything under it)
writes:      show: key + placement for each unranked flat run, tied
             children re-placed. Return at an item's very end (shown): the
             new \n after the item's, key + placement of the new line only.
             Return inside: the item's attributes onto the inserted \n, the
             tail heading/tick cleared, key, placement. Return at offset 0:
             key + placement of the line above. Placement after an item: an
             item with lines under it gets the new line first under it (C,
             any item, not only flat); otherwise after it among its
             siblings. drag, nest drop, family indent: the one line's
             placement (+ the target's key if it has none, + tie re-ranks).
             outdent: key if missing, its placement flat after its family's
             head, then each row below it in the family not already carried
             by it or an adopted row, under it. join/cut removing an item
             with lines under it: those lines under the survivor's family
             head, after its lines. X: nothing but the family's text, except
             below. delete_checked_items: each unticked line under a ticked
             one goes where the highest ticked line above it stood, under
             that line's parent. delete_forward: D as planned
```

### Choices inside the latitude (executor 1; open to veto)

- **Dragging a nested row carries the lines placed under it** (a family
  nested on a drop). One placement write means they follow; the view
  shows them right after it.
- **The X on a nested row that has lines placed under it** deletes that
  row alone and writes those lines' placements where it stood, under
  its parent. The only exception to D17's "no other line written"; the
  case did not exist when D17 was settled, and without the write they
  would fall to the unreadable read.
- **An outdent changes the checked section's context row** for ticked
  rows it adopts (they now read under the outdented line); the unchecked
  rows do not move.
- **A nested landing goes right before the row below the gap** among
  its siblings, not right after the row above; the two differ only by
  ticked siblings between them.
- **A paste with newlines at an item's end** uses the inside rule (the
  item's attributes copied onto the head's inserted `\n`), not the
  after-the-`\n` insertion `split_line` uses.
- **`Session::delete_forward`** runs a character deletion as typing and
  the end-of-line case (join, or the no-op) as an operation, which ends
  the typing step and disarms.
- **`state_size`** now indents every fourth line and outdents the line
  after it; without the outdent, every later return continued nested
  (37 of 40 lines).

### Loro 1.16.0 facts (for executor 2's traps)

- A mark value that is a nested map resolves whole under two concurrent
  writes (`two_placements_of_one_line_at_once_resolve_to_one_whole`).
- Two equal-history placements of one line tie on the Lamport clock;
  the higher peer id wins (amendment above).
- Not Loro: a rank string ending in `a` (e.g. `"a"`) is not insertable
  and reads as no rank, so test data using it lands by the unreadable
  read. Cost two confusing failures here.

### Size (D9)

Gate: pass. Checkpoint 27,667 bytes = 1.36x body (seven runs 27,552 to
27,850), keystroke 103, tick 144, snapshot 63,335 = 3.10x, stream
189,213 = 9.27x; body 20,410 bytes, 40 lines, 9 nested. Written into
`state-size.md` (the plan's file table gives it to executor 1): table,
run range, verdict, cost paragraph, history block.

### Public API changes executor 2 and the playground follow

```yaml
removed:   model::Indent; Line.indent; LineAttribute::Indent, ::Rank
added:     Line.key: Option<u64>, Line.parent: Option<u64> (Line.rank kept);
           type Key = u64; LineAttribute::Key(Option<Key>),
           LineAttribute::Placement { parent, rank }; Line::placement();
           model::Order (sequence, heads, head, parent, children,
           descendants, key, rank), exported with order()
trait:     Document::newline_key(line) -> Result<Key, DocumentError>
session:   Session::delete_forward(caret); editor::delete_forward
view:      Checklist / ChecklistItem unchanged in shape; item.parent is the
           text index of the flat line of the row's family. Line::is_nested
           now means "names a parent": read nesting from the checklist
           item, not the line. A u64 key exceeds JavaScript's safe
           integers; the playground should send keys as strings
```

### Escalations

1. **ADR-0039's model and prose now contradict the build** (maintainer
   or orchestrator): the model yaml lists `parent` and `rank` as two
   attributes, and the prose says a drop nesting a family "rewrite[s]
   every one of those lines' parent; a concurrent drag of the same item
   can split that family, which is accepted", and r20 "two drags of one
   family resolve on that one line". The Boundaries forbid either
   executor editing the model yaml or prose.
2. **The D17 exception and the carried nested row** (choices above)
   are behaviour the maintainer has not seen.
3. **Keep lets the offline nesting win; ours lets the higher peer win**
   (accepted by the orchestrator; recorded, not a difference page item
   unless the maintainer says so).

### Red for executor 2

E and F (their five named tests; `return_mid_heading_leaves_the_head_a_heading_and_the_tail_plain`
still exists); `core/doc/architecture/document.md` (the "Changing" note,
"Nesting is positional", the trap "A family's drag has to write the same
sequence on every device", which is obsolete: replace with "a line's
placement is one value" and "the data nests deeper than the view"); the
unreadable, shared-key and cycle reads and the choices above belong in
it; the playground (reads `Line.indent`, will not compile); ADR-0039's
`built_note`, r10's numbers (1.31 → 1.36), H, I.

## Fourth round, executor 2: baseline (executor 1's uncommitted tree)

The whole done gate, run before the first edit:

```text
cd core && cargo fmt --check                          exit 0
cd core && cargo clippy --all-targets -- -D warnings  clean
cd core && cargo test -p keepclone-document           235 passed + 1 doctest
cargo build --target wasm32-unknown-unknown -p keepclone-document   ok
wasm-pack build playground                            no core/playground (red, expected)
cairn arch check      4 notices, all pre-existing (application's crypto and
                      storage edges, both bindings' application edge unused)
cairn adr check       no findings
roady task check      no findings
five E/F/B4.1 names (--list count)                    0 (red, expected)
withdrawn names       return_mid_heading_leaves_the_head_a_heading_and_the_tail_plain
                      in tests/operations.rs (red, expected)
loro Cargo.toml grep  the crate's manifest only
"key and a nested line's parent (the third" in ADR    1 (red, expected)
differences-from-keep.md in README / ADR              0, 0 (red, expected)
document.md stale phrases                             four hits (red, expected)
.gitignore playground lines                           0 (red, expected)
git diff --stat -- frontend/lib                       empty
```

The state_size line was executor 1's last run (gate: pass, 1.36x); it
is rerun at the close.

## Orchestrator lifts two boundaries for executor 2 (2026-09-17)

Relayed at the start of executor 2: **ADR-0039's model yaml and prose
are executor 2's to correct** to what executor 1 built (one placement
attribute; nesting or indenting a family writes the head alone; a
family never splits; Loro's order picks the winner), which answers
executor 1's escalation 1 and lifts the Boundaries line forbidding it.
The scenarios, the differences page's structure (a catch-all
concurrency entry first, then B4.1) and the playground's port were
specified in the same message.

## Plan correction: a nested row is one item (orchestrator, from the maintainer's review of executor 1's two calls, 2026-09-17)

Relayed mid-execution. A checklist shows one level; the hidden second
level a family nested on a drop leaves in the data must never change
what an operation on the nested row does. **Rule (D24): before a drag,
tick, untick, outdent or the X acts on a nested row with lines placed
under it, those lines are placed under the row's own parent right
after it, in their rendered order, in the same commit.** Indent acts on
flat lines only, so it has nothing to re-place. Consequences:

```yaml
X on a nested row:      that row alone; its data children stay where they
                        render (executor 1's call, kept: now the rule)
drag of a nested row:   the row alone (executor 1's call that it carries
                        the lines under it: reversed). Own gaps are the
                        row's alone
tick / untick:          the row alone; its context row is the flat line
outdent:                the confirmed rule, read off the view (the rows
                        below it in the family become its own)
```

A second message of the same correction: **the X on a top-level row
removes the row and every item nested under it on screen** (Keep), one
commit, one undo restoring all with their placements. The crate already
did this (`delete_line` deletes `Body::family`); it is now the
maintainer's rule, not a default, and has named tests.

Built as `editor::checklist::as_one_item`, called by `drag`,
`set_checked`, `outdent_line` (so also the backspace that outdents) and
`delete_line`. Tests: `dragging_a_nested_row_with_lines_under_it_moves_it_alone`,
`ticking_…`, `unticking_…`, `outdenting_a_nested_row_with_lines_under_it_adopts_the_rows_below_it`,
`a_nested_row_dropped_below_the_rows_after_it_moves_past_them`,
`the_cross_on_a_top_level_row_removes_it_and_every_item_nested_under_it`,
`the_cross_on_a_nested_row_after_a_family_nest_removes_only_that_row`
(renamed from `the_cross_on_a_nested_line_with_lines_under_it_leaves_them_in_its_place`),
`one_undo_of_the_cross_on_a_top_level_row_brings_all_its_items_back_in_place`
(`tests/undo.rs`) and, both peer orders,
`a_nested_row_dragged_alone_against_a_drag_of_its_family_keeps_each_line_once`
(`tests/convergence.rs`): the phone drags nested B alone below C while
the laptop drags A with its family below C; the writes touch different
lines, both stand, A and B tie after C and read in text order: C, A,
b1, b2, a1, B on both.

A dead end on the way: `wrote_nothing` in `tests/support` also asserts
nothing to undo, so it cannot judge a no-op after an earlier operation
in the same session; the own-gap test compares versions instead.

## E and F as built (executor 2)

- **E**: `renumber_below` walks from the continued number; a line whose
  number is not past the one above it counts one further on, the first
  already past stops the walk.
- **F 5.1**: `split_attributes` gives every line a split makes inside a
  line's characters (0 < offset < length) the line's heading, in both
  modes; at offset 0 and at the end, as built. **A paste with line
  breaks follows it** (it is a return): `a_pasted_newline_splits_the_line_as_a_return_does`
  now expects three H1 lines where it expected a plain middle and tail.
  Derived from D22's "a return inside a line", not asked; open to veto.
- **F 5.2**: `join` writes no attribute when checkboxes are hidden and
  the upper line has no characters; backspace and forward delete both
  reach it. `delete_text` over a selection holding that `\n` still
  keeps the first line's attributes (not asked; the rule is the
  keys').
- **B4.1** recorded verbatim: "1. a / 2. b / 4. c", caret 9.

## Plan corrections and choices (executor 2)

- **The core registry did not cover `core/playground`.** The plan gave
  the slice `owns: core/playground/**`, but `source_roots` for `core` in
  `doc/architecture/slices/schema.yml` named only `core/crates`,
  `core/bindings` and the Dart package, so `cairn context` placed the
  playground outside every registry and `arch check` could not report an
  unowned file there. Added `core/playground` to the roots, one line;
  the file is not in the plan's table. `arch check` now shows the new
  slice's edge as a notice ("no import goes through any of its via"),
  the notice every Rust edge carries since no `.rs` is read; the plan's
  "no finding" is met in kind with the four pre-existing notices.
- **`core/playground/README.md`** added on the maintainer's request
  (relayed): how to try it, the commands, a pointer to the page.
- **The playground's page kept a stale caret across a removal**: after
  the X, the undo button's run held a caret past the body's end, the
  crate refused the anchor, and the undo never ran (the driver's first
  run: `pageerror: range 22..22 lies outside a text of 9 characters`).
  `app.js` now holds a caret only when it is inside the body.
- **Crate name** `keepclone-playground` (wasm-pack writes
  `pkg/keepclone_playground.js`); the scratchpad's was
  `document-playground`. `wasm-opt = false` kept, with its reason in the
  manifest.
- **The driver** is one file, `scenarios.mjs`, taking the served URL,
  `--executable` and `--only`; the Chromium default is check.mjs's
  (newest headless shell, then full Chromium). Twelve scenarios: the
  eight the orchestrator listed, the nested row dragged alone and the X
  on a parent (the corrections), B4.1 and G (the plan).
- **The differences page** carries, besides the maintainer's structure
  (the concurrency catch-all with its three examples, then B4.1), one
  entry the plan's grep found and that meets its rule: a trashed or
  frozen note's text can be selected, deliberately
  (`editor-screen.md`). Not added: history (ADR-0040; unbuilt), colours
  and labels (the same as Keep), attachment placement (Keep's own).
- **ADR-0039**: r20 restated, r21 added (preference: families never
  split, one level, a nested row one item, the X on a parent); the two
  attributes moved to `alternatives`; model yaml and prose corrected;
  the fourth round's Revisions entry extended rather than a new entry
  added, as the orchestrator asked.

## Follow-up from the maintainer's final review: a ticked item holds only ticked nested items (2026-09-17)

Relayed by the orchestrator, checked on Keep by the maintainer: **a
ticked parent implies all its nested items are ticked.** Unticking a
nested row whose rendered parent is ticked unticks that parent too, in
the same commit; not the converse. "Parent" is the rendered one (D24).
A second message widened it: the invariant must also hold after a
merge, **the session unticks the parent** right after an import (and,
since an undo can tick an item again over a row added since, after
undo and redo too), deterministic from the merged state, as a commit
that is no undo step, only while checkboxes show.

Built:

- `set_checked` adds the rendered head (`Body::head`) to the rows it
  unticks when unticking a nested row.
- `editor::untick_items_holding_unticked_rows` (reads lines only, so
  every device writes the same unticks) and `Document::commit_outside_undo`;
  `LoroDocument` commits with origin `keepclone:outside-undo`, which
  `undo_manager` excludes on every manager it makes (`around` and
  `set_peer`). `Session::import`, `undo`, `redo` run it.
- The exclusion is load-bearing, checked by breaking it: without it,
  `unticking_an_item_after_an_import_is_no_undo_step_of_this_device`
  and `undoing_an_untick_after_a_row_was_added_under_the_item_keeps_it_unticked`
  fail (the repair becomes the newest undo step). Removing the repair
  from import or from undo fails the convergence pair and the undo test
  respectively. Recorded as a trap in document.md.
- `commit_outside_undo` must not commit pending operation writes first:
  a first draft called `doc.commit()` before `commit_with`, which would
  have committed the repair itself without the origin. Removed.

**Can the unticked-row-under-a-ticked-item state still arise? Yes**, so
`delete_checked_items`' guard stays:

```text
probe (removed): food ticked, bread ticked nested
return at food's end         food ✓, "" unticked nested, bread ✓
return inside "food"         "fo" ✓, "od" unticked nested, bread ✓
paste "x\ny" at food's end   "foodx" ✓, "y" unticked nested, bread ✓
```

A return or a pasted line break inside a ticked item with nested lines
writes an unticked nested row under it, locally, and nothing mends it
until an import, undo or redo; a session opened over a document as it
was written holds it too. Not changed: what a return in a ticked item
makes is a product question outside this follow-up (Follow-up in the
result). The guard test was rebuilt on a written document and renamed
`deleting_a_ticked_item_keeps_an_unticked_row_under_it_flat_in_its_place`;
the first rebuild (two devices, tick against untick) stopped holding
the state once the repair existed.

Tests added: `unticking_a_nested_item_of_a_ticked_item_unticks_that_item_alone`,
`an_item_stays_unticked_when_its_last_nested_item_is_ticked`,
`unticking_a_nested_item_unticks_the_item_it_renders_under_after_a_family_nest`,
`a_join_of_an_item_with_nested_lines_onto_a_nested_item_gives_them_to_its_parent`,
`a_pasted_newline_at_the_end_of_an_item_with_nested_lines_nests_them_first`
(checklist.rs); `an_item_ticked_while_the_other_device_adds_under_it_ends_unticked`,
`an_item_ticked_while_the_other_device_unticks_under_it_ends_unticked`
(convergence.rs, both peer orders);
`one_undo_of_unticking_a_nested_item_ticks_it_and_its_item_again`,
`unticking_an_item_after_an_import_is_no_undo_step_of_this_device`,
`undoing_an_untick_after_a_row_was_added_under_the_item_keeps_it_unticked`
(undo.rs). The join and paste tests passed on the existing code: the
maintainer confirmed behaviour already built (result items 5 and 10).

Driver: two scenarios, `untick-a-nested-item-of-a-ticked-item` and
`tick-against-an-added-nested-item`; 14 of 14 passed against the
rebuilt page. ADR-0039 and doc/differences-from-keep.md unchanged: no
prose in either states the tick behaviour this changes.

## A return on a ticked item makes a ticked item (the maintainer, 2026-09-17)

Relayed, checked on Keep by the maintainer: **return on a ticked item,
parent or nested, creates a ticked item**, placed by the existing
return rules. Paste line breaks alike; Keep's paste differs (first line
joins, further lines unticked, the parent rendered ticked in the
unticked section), which the maintainer judged a bug: ours is chosen for
consistency and recorded on `doc/differences-from-keep.md`.

Built: `text::tick_like` for the end-of-item return (`lines::split`) and
the lines made above at offset 0; `start_fresh` takes the item's tick
instead of clearing it. `return_on_a_ticked_item_starts_an_unticked_one_after_it_in_the_order`
encoded the old behaviour; renamed `…_starts_a_ticked_one_…` and its
expectation flipped.

**Other local operations, checked.** By reading: indent (the line and
the item above both unticked), the drag (the level comes from an
unticked row below the gap, whose rendered parent is unticked), "add
item" (flat), the backspace join and forward-delete join (D23 re-places
under the survivor's family head, an unticked row's), outdent (flat),
the X (a family whole, or `as_one_item`). By a throwaway randomized
probe (400 seeds x 25 operations of every checklist kind, invariant
checked after each; removed): no break with the fixes, and with them
disabled breaks in return (4), paste (9) and **a selection deleted
across items (1)**, which the reading had missed: `delete_text` joining
lines while shown leaves a row that named a deleted line's key to the
unreadable read, which gives it the survivor's placement, so under a
ticked item when the survivor is a ticked nested row
(food ✓ / bread ✓ / map / pins, delete "ad\nm": pins unticked under
food). Fixed by running `untick_items_holding_unticked_rows` in the same
commit (one undo step), the same outcome the merge repair gives; ticking
the row instead was the other option. Taken without the maintainer, open
to veto; Keep has no cross-item selection in a checklist to compare.

**Can `delete_checked_items`' guard still be reached other than through
the post-import repair? No local operation reaches it.** Only a document
a session opens as it was written (before its first import, undo or
redo) can hold the state; the guard is kept as defensive code and
document.md says so.

Tests: `a_return_at_the_end_of_a_ticked_item_with_nested_lines_nests_a_ticked_item_first`,
`a_return_inside_a_ticked_nested_item_keeps_both_halves_ticked`,
`a_paste_with_two_line_breaks_into_a_ticked_item_makes_each_line_a_ticked_item`,
`a_selection_deleted_across_items_leaves_no_ticked_item_holding_an_unticked_row`.
Driver scenario `return-on-a-ticked-parent`; 15 of 15 passed.
