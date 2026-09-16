# Plan — F097: give the core the note document and its editor

The second pass. Executed by fresh agents in three phases, each picking
up from `40-log.md`, running the done gate's baseline and stopping at its
handoff. A handoff is a log entry saying what the next agent finds built
and a proposed commit message; nothing is committed or merged between
phases.

# Analysis

## What the first pass left, and what survives

The branch `feat/F097-note-document` holds the first pass uncommitted:
a block model, 113 tests green, the state-size gate passed. The model is
replaced (ADR-0039, revised 2026-09-16; `40-log.md`, "Sent back"). Read
the first pass's log entries before the first edit: its "Loro facts
learned" are true for this pass too.

```yaml
survives, adapt only what the body touches:
  core/crates/keepclone-document/Cargo.toml:  loro "=1.16.0", thiserror; the
                                              workspace glob picks it up
  core/Cargo.lock:                            the loro tree, unchanged
  src/loro/sets.rs, src/loro/tags.rs:         the observed-remove label and
                                              attachment sets (D2, D2a),
                                              converged in four scenarios each
  the meta registers:                         set_meta / meta over a root Map,
                                              gaining show_checkboxes (D5)
  src/session.rs:                             the pending mark toggle, the armed
                                              automatic edit, caret_moved; its
                                              block addressing goes
  src/document.rs, sync half:                 version, export_delta,
                                              export_checkpoint, from_checkpoint,
                                              import -> ImportOutcome {applied,
                                              pending}; DocumentError::
                                              BehindCheckpoint, MalformedBytes,
                                              MalformedVersion
  src/loro/document.rs, configure():          marks After, record timestamps,
                                              change merge interval 0 (D8)
  examples/state_size.rs:                     the D9 history's shape, rewritten
                                              for lines, rerun
  tests/support/mod.rs:                       Devices, sync() in both arrival
                                              orders, reopened(), wrote_nothing
  tests/sync_surface.rs, the set and register
  tests in convergence.rs:                    kept, re-run against the new body
replaced:
  src/model.rs:        Block, BlockId, BlockKind, NewBlock, Indent-per-block
  src/loro/blocks.rs:  the id list and block_fields map
  src/editor/*.rs:     split/merge/kind/sink/move over blocks
  src/marker.rs:       rewritten for leading spaces and the bullet
  tests/operations.rs, undo.rs, session.rs, document.rs, and the block rows
  of convergence.rs:   rewritten against lines
docs (first pass, uncommitted):
  core/doc/architecture/document.md:   the block model, a "Superseded"
                                       blockquote on top; rewritten in C
  core/doc/slices/document/:           the slice; its file list changes in C
  doc/adr/0039-…/state-size.md:        block-model numbers, a blockquote on
                                       top; replaced in B
  doc/adr/0039-…/one-text.md:          the revision's evidence; not edited
  doc/toolbox.md:                      the state_size row; kept
  doc/architecture/versioning.md:      D3's sentence; kept
  frontend/doc/architecture/editor.md, editor-screen.md:
                                       successor blockquotes; kept
```

## The operations

`editor-screen.md` is the behavioural specification, read against the
revised model. Positions are Unicode scalar offsets into the body; a
line is named by its index in text order. Every operation is one commit,
and one that would change nothing writes nothing.

