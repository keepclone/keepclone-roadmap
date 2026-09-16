# Plan — F097: give the core the note document and its editor

Executed by two or three fresh agents in sequence. Each picks up from
`40-log.md`, runs the baseline of the done gate, and stops at the handoff
point that ends its phase. A phase's handoff is a commit proposal and a
log entry saying what the next agent finds built; nothing is merged
between phases.

# Analysis

## What exists, and what F096 leaves behind

Nothing of this crate exists at `ebb84dc`. F097 executes only after F096
is accepted, and F096's layout is what this plan names. **Verify every
path below before the first edit**; where F096 landed something under a
different name, correct this plan in the same edit and log why.

```yaml
core/Cargo.toml:               the workspace; members is the glob
                               "crates/*", so the new crate joins by
                               existing (corrected in execution)
core/rust-toolchain.toml:      1.98.1, wasm32-unknown-unknown target
core/crates/keepclone-crypto:  the primitives; not touched here
core/crates/keepclone-storage: SQLite, rusqlite / sqlite-wasm-rs; not touched
core/crates/keepclone-core:    the application-API facade; not touched here
                               (F098 and F099 wire the document in)
core/bindings/flutter, core/bindings/wasm:  not touched here
core/doc/architecture.md, core/doc/architecture/:
                               the core's pages; gains document.md and a row
core/doc/slices/:              the core's registry; gains a `document` slice
core/CLAUDE.md:                the core's rules; read before writing Rust
doc/toolbox.md:                F096's rows for cargo fmt / clippy / test and
                               the wasm build; each done-gate line is spelled
                               as its row spells it
```

## What the Dart tree specifies

`frontend/doc/architecture/editor.md` and `editor-screen.md` are the
specification of the behaviours. Read against ADR-0039's model, the
operations are:

| Behaviour (page section) | Operation in the core |
|---|---|
| typing, deleting, IME text | `insert_text(block, at, text)`, `delete_text(block, range)` |
| return anywhere in a line ("A list marker is text on the line") | `split_block(block, at)`; the tail becomes the next block; kind carries forward for `list_item` and `check_item` (unticked), a heading's tail is a paragraph |
| return on a line holding only its marker | the block becomes a paragraph, nothing is inserted: the list ends |
| return on a marked numbered line | the tail is the next item and every following consecutive numbered line is renumbered; two commits, the return and then the marker with its renumbering, the second automatic *(corrected in Phase B, orchestrator decision: `editor-screen.md` says the backspace after this return empties the line and keeps it)* |
| backspace at the start of a block | `merge_with_previous(block)`; on a `list_item`/`check_item` it first outdents, then becomes a paragraph, then merges — Keep's three-step |
| `* ` or `- ` on the space at line start | the block becomes a `list_item`, the marker characters go: an automatic edit |
| the backspace immediately after an automatic edit | undoes exactly that edit; disarmed by any other operation or by a caret move the shell reports |
| H1 / H2 / Aa ("The markup row") | `set_kind(block, kind)`; pressing the kind a block has returns it to `paragraph`; a no-op writes nothing |
| bold / italic / underline over a range | `toggle_mark(block, range, mark)`: on when the whole range does not carry it, off when it does |
| bold / italic / underline under a caret | a pending toggle for the next `insert_text`, held in the session; the button state is the pending toggle, else the mark of the character before |
| clear formatting | `clear_marks(block, range)` |
| show checkboxes / hide checkboxes | `show_checkboxes()` converts every block to `check_item`; `hide_checkboxes()` converts every block to `paragraph`, ticks and indents dropped, order kept |
| tick / untick ("A ticked item sinks") | `set_checked(block, bool)`: the family (the block and the run nested under it, in note order) is ticked together and moved together; unticking a parent unticks its children |
| indent / outdent (sideways drag) | `indent(block)`, `outdent(block)`; a nested block left under nothing is outdented in the same operation that orphaned it |
| drag by the handle ("A checklist line is dragged") | `move_block(block, target_gap)`: a family moves as a unit and aims only between families; a lone block aims at every gap in the unticked run; the head takes the level of the block below the landing place; a drop into the source gap writes nothing |
| the cross on a line ("An item is taken away") | `delete_block(block)` takes the family; the caret rule is the shell's |
| uncheck all / delete checked items | `uncheck_all()`, `delete_checked_items()` |
| `+ List item` row | `append_check_item()` at the end of the unticked run |
| title typing, clear, paste | `title_insert(at, text)` with `\n` → space, `title_delete(range)`; no mark operation exists for the title |
| pin, archive, colour, rank, trash | `set_meta(key, value)` registers |
| labels, attachments | `add_label(id)`, `remove_label(id)`, `add_attachment(ref)`, `remove_attachment(hash)` |
| undo / redo (bottom bar) | `undo()`, `redo()`, `can_undo()`, `can_redo()` on the session |
| the card preview, the empty-note rule | `plaintext()` and `is_empty()` reads: no title, no text, no attachment |