| Behaviour | Operation | Rule |
|---|---|---|
| typing, deleting, IME text | `insert_text(at, text)`, `delete_text(range)` | a `\n` in the text splits lines as a return does, without marker continuation; a deleted `\n` joins as below |
| return | `split_line(at)` | the line before the caret keeps its attributes; the new line after it starts with none (`editor-screen.md`: "no attribute of the line above does"); at offset 0 of a non-empty line the empty line goes above and the line keeps its own |
| return on a marked line | the same, then an automatic commit | the new line gets the line's leading spaces and the next marker (`• `/`- ` again, `N. ` as N+1, the following consecutive numbered lines with the same leading spaces renumbered); the marker is its own commit |
| return on a line of only spaces and a marker | `split_line` | the marker goes, the leading spaces stay, nothing is inserted: the list ends (D4) |
| `* ` typed on the space, after any leading spaces | automatic commit after the typing | `* ` becomes `• `; `- ` and `1. ` stay as typed |
| backspace right after an automatic edit | `backspace` on the session | takes back that edit alone: the marker goes, the line and its leading spaces stay; `• ` goes back to `* `; disarmed by any other operation or `caret_moved()` |
| backspace at a line start | `join_with_previous(line)` | the survivor keeps the first line's attributes (D7); with checkboxes shown, an indented item outdents first and nothing else, and the line joined onto is the one above in the unchecked view (D15) |
| bold / italic / underline | `toggle_mark(range, mark)`, pending toggle under a caret, `clear_marks(range)` | as the first pass; no character mark is read on a `\n` |
| H1 / H2 / Aa | `set_heading(line, level)` | pressing the level a line has returns it to none; a heading survives showing and hiding checkboxes (`editor-screen.md`, "The box is additive") |
| show checkboxes | `show_checkboxes()` | sets the register; no line attribute changes; markers are not recognised while it is on |
| hide checkboxes | `hide_checkboxes(delete_checked)` | clears the register, every `checked` and every `indent` in one commit; with `delete_checked` the checked lines go in the same commit; the question is the shell's |
| tick / untick | `set_checked(line, bool)` | nothing moves; ticking a flat line ticks its nested run, unticking it unticks them |
| the checked section | `checklist()` read | unchecked lines and checked lines, each in text order, each line with its text index; a checked nested line names its parent |
| indent / outdent | `indent(line)`, `outdent(line)` | checkboxes shown only; indent needs a flat unchecked line above it in the unchecked view; a nested line left under nothing is outdented in the same commit |
| drag by the handle | `drag(line, gap)` | cut and reinsert (D11): unchecked lines only; a family carries its nested run in text order, checked members included; the head takes the level of the line below its landing place, a family stays flat; a drop into its own gap writes nothing |
| the cross on an item | `delete_line(line)` | takes the family, checked members included |
| uncheck all, delete checked items | `uncheck_all()`, `delete_checked_items()` | as `editor-screen.md` |
| `+ List item` | `append_item()` | an empty unchecked line after the last unchecked line in text order |
| an empty checklist | read | a body of one empty unchecked line reads as no items while checkboxes are shown (D12) |
| a caret across a remote import | `anchor(at)`, `resolve(anchor)` | a caret follows its character through an import (D14) |
| title | `title_insert`, `title_delete` | as the first pass |
| pin, archive, colour, rank, trash | `set_meta` | as the first pass |
| labels, attachments | add/remove | as the first pass |
| undo / redo | `undo`, `redo`, `can_undo`, `can_redo` | grouped typing (D13) |
| the card preview, the empty-note rule | `plaintext()`, `is_empty()` | as the first pass; markers are part of the plaintext |

## What Loro 1.16.0 offers here (pinned source, read 2026-09-16)

```yaml
line attributes:
  LoroText::mark(range, key, value): >-
    any non-empty range, a single \n included; the value is any
    non-container LoroValue (a bool, an i64). A key's expand rule is
    configured once per document, runtime-only (the first pass's trap),
    and `ExpandType::None` expands at neither boundary.
  unmark: stores null; read "absent or null" as the default
  deleting the marked \n: the mark covers nothing and reads as absent
fallback, if a newline mark fails a claim of step A3:
  LoroText::get_cursor(pos, side) gives a character's stable id; a root
  Map from that id to {heading, checked, indent} carries the same model,
  the join rule and the checkpoint round trip; an entry whose \n is gone
  is ignored. Take it only with a log entry naming the failing claim.
  CORRECTED in Phase A (40-log.md, "Step 3"): claim 1 failed under
  concurrency, and this map loses a line's attributes on undo, because
  Loro's undo re-inserts a deleted \n under a new id. Built instead: the
  mark stays, its value {value, line} names the id of its own \n, and a
  run of one value holding several \n gives it only to that one.
undo:
  UndoManager::set_merge_interval(ms): >-
    default 0. A local commit within the interval of the current step's
    FIRST commit merges into it, whatever it is, so an interval alone
    would fold an automatic marker edit into the typing before it.
  group_start / group_end: >-
    commits inside a group merge; an import that touches a container the
    group touched ends the group, so with one body text any remote body
    edit ends a typing step.
  record_new_checkpoint: does not split a step inside the interval
```

# Implementation Strategy