Every operation is one commit, so one undo takes back all of it —
including the move a tick caused and the renumbering a return caused. The
one exception is the numbered return, whose marker is a second commit so
that the backspace after it removes the marker alone (Phase B). Every
operation that would change nothing writes nothing (no commit, no undo
step), which is the rule `TextMarkup` and `ChecklistView` already follow.

## What Loro 1.16.0 offers, confirmed on docs.rs (2026-09-16)

```yaml
containers:
  LoroText: >-
    insert/delete by unicode index; mark(range, key, value), unmark,
    to_delta. Expand behaviour is per key, set once through
    LoroDoc::config_text_style(StyleConfigMap) with ExpandType
    {Before, After, Both, None}; a key must always carry one expand type.
  LoroMap: >-
    "LWW Map". A delete is a MapValue{value: None, lamp, peer} compared
    with the same ordering as a set (map_state.rs), so a concurrent set
    and delete resolve by higher lamport, peer id breaking the tie.
    NOT add-wins.
  LoroMovableList: >-
    insert, insert_container, mov(from, to), set, delete,
    get -> ValueOrContainer. A concurrent move of one element resolves by
    comparing the position's IdLp (movable_list_state.rs): the element
    ends in exactly one place, never two.
  ContainerID: Display/to_string; the block's stable id is this string
versions:
  oplog_vv: -> VersionVector; encode() -> Vec<u8>, decode(&[u8])
  oplog_frontiers: -> Frontiers; vv_to_frontiers / frontiers_to_vv
export:
  updates(&vv):          history since a version vector      -> delta
  shallow_snapshot(&fr): state + history since fr            -> checkpoint
  snapshot():            state + full history                -> measurement
import:
  import(&[u8]): >-
    -> ImportStatus { success, pending }. A delta whose dependency is
    missing is held inside the doc and applied when it arrives; ADR-0040
    r7 rests on this.
undo:
  UndoManager: >-
    new(&doc); undo/redo/can_undo/can_redo. "Local-only: affects only
    local operations from the bound peer; it does not revert remote
    edits"; imports are processed so the stacks stay transformed against
    concurrent edits. group_start/group_end; add_exclude_origin_prefix
    for changes that must never be undone.
timestamps:
  set_record_timestamp(true): >-
    stamps every change; updated_at is read from the newest change
```

Two facts contradict the design note's shorthand and are answered below:
a Loro Map alone is not an add-wins set, so the set is encoded over it
(D2), and a shallow snapshot "at the current frontier" carries no history
(R6).

# Implementation Strategy

```text
CD  the crate, and what reaches what

  keepclone-document
  ┌─────────────────────────────────────────────────────────────────┐
  │ model        BlockId, BlockKind, Mark, Block, Note (read views)   │
  │ document     trait Document: reads, primitive writes, sync, undo │
  │ editor       the operations of the table above, over &mut D      │
  │ session      Session<D>: pending toggle, armed automatic edit,   │
  │              UndoManager lifetime, caret_moved()                 │
  │ marker       "* " "- " "1. " arithmetic (port of list_marker)    │
  │ loro/        LoroDocument: the one impl; the only module         │
  │              that names `loro`                                   │
  └─────────────────────────────────────────────────────────────────┘
        ▲ F098 calls version/export/import   ▲ F099/F100 call editor + session
```

**One trait, two layers over it.** The `Document` trait is the primitive
surface a CRDT provides: read the note, mutate one field, one text range,
one block's position; commit; export and import; undo. The editing rules —
what a return does on an empty list item, which family a tick carries —
are written once in `editor` over the trait. That is what makes the yrs
fallback a second `loro/`-sized module and not a second editor, and it is
why the done gate insists the word `loro` appears in no other module.

**A block's order is a MovableList of id strings; its fields are a Map
under that id in a root Map `block_fields`.** *(Corrected in execution,
Phase A. The plan had the block Map inside the MovableList, id = container
id. Loro 1.16.0's UndoManager breaks one undo step that holds two or more
moves of container items: in a fuzz it restored the wrong list in 22% of
cases and panicked in 7%. Over values it never failed. A tick or a family
drag is several moves in one undo step. See 40-log.md.)* The id is a fresh
`<lamport>.<peer>.<n>` token, so two devices creating a block concurrently
create two blocks, and the id survives an undo that re-creates a deleted
block. The `text` child container is created by the same device that
creates the block, under a key no one else writes, so no
`ensure_mergeable_*` is needed. Root containers (`title`, `meta`,
`labels`, `attachments`, `blocks`, `block_fields`) are reached by name and
are shared by construction.

**Marks expand `After`** for bold, italic and underline, configured once
on the document: typing at the end of a bold run continues bold, which is
the "style of the character before" rule the markup row already states.
The session's pending toggle is the override: an insert whose pending
toggle disagrees with what expansion gives is followed by the mark or
unmark that makes it agree, in the same commit.

**The automatic-edit rule reuses undo.** The three automatic edits are
each their own commit; the session remembers the armed one; the backspace
that immediately follows calls `undo()` once and disarms. Any other
operation disarms, and so does `caret_moved()`, which the shell calls for
a selection change no operation caused. The state lives in the session and
never in the document, for the reason `editor-screen.md` gives: type a
character and delete it and the document reads the same.

**The sync surface is Loro's, renamed.**

```yaml
version():             oplog_vv().encode()
export_delta(since):   export(updates(&VersionVector::decode(since)))
export_checkpoint():   export(shallow_snapshot(&oplog_frontiers()))
import(bytes):         import(bytes)
                       -> ImportOutcome { applied: bool, pending: bool }
from_checkpoint(bytes): a new document with the bytes imported
```

`ImportOutcome.pending` is what F098 reads to tell "waiting for a
dependency" from "applied" (ADR-0040 r7). The crate returns bytes and
takes bytes; it has no notion of envelope, padding, kind or record id.

## Shapes rejected on the way

- **The editing rules inside `LoroDocument`.** Cheaper to write, and the
  yrs fallback would then be the editor over again.
- **A note-level `checkboxes` flag** as the Dart tree had. ADR-0039 r8
  makes a check item a kind; a flag beside it is two truths about one
  block.
- **A per-block `rank` register** to return an unticked item to its
  original place. It is a model field ADR-0039 does not have, it exists
  only for the untick, and the movable list already carries the order.
- **Marks with `ExpandType::None`** and the session deciding every mark
  by hand. Simpler to reason about, worse under concurrency: a character
  typed on the phone at the end of a bold run would arrive unbold.
- **Measuring the state size in wasm first.** Loro's encoding is
  target-independent; the native number is the number. A wasm run is
  optional and adds nothing to the gate.

## Decisions taken in preparation

Each decision carries the alternative it displaced. The maintainer may
veto a *veto* item at `roady task ready`; the executor changes nothing
here without a log entry saying who did.