```text
CD  the crate after the rewrite

  model      Note, Line {text: RichText, heading, checked, indent},
             Mark, MetaKey/MetaValue, AttachmentRef, Checklist (view)
  document   trait Document: body reads, primitive writes on text,
             character marks and line attributes; registers, sets,
             commit, undo, the sync surface
  editor     the table above over &mut D; lines, markers, checklist
  marker     leading spaces, "* " -> "• ", "- ", "N. ", renumbering
  session    pending toggle, armed automatic edit, typing groups
  loro/      LoroDocument: body Text, title Text, meta Map, sets
```

**One trait, the rules above it** (ADR-0039 r6), as in the first pass;
`loro` stays inside `src/loro/`.

**The body is one root `LoroText`, lines on their `\n`s.** The trait's
primitive writes are text insert and delete, character mark on and off,
and a line attribute set on a line index; the editor composes them. A new
document's body is `"\n"`, and no operation leaves it without a final
`\n`.

**Line attributes are marks on the `\n`, configured `None`**, with the
character marks staying `After`. The join writes the first line's
attributes onto the survivor's `\n` in the same commit as the delete. A
return writes the head's attributes onto the new `\n` and resets the
tail's, per the table.

**A drag is delete then insert in one commit**, the moved lines' text,
character marks and line attributes re-created at the target. No move
primitive exists on the trait.

**Typing groups are the session's** (D13). The maintainer named Loro's
merge interval; the pinned source shows it measures from a step's first
commit and folds whatever lands inside it, the automatic edit included.
So Loro's own interval stays 0 and the session opens a group on the first
character edit and closes it when a clock it is given says the interval
since that edit has passed, on any operation that is not a character
edit, and on `caret_moved()`. The clock is injected, so the grouping is
testable without sleeping. If the executor finds a way to reach the
maintainer's rule with `set_merge_interval` alone, it may take it and
logs why; the claims of step B2 are the gate either way.

## Shapes rejected on the way

- **Keeping the blocks and adding a character-level join merge** — a
  merge of our own over block containers, the thing ADR-0039's
  alternatives reject.
- **Line attributes as a separate list indexed by line number** —
  concurrent inserts of `\n` shift every index; the attribute has to
  ride on something the CRDT identifies.
- **A move primitive for the drag** — needs a movable list, the
  structure whose undo broke (r13), for one gesture whose anomaly the
  maintainer accepted.
- **A sink** — replaced by the view (D6).

## Decisions

The maintainer settled D4-D7, D9, D12's register order and D13's
behaviour on 2026-09-16. *prep* marks a decision taken in this
preparation without the maintainer; it may be vetoed at
`roady task ready`. The executor changes nothing here without a log
entry saying who decided.

```yaml
- id: D1
  what: loro "=1.16.0"; yrs only after a failed gate, escalated, never started
- id: D2
  what: labels and attachments are observed-remove sets, as built; no key per id
- id: D2a
  what: an attachment's reference is its add key's value, as built
- id: D3
  what: payload generation stays 1; versioning.md's sentence stands
- id: D4   # maintainer
  what: >-
    markers are text, recognised after any leading spaces. "* " on the
    space becomes "• "; "- " and "N. " stay. Return on a marked line
    continues with the same leading spaces and the next marker; the
    backspace right after removes the marker only; return on a line of
    only spaces and a marker ends the list: the marker goes, the spaces
    stay (prep), no line is inserted. Not recognised while checkboxes are
    shown (editor-screen.md).
  unverified: that Keep continues the leading spaces, and keeps them when
    a list ends; record the answers in document.md when checked
- id: D5   # maintainer
  what: >-
    show_checkboxes is a register. Showing changes no line; hiding clears
    `checked` and `indent` on every line (editor-screen.md: "nothing about
    the mode survives hiding"), optionally deleting checked lines first,
    one commit. Every hard line is one item.
- id: D6   # maintainer
  what: >-
    a tick sets `checked` and moves nothing; the checked section is a
    view in text order; checked lines are not draggable; no ranks.
    Ticking a flat line ticks its nested run; unticking unticks it.
- id: D7   # maintainer
  what: >-
    when two lines join, the survivor keeps the first line's attributes;
    a concurrent edit to the joined line keeps its characters (ADR-0039
    r11). A whole line deleted on one device while typed into on another
    leaves the typed characters, joined to the line that followed: the
    same character-level rule, accepted.
- id: D8
  what: updated_at is the newest change's timestamp, as built
- id: D9   # maintainer, stands
  what: >-
    checkpoint of a ~20,000-character body after the history at most 4x
    its UTF-8; a keystroke's delta at most 512 bytes; the snapshot
    reported, not gated. A note grown large is copied (no code here).
  history: >-
    the first pass's shape: typed character by character, a fifth
    backspaced in runs, forty lines, every tenth an item ticked, unticked
    and dragged, marks and headings, five sessions alternating delta
    stream and checkpoint, a push every twenty operations, random-letter
    words
- id: D10
  what: plaintext() only; no index
- id: D11   # maintainer; family carriage prep
  what: >-
    a drag cuts and reinserts. A family is a flat line and the nested
    lines after it in text order until the next flat line; it moves
    whole, its checked members included, so an untick still finds its
    parent. A gap between two units of the unchecked view is the text
    position right after the upper unit's family. Concurrent drags of one
    line may duplicate it; a concurrent edit lands at the old place.
- id: D12  # maintainer: register order; prep: the empty checklist
  what: >-
    registers are LWW by Loro's Lamport then peer id (ADR-0039 r15). A
    body of one empty unchecked line reads as a checklist with no items,
    which is what the Dart tree's zero-line checklist was, without
    breaking the final-\n rule.
- id: D13  # maintainer: behaviour; prep: the mechanism
  what: >-
    ordinary typing is grouped into undo steps; a step ends when the
    interval since its first edit passes (one second, a named constant),
    at any operation that is not a character edit, at caret_moved(), and
    at an import that touches the body; an automatic edit is a step of
    its own.
- id: D14  # prep
  what: >-
    a shell holds a caret as an anchor the session hands out and turns
    back into an offset after an import, over Loro's cursor; no shell
    keeps a raw offset across an import. F099 and F100 read it.
- id: D15  # prep
  what: >-
    with checkboxes shown, backspace at the start of a flat unchecked
    item joins it onto the item above it in the unchecked view. Where a
    checked line sits between the two in text order, the join is a cut
    of the item's text onto the end of that line, in one commit, and is
    not character-level under concurrency; document it.
```

# Files to Modify