```yaml
- id: D1
  what: >-
    Loro 1.16.x, pinned exactly in Cargo.toml (ADR-0010); yrs only if
    the gate fails
  if_gate_fails: >-
    stop at the gate, write the numbers into state-size.md anyway, log the
    correction, list it under Escalations in 50-result.md; do not start yrs

- id: D2
  what: >-
    labels and attachments stay add-wins, as ADR-0039's model states,
    each an observed-remove set encoded over one Loro Map. An add writes
    one key "<id>/<tag>" with value true, the tag a fresh unique token
    (the peer id plus a counter, or a random u64). An id is a member when
    at least one key with its prefix exists. A remove deletes every key
    with that prefix the remover has observed.
  why: >-
    Loro's Map is LWW per key over set and delete, so a plain key per id
    would make a concurrent add and remove of the same id LWW. With a
    fresh tag per add no two sides ever write the same key, so the per-key
    rule never decides anything: a concurrent add carries a tag the
    remover never saw and survives, which is add-wins.
  cost: >-
    one key per surviving add; a remove of n observed tags is n deletes,
    one commit. The encoding (tag shape, key separator) is the
    executor's; the semantics are the record's and not open to a veto.

- id: D2a
  what: >-
    an attachment's reference (mime, width, height) is the value of its
    add key rather than true; two adds of one hash with differing
    dimensions are both members and the reader takes the newest by
    lamport, which is the same disagreement ADR-0034 already accepts.

- id: D3   # settled by the maintainer, 2026-09-16
  what: >-
    the payload generation stays 1. No production data exists, so the
    CRDT note becomes what generation 1 means for a note payload; no
    constant changes here or in F098, and there is no downgrade path
    to decide. This task adds one sentence to versioning.md saying so;
    ADR-0026 is not edited.
  alternative: >-
    reserve generation 2 for the CRDT note, min_read = min_write = 2.
    Rejected by the maintainer: a bump with no older reader relabels
    every record kind for nothing and leaves a dead generation 1.

- id: D4   # veto
  what: >-
    "* " and "- " at the start of a paragraph turn it into a list_item
    (marker characters removed). "1. " stays text on a paragraph and
    return continues the numbering as text, ported from list_marker.dart.
  why: >-
    the model has one list kind and no ordered one; adding a kind is
    "widening the range" (ADR-0039, To change). Keep keeps "1." as text.

- id: D5   # veto
  what: >-
    checkbox mode is derived: it is on when every block is a check_item.
    show_checkboxes converts every block to check_item (a heading loses
    its level; inline marks survive). hide_checkboxes converts every
    block to paragraph, drops checked and indent, keeps the order. A
    note with no blocks under show_checkboxes gets one empty check_item.
  unverified: >-
    whether Keep's web client keeps a heading's level under the toggle;
    the Dart tree kept it because its box was additive. Record either
    answer in document.md when checked against Keep.

- id: D6   # veto
  what: >-
    a tick moves the family to the head of the checked run (right after
    the last unticked block); an untick moves it to the end of the
    unticked run. Within the checked run the newest tick reads first.
  alternative: the Dart tree's rank-restored original place (rejected above)

- id: D7   # veto
  what: >-
    a block deleted on one device while its text is edited on another is
    gone, edit included: the movable list's delete wins over a child
    container's edit. No resurrection.
  why: >-
    resurrecting means a tombstone the model does not have; Keep merges
    nothing at all here, so this is not a regression against it.

- id: D8
  what: >-
    updated_at is not a register. It is the timestamp of the document's
    newest change (set_record_timestamp(true)), which is ADR-0039's "max
    of both sides" without a field.

- id: D9   # veto
  what: >-
    the state-size gate passes when, for a note whose body is about
    20,000 characters after the history below, the checkpoint
    (export_checkpoint) is at most four times the body's UTF-8 length,
    and a single-character insert exports as a delta of at most 512
    bytes (ADR-0041's floor, so a keystroke is one padded row). The full
    snapshot is reported with its ratio and not gated.
  why: >-
    ADR-0035 sets no number; the bound is per deployment. A checkpoint
    within a small multiple of the plaintext keeps a note's cost the same
    order as the snapshot it replaces, which is the claim ADR-0040 r4
    makes.
  history: >-
    typed character by character; about a fifth of the characters
    deleted again in runs; forty blocks; every tenth block a check_item
    ticked, unticked and moved; across at least four sessions, each a
    new LoroDocument (new peer id) opened from the previous checkpoint
    or from the delta stream — both paths, so the measurement covers a
    device that catches up by deltas and one that starts from a
    checkpoint.

- id: D10
  what: >-
    the crate exposes plaintext(); no index, no FTS5. Search is F099's
    or a task of its own.
```

# Files to Modify

Paths under `core/` are F096's layout; verify before editing.