| File | Why it changes |
|---|---|
| `…/src/model.rs` | `Line`, heading/checked/indent types, the checklist view; block types go |
| `…/src/document.rs` | the trait's body primitives; block primitives go; the sync half unchanged |
| `…/src/editor.rs`, `…/src/editor/{text,lines,checklist}.rs` | the operations of the table; `blocks.rs` goes |
| `…/src/marker.rs` | leading spaces, the bullet, renumbering by leading spaces |
| `…/src/session.rs` | line addressing, typing groups with an injected clock, anchors |
| `…/src/loro/document.rs`, `…/src/loro/body.rs` (new) | the body Text and its line marks, the configuration; `loro/blocks.rs` goes |
| `…/src/lib.rs` | re-exports |
| `…/tests/{operations,session,undo,document,convergence}.rs`, `tests/support/mod.rs` | rewritten for lines; the kept set, register and sync tests re-run |
| `…/examples/state_size.rs` | the history over lines |
| `doc/adr/0039-…/state-size.md` | the new numbers and verdict; the blockquote goes |
| `doc/adr/0039-a-note-is-a-crdt-document-of-our-own.md` | `built`, `built_note`, r10 restated with the new numbers, a Revisions entry |
| `doc/adr/README.md` | the 0039 row |
| `core/doc/architecture/document.md` | rewritten: the one-text model, the encoding, every operation, undo, convergence, the D-items, the traps (Loro's first-pass traps that still bind, plus the newline mark and the undo interval) |
| `core/doc/slices/document/document.md` | the file list |
| `core/doc/architecture.md`, `core/doc/slices/README.md`, `core/CLAUDE.md` | only where a sentence names blocks |

# Task Checklist

## Phase A — the body, its lines, the operations

1. **Baseline.** Read `core/CLAUDE.md`, this plan, and `40-log.md` whole.
   Run the done gate and record what is red (the block-model tests will
   pass; the grep lines on blocks will match).
2. **Model and trait** for the one-text body. Claim: the trait's reads
   render every field of ADR-0039's revised yaml, and no read or write
   names a block.
3. **The body in Loro.** Claims, before any editor code: a line
   attribute set on a `\n` does not reach text typed at either side of
   it, on this device or on one receiving the delta; it survives a
   checkpoint round trip; deleting the `\n` removes it; two concurrent
   writes of one attribute on one line converge. **If any fails, take
   the named fallback** and log which claim failed.
4. **The operations**, one commit each, no commit on a no-op, one test
   per table row in `tests/operations.rs` named after the behaviour.
   The claims easiest to get wrong:
   - return in the middle of an H1 line leaves the head H1 and the tail
     plain; return at offset 0 keeps the line H1 with an empty line above
   - `  - milk|` return yields `  - ` on the new line; a backspace then
     reads `  ` on that line and nothing else changed; a return on
     `  - ` alone leaves `  ` and inserts no line (D4)
   - `  2. two|three` above `  3. four` yields `  2. two`, `  3. three`,
     `  4. four`; a `3.` at another indentation is not renumbered
   - `* ` after two spaces becomes `  • `; backspace restores `  * `
   - a join keeps the first line's heading, tick and indent, not the
     second's
   - a tick changes no line's index; untick restores nothing because
     nothing moved; ticking a flat line ticks its run
   - hiding checkboxes clears every tick and indent and keeps every
     heading and every line's position
   - a drag of a family whose nested member is checked moves the member
     too; a drop into the own gap writes nothing; a lone line dropped
     into a family takes indent 1
   - no character mark reads on a `\n`; typing at the end of a bold run
     is bold, and the next line's first character is not
5. **The session.** Claims: the pending toggle and the armed automatic
   edit as the first pass proved them, re-addressed to offsets; an anchor
   taken before an import resolves to the same character after it.
6. **Handoff A.** fmt, clippy, the crate's tests and the wasm build
   green; log what exists, which claims have tests, anything deferred,
   and whether the fallback was taken; propose a commit
   (`feat(editor): …`, body naming F097 without a keyword).

## Phase B — convergence, undo, sync, the size

7. **Convergence** (`tests/convergence.rs`), both arrival orders:
   - `a_line_joined_away_keeps_the_characters_typed_into_it_elsewhere`:
     the maintainer's experiment, from `"line1\nline2\nline3\n"`, ending
     `"Aliane1aBxb\nClicne3c\n"` on both
   - a tick on one device and a text edit to that line on the other:
     both survive, the line ticked, nothing moved
   - a drag of a line on one and an edit to it on the other: the drag
     lands, the edit's characters appear at the old place (D11)
   - the same line dragged to two places offline: converges; whether it
     duplicates is recorded, not asserted either way
   - a join on one and a tick of the second line on the other: converges,
     the survivor's attributes the same on both
   - the kept rows: registers, sets, pin while typing, the same line
     typed on both
8. **Undo** (`tests/undo.rs`). Claims: a word typed within the interval
   is one step; a pause past it starts a new step; a mark, a tick or a
   return between two runs of typing makes three steps; an automatic
   marker edit is a step of its own and the backspace after it takes
   exactly that; a remote body edit between two keystrokes ends the step;
   undo leaves a remote edit that arrived in between; redo only directly
   after undo; a new session starts with nothing to undo.
9. **The sync surface** re-verified: `tests/sync_surface.rs` green on
   the new body, `BehindCheckpoint` included.
10. **The size** (D9). Rewrite `examples/state_size.rs` for lines, run
    it, replace `state-size.md`'s table, history and verdict, remove its
    blockquote, keep the method's shape. **A failed gate stops Phase B**
    with an escalation; yrs is not started.
11. **Handoff B.** Gate lines green; the numbers and the verdict logged.

## Phase C — the pages, the record, the result

12. **`core/doc/architecture/document.md`** rewritten for the one-text
    model: the encoding and why, every operation, undo grouping, what
    two devices converge to including D7 and D11's anomalies, the sync
    surface, the D-items. Its "Superseded" blockquote goes. Traps: the
    newline mark's expand rule and runtime-only configuration; Loro's
    Map is LWW per key (sets); the change merge interval and
    `updated_at`; a checkpoint refusing older deltas; the undo interval
    folding everything within it. The slice page's file list; the index
    rows that name blocks. The Flutter pages' blockquotes stay as they
    are.
13. **ADR-0039**: `built: partial`, a `built_note` naming what is not
    built (no sync, no shell); r10 restated with the new numbers; a
    Revisions entry. `doc/adr/README.md` row. `cairn adr check` clean.
14. **Run the whole done gate**, write `50-result.md` with every *prep*
    D-item listed for the maintainer, and propose the commit with
    `Closes F097`.

# Boundaries

- **No wire code.** No envelope, padding, `kind`, record id or format
  constant; the crate takes and returns bytes. ADR-0040 and ADR-0041 are
  F098's, and so is a checkpoint that keeps history to the horizon.
- **No ranks, no movable list, no block identity** anywhere in the crate;
  a tick moves nothing, a drag is a cut and reinsert.
- **`loro` is named only in the crate's `Cargo.toml` and `src/loro/`.**
  Tests construct `LoroDocument` and assert through the trait.
- **`frontend/lib/**` is untouched**, and so are `editor.md` and
  `editor-screen.md` beyond the blockquotes already there.
- **`keepclone-core`, `keepclone-storage`, `keepclone-crypto` and both
  bindings are not edited.**
- **ADR-0039's model yaml and rationale claims are not edited** beyond
  r10's numbers, `built`, `built_note` and a Revisions entry; a model
  question goes to the maintainer.
- **The sets stay add-wins as built**; no key per id (D2).
- **The design notes and `one-text.md` are not edited.**
- **A yrs implementation is never started here.**
- **Every operation is one commit and a no-op is none**, except where
  D4 and D13 make an automatic edit its own step.

# Definition of done

Each toolchain line is spelled as its `doc/toolbox.md` row.

```sh
cd core && cargo fmt --check                                  # clean
cd core && cargo clippy --all-targets -- -D warnings          # clean
cd core && cargo test -p keepclone-document                   # all green
cd core && cargo build --target wasm32-unknown-unknown \
    -p keepclone-document                                     # builds
cd core && cargo run -p keepclone-document --release \
    --example state_size                                      # gate: pass
cairn arch check                                              # no finding from this crate
cairn adr check                                               # no findings
roady task check                                              # no findings

C=core/crates/keepclone-document
# the one-text model: no blocks, no moves
grep -rnE 'BlockId|BlockKind|block_fields|MovableList|\.mov\(' $C
    # returns nothing
cd core && cargo test -p keepclone-document -- --list 2>/dev/null \
    | grep -c 'a_line_joined_away_keeps_the_characters_typed_into_it_elsewhere'
    # 1

# the trait boundary holds
grep -rl "loro" core/crates --include=Cargo.toml
    # exactly core/crates/keepclone-document/Cargo.toml
grep -rlE '(^|[^:[:alnum:]_])loro::' $C/src | grep -v "$C/src/loro/"
    # returns nothing

# the pages and the record moved
D=doc/adr/0039-a-note-is-a-crdt-document-of-our-own
grep -n "Measured on the block model" $D/state-size.md        # nothing
grep -n "Superseded, and being rewritten" \
    core/doc/architecture/document.md                          # nothing
grep -n "^built: partial" $D.md                                # one line
grep -n "core/doc/architecture/document.md" \
    frontend/doc/architecture/editor.md \
    frontend/doc/architecture/editor-screen.md                 # one each
git diff --stat -- frontend/lib                                # empty
```

# Risks

- **R1 — a newline mark does not hold** (step 3). What shows it: a claim
  of step 3 fails. What to do: the named fallback, logged; the model and
  every other step are unchanged. *Happened in Phase A:* claim 1 failed,
  the map fallback was probed and loses attributes on undo, and the
  identity-carrying mark was taken instead (escalated in the log).
- **R2 — the gate fails on the one-text body.** What shows it: step 10.
  What to do: stop, write the numbers, escalate. The first pass's 1.40x
  was on the block model; one text carries fewer containers, so a
  failure would be a surprise worth recording.
- **R3 — typing groups interact with the armed backspace.** The backspace
  undoes one step; if the automatic edit were folded into typing it
  would take the typing too. What shows it: step 8's automatic-edit
  claim. What to do: the edit closes the group before and after it.
- **R4 — a family's checked member lies between two unchecked families**
  after concurrent edits, so "the nested run in text order" reads a
  different family than the view shows. What shows it: a drag test over
  interleaved ticks. What to do: the family is read in text order, as
  D11 says; document what the view shows.
- **R5 — `cairn arch check` reads no `.rs` imports**, as the first pass
  found; the grep lines hold the boundary.
- **R6 — a fresh agent re-decides a D-item.** Each handoff lists the
  D-items as settled and names this file.