| File | Why it changes |
|---|---|
| `core/Cargo.toml` | the new member |
| `core/Cargo.lock` | loro and its tree, pinned |
| `core/crates/keepclone-document/Cargo.toml` (new) | the crate; `loro` is its only non-workspace dependency besides `thiserror`/`serde` as the workspace already uses them |
| `core/crates/keepclone-document/src/lib.rs` (new) | re-exports; the crate's doc comment names document.md |
| `…/src/model.rs` (new) | `BlockId`, `BlockKind`, `Mark`, `Indent`, `Block`, `Note`, `AttachmentRef`, `MetaKey` |
| `…/src/document.rs` (new) | the `Document` trait: reads, primitive writes, `commit`, sync surface, undo hooks |
| `…/src/editor.rs` (new) | the operations of the Analysis table, generic over `Document` |
| `…/src/session.rs` (new) | `Session<D>`: pending mark toggle, armed automatic edit, `caret_moved`, undo/redo |
| `…/src/marker.rs` (new) | marker recognition and numbered continuation, ported from `list_marker.dart`'s stated rules |
| `…/src/loro/mod.rs`, `…/src/loro/document.rs` (new) | `LoroDocument`; the only module that imports `loro` |
| `…/tests/operations.rs` (new) | every row of the Analysis table as a behaviour test, against the pages |
| `…/tests/document.rs`, `…/tests/session.rs`, `…/tests/support/mod.rs` (new, added in execution) | step 4's claims on `LoroDocument`; step 6's session claims; the builders the tests share |
| `…/src/loro/blocks.rs`, `sets.rs`, `tags.rs`, `…/src/editor/{blocks,checklist,text}.rs` (new, added in execution) | the Loro encoding split by subject; the editor's operations split by subject |
| `…/tests/convergence.rs` (new) | every row of the design note's table but the sharing row; two `LoroDocument`s exchanging deltas both ways |
| `…/tests/undo.rs` (new) | local undo with a remote edit in between; redo; the automatic-edit backspace |
| `…/tests/sync_surface.rs` (new) | version / delta / checkpoint / import / from_checkpoint round trips; `pending` on a delta with a missing dependency |
| `…/examples/state_size.rs` (new) | the D9 history and the numbers, printed as the table state-size.md carries |
| `doc/toolbox.md` | one row for the example under "Is the code still good?": `cd core && cargo run -p keepclone-document --release --example state_size` |
| `doc/adr/0039-a-note-is-a-crdt-document-of-our-own/state-size.md` (new) | the measurement: method, numbers, the D9 verdict |
| `doc/adr/0039-a-note-is-a-crdt-document-of-our-own.md` | `built: partial` + `built_note` ("the crate is built; no shell renders it, F099/F100"); a new empirical claim `r10` with `evidence: 0039-a-note-is-a-crdt-document-of-our-own/state-size.md`; `revised: [<date>]` and a `## Revisions` entry; `binds` gains `core/crates/keepclone-document/**` and `core/doc/architecture/document.md`; the model yaml itself is not edited |
| `doc/adr/README.md` | the 0039 row reads "Accepted, partly built; …" in the shape of the 0015 row |
| `doc/architecture/versioning.md` | the "currently 1" paragraph says the CRDT note is what generation 1 means for a note payload, no production data having preceded it (D3) |
| `core/doc/architecture/document.md` (new) | the specification: the model as built, the Loro mapping, every operation and its rule, the sync surface, undo, the D-items as they were decided, and a `trap:` block binding `core/crates/keepclone-document/**` saying why a set is never one key per id (Loro's Map is LWW per key; D2) |
| `core/doc/architecture.md` | an index row for document.md |
| `core/doc/slices/document/meta.yml`, `core/doc/slices/document/document.md` (new) | the slice: owns `core/crates/keepclone-document/**`; `may_depend_on: []`; `doc:` names both pages |
| `frontend/doc/architecture/editor.md` | a blockquote under the title, in the style of the one atop `frontend/doc/architecture.md`, naming `core/doc/architecture/document.md` as the successor specification |
| `frontend/doc/architecture/editor-screen.md` | the same blockquote |

# Task Checklist

## Phase A — the crate, the model, the operations

1. **Baseline.** Read `core/CLAUDE.md`. Verify every path in Analysis.
   Run every mechanical line of the done gate and record in `40-log.md`
   what was already red; `cairn arch check`, `cairn adr check` and
   `roady task check` are clean at `ebb84dc`.
2. **The crate.** Add `keepclone-document` to the workspace with `loro`
   pinned (D1). Claim: `cargo build --target wasm32-unknown-unknown` for
   the crate succeeds, run as F096's toolbox row spells it.
3. **The model and the trait** (`model.rs`, `document.rs`). Claim: the
   trait's read side can render every field of ADR-0039's yaml, and its
   write side offers no mark operation on the title.
4. **`LoroDocument`.** Root containers by name; a block a Map inside the
   MovableList with `kind`, `indent`, `checked` and a `text` container;
   marks configured `After`; timestamps recorded (D8). Claims: a block's
   id survives a checkpoint round trip; a title insert containing `\n`
   stores a space; the meta registers read back what was written.
5. **The operations** (`editor.rs`, `marker.rs`), one commit each, no
   commit when nothing changes. Claims are the rows of the Analysis table,
   one test per row in `tests/operations.rs`, named after the behaviour.
   The ones easiest to get wrong, stated as claims:
   - a return on a `list_item` holding only nothing makes it a paragraph
     and inserts no block; on an empty `check_item` it writes nothing
   - a return in `2. two|three` above `3. four` yields `2. two`,
     `3. three`, `4. four`; one undo takes the marker and the renumbering
     back and leaves the split line (`three`), a second undo rejoins it
     *(corrected in Phase B; was "in one undo step")*
   - backspace at the start of an indented `check_item` outdents and
     nothing else; at the start of a flat one makes it a paragraph;
     at the start of a paragraph merges into the block above, whose kind
     wins and whose marks survive
   - ticking a parent ticks its nested run and moves the family to the
     head of the checked run in one step; unticking it puts the family at
     the end of the unticked run (D6)
   - a nested block whose parent is deleted or ticked away is outdented
     in the same step
   - `move_block` into the source gap writes nothing; a lone block dropped
     into a family takes indent 1; a family dropped anywhere keeps its
     head at 0
   - `set_kind` with the kind the block has returns it to paragraph;
     `set_kind` with the kind it has as paragraph writes nothing
   - `hide_checkboxes` keeps the order the sink left (D5)
6. **The session** (`session.rs`): pending toggle, armed automatic edit,
   `caret_moved`. Claims: `* ` then backspace reads `* ` again as a
   paragraph; `* `, a typed character, then backspace deletes the
   character and keeps the `list_item`; `* `, `caret_moved`, backspace is
   an ordinary deletion; bold toggled under a caret makes the next insert
   bold and the one after it too; typing at the end of a bold run is bold
   unless the toggle said otherwise.
7. **Handoff A.** `cargo fmt --check`, clippy and the crate's tests green.
   Log what the next agent finds: which operations exist, which claims of
   step 5 have tests, anything deferred. Propose a commit message
   (`feat(editor): …`, body naming F097 without a keyword).

## Phase B — convergence, undo, the sync surface, the gate

8. **Convergence** (`tests/convergence.rs`): two `LoroDocument`s, deltas
   exchanged in both orders, states compared field by field. One test per
   row of the design note's table except "sharing later", which is a wire
   property:
   - pin on one while typing on the other: both survive
   - two blocks added on one, another block's text edited on the other
   - the same block's text edited on both: both insertions present, in
     one order on both sides
   - one types while the other imports each delta as it comes: the
     importing side's undo stack is untouched (see 9)
   - the checklist reordered on both: every block present exactly once,
     the same order on both sides
   - plus: a block deleted on one while edited on the other is gone on
     both (D7)
   - the sets (D2), each for labels and for attachments: the same id added
     on one side and removed on the other, concurrently, converges to
     present on both; a remove after an observed add converges to absent
     on both; two concurrent removes of one observed add converge to
     absent; an add, a sync, then a remove and a re-add on one side and a
     remove on the other converge to present *(corrected in Phase B: a
     re-add on the side that never removed writes nothing, the id being
     a member there already)*
9. **Undo** (`tests/undo.rs`). Claims: undo reverts this device's last
   operation and leaves a remote edit that arrived in between; redo is
   available only directly after an undo; a new session over the same
   bytes starts with nothing to undo; the automatic-edit backspace is one
   undo step and leaves the redo stack as an ordinary undo would.
10. **The sync surface** (`tests/sync_surface.rs`). Claims: `version()`
    grows with a local edit and with an import; `export_delta(since)` of
    an unchanged document is empty or imports as a no-op; a document built
    by `from_checkpoint` then fed the deltas after it equals one that
    replayed everything; `import` of a delta whose predecessor is missing
    reports `pending` and applies once the predecessor arrives.
11. **The gate** (`examples/state_size.rs`, D9). Build the history, print
    the body's UTF-8 length, the full snapshot, the checkpoint, the sum of
    the delta stream, and the delta of one character insert and of one
    tick, natively in release. Write
    `doc/adr/0039-…/state-size.md`: method, the numbers, the D9 verdict,
    the Loro version. Add the toolbox row. **If the verdict fails, stop:**
    write the file, log the correction, do not start yrs, and hand off
    with the escalation named.
12. **Handoff B.** Gate lines green; log the numbers and the verdict.

## Phase C — the record, the pages, the result

13. **ADR-0039**: `built: partial`, `built_note`, `r10` with its
    evidence, `revised`, the Revisions entry stating the measurement;
    `binds` gains the crate and the page. `doc/adr/README.md` row.
14. **versioning.md** per D3: one sentence that generation 1's note
    payload is the CRDT note. ADR-0026 is not edited.
15. **`core/doc/architecture/document.md`**: the specification, with the
    D2 trap block. Index row in `core/doc/architecture.md`. The slice
    directory. The two blockquotes on the Flutter pages.
16. **Run the whole done gate**, then `50-result.md` with the Escalations
    section carrying at least R6, and every D-item the maintainer may
    still veto. Propose the commit with `Closes F097`.

# Boundaries

- **`loro` is named in `keepclone-document` only** — its `Cargo.toml` and
  its `src/loro/` module. Not in `editor.rs`, `session.rs`, `model.rs`,
  the tests' assertions on behaviour, nor in any other crate. The tests
  may construct `LoroDocument`; they assert through the trait.
- **`keepclone-core`, the two bindings and `keepclone-storage` are not
  edited.** Wiring the document into the facade is F098's and F099's; a
  binding here would be a shell decision this task has no plan for.
- **No wire, no envelope, no padding, no `kind`.** The crate returns and
  takes bytes. ADR-0040 and ADR-0041 are F098's; a `format` constant is
  not written here (D3).
- **ADR-0039's model yaml is not edited**, and no claim of it is removed.
  What this task adds is `r10`, `built`, `built_note`, `revised`, a
  Revisions entry and two `binds` paths. The sets stay add-wins as the
  yaml says (D2); no key per id, ever.
- **No model field beyond ADR-0039's**: no `rank` on a block (D6), no
  `checkboxes` flag (D5), no tombstones (D7), no `updated_at` register
  (D8).
- **No index, no search.** `plaintext()` is the whole of what search gets
  (D10).
- **The Flutter tree is not touched beyond the two blockquotes.**
  `frontend/lib/**` still runs AppFlowy until F100; `editor.md` and
  `editor-screen.md` keep every word, the blockquote is added under the
  title.
- **`rank` stays a register; ADR-0015 stands.** The notes list's order is
  out of scope.
- **The design notes are not edited.** They are dated thinking.
- **A yrs implementation is never started inside this task.** A failed
  gate ends Phase B with an escalation.
- **Every operation is one commit, and a no-op is no commit.** Do not
  batch two operations into one undo step for convenience, and do not
  commit an unchanged document.

# Definition of done

Each line is taken from `doc/toolbox.md`; the first three are F096's rows
and must be spelled as those rows spell them.

```sh
cd core && cargo fmt --check                                  # clean
cd core && cargo clippy --all-targets -- -D warnings          # clean
cd core && cargo test -p keepclone-document                   # all green
cd core && cargo run -p keepclone-document --release \
    --example state_size                                      # prints the table
cairn arch check                                              # no findings
cairn adr check                                               # no findings
roady task check                                              # no findings

# the trait boundary holds
grep -rl "loro" core/crates --include=Cargo.toml
    # exactly core/crates/keepclone-document/Cargo.toml
grep -rlE '(^|[^:[:alnum:]_])loro::' core/crates --include='*.rs' \
    | grep -v 'keepclone-document/src/loro/' \
    | grep -v '/tests/' | grep -v '/examples/'                 # returns nothing
    # corrected in execution: lib.rs has to declare `mod loro;`, so the
    # bare word always matched; the line now asks for a path into the
    # crate, which `self::loro::` is not
cd core/crates/keepclone-document/src && \
    grep -n "loro" editor.rs session.rs model.rs              # returns nothing

# the gate file and the record moved
D=doc/adr/0039-a-note-is-a-crdt-document-of-our-own
test -s $D/state-size.md
grep -n "^built: partial" $D.md
grep -n "id: r10" $D.md
grep -n "core/crates/keepclone-document" $D.md

# the pages point at each other
grep -n "core/doc/architecture/document.md" \
    frontend/doc/architecture/editor.md \
    frontend/doc/architecture/editor-screen.md core/doc/architecture.md
grep -c "generation 2" doc/architecture/versioning.md \
    doc/adr/0026-payload-format-versioning.md              # 0 each
grep -n "CRDT" doc/architecture/versioning.md              # one line
ls core/doc/slices/document/meta.yml core/doc/slices/document/document.md
```

Wasm compiles: the wasm build row F096 added, run as written there, with
`-p keepclone-document`.

# Risks

- **R1 — F096 lands a different layout.** The plan names paths that do
  not exist yet. What shows it: step 1. What to do: correct the plan in
  the same edit and log it; do not build to this plan's paths if they
  disagree.
- **R2 — the gate fails (D9).** What shows it: the numbers in step 11.
  What to do: stop, write the file, escalate. Nothing of yrs is started.
- **R3 — a tag collides, or a remove deletes a key it never observed.**
  Either breaks add-wins (D2): a shared tag lets the per-key LWW decide,
  and deleting unobserved keys is remove-wins. What shows it: the set
  tests of step 8, run with both peers adding in the same lamport window.
  What to do: derive the tag from the peer id plus a per-document counter
  rather than randomness alone, and compute the remove's key list from
  the document's current state, never from the caller.
- **R4 — `cairn arch check` does not read Rust imports.** The registry
  schema reads `.dart` and `.kt`. What shows it: `cairn arch check`
  reports nothing about `core/` either way. What to do: the slice entry
  is still written so ownership is checked; the dependency claim
  (`may_depend_on: []`) is held by the grep lines above instead. Note it
  in the result; the check's Rust reader is F096's or a task's.
- **R5 — the automatic-edit backspace via `undo()` interacts with the
  undo stack**: the reversed edit lands on the redo stack, so a redo
  after it re-applies the marker; after a numbered return that is the
  marker and its renumbering, never the return, which is a step of its
  own and stays. What shows it: the undo tests. What to
  do: accept it and document it, or drop the redo entry through the
  manager's callbacks; state which in document.md.
- **R6 — `export_checkpoint()` at the current frontier carries no
  history**, so a device that starts from a checkpoint has no history
  view behind it and cannot merge a delta from before that frontier
  (ADR-0040 r5, r6 want a ninety-day horizon). What shows it: the
  sync-surface test from step 10 proves what a checkpoint carries. What
  to do: keep the signature the brief fixed, and escalate that F098 will
  need `export_checkpoint_since(version)` or a frontier argument to place
  the horizon; do not add it here without the maintainer.
- **R7 — mark expansion `After` and the pending toggle disagree at a
  boundary** (an insert at the end of a bold run with bold toggled off).
  What shows it: the session claims of step 6. What to do: the mark or
  unmark that corrects it rides in the same commit; a test holds it.
- **R8 — a heading loses its level under `show_checkboxes` (D5)** and
  the maintainer wants it kept. What shows it: the veto at `ready`. What
  to do: a `check_item` cannot carry a level without a second field; the
  answer is a model change on ADR-0039, not a code branch here.
- **R9 — `ContainerID`'s string form changes across Loro versions.**
  *(Moot since Phase A: a block id is the crate's own token, not a
  container id.)* The
  block id crosses into the shells and into their UI state. What shows
  it: the id round-trip claim of step 4. What to do: render the id
  through one function in `loro/`, so a change is one place.
- **R10 — a fresh agent starts a phase without reading the log** and
  re-decides a D-item. What shows it: a diff against the Boundaries.
  What to do: each handoff entry lists the D-items as settled and names
  this file.
