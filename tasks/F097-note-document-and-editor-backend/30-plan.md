# Plan — F097: give the core the note document and its editor

The fourth round, after the maintainer's review of the third on
2026-09-17 (`40-log.md`, "Review of the third round"). **Two executors
run in sequence** on `feat/F097-note-document`, over the uncommitted
crate. Executor 1 builds the checklist's key and parent (B), C, D and
the size rerun, and ends with a handoff entry in `40-log.md`. Executor 2
builds E and F, the differences page (H), the playground (I), the docs,
runs the whole done gate, rewrites `50-result.md` and runs
`roady task review F097`. The third round's plan is in the store's
history at `chore(roadmap): ready F097`; what still holds is restated
or referenced here.

# Analysis

## What exists

The third round, uncommitted: 197 tests and a doctest green (checklist
52, convergence 31, document 18, operations 38, rank 11, session 16,
sync_surface 10, undo 21), the gate passed (checkpoint 1.31x, keystroke
103 bytes), `core/doc/architecture/document.md` the specification with
a "Changing" note at its top. Read `40-log.md` from "Third round:
baseline" to the end before the first edit.

## Where this round's changes sit

`C` is `core/crates/keepclone-document`.

```yaml
nesting is positional today:
  C/src/model.rs         Line.indent, LineAttribute::Indent; order() sorts
                         all lines by (effective rank, text index);
                         Checklist::of takes the nearest flat line before
                         a nested one as its parent
  C/src/loro/body.rs     LINE_KEYS = heading, checked, indent, rank
  C/src/editor.rs        Body::family (the nested run after a head in the
                         order), head_of, repair_orphans, writable
  C/src/editor/checklist.rs
                         drag() writes every member's rank then the head's
                         indent (R1); landing(); indent() one write;
                         outdent(); append_item; show; hide; delete_line;
                         delete_checked_items
  C/src/editor/ranks.rs  Placement, write_rank, tie re-ranking
C, return on an item with nested lines:
  C/src/editor/text.rs   split_attributes: the new line is flat, ranked
                         between the item and its successor, so it reads
                         as taking the children
D, forward delete:       no operation; C/src/session.rs has backspace only
E, renumbering:          C/src/editor/lines.rs renumber_below sets every
                         consecutive numbered line to its own number + 1
F, headings:             split_attributes gives the tail no heading
                         (tests/operations.rs return_mid_heading_leaves_
                         the_head_a_heading_and_the_tail_plain);
                         join_with_previous always writes the upper line's
                         attributes onto the survivor
I, the playground, outside the repository:
  path:                  /tmp/claude-1000/{keepclone}-agent2/
                         16c4e0a2-63b6-4419-b5fc-f265fccc7047/scratchpad/
  playground/            Cargo.toml (its own [workspace], the crate by
                         absolute path), rust-toolchain.toml and
                         .cargo/config.toml copied from core/, src/lib.rs
                         (wasm-bindgen over Session<LoroDocument>; reads
                         Line.indent), www/index.html, www/app.js (imports
                         ./pkg/document_playground.js), server.log
  driver/                package.json (playwright-core ^1.63.0) and lock;
                         run.mjs run2.mjs run3.mjs extra.mjs nest.mjs
                         (scenarios); dbg*.mjs and *.png (debugging). They
                         launch chromium-1243 from ~/.cache/ms-playwright
                         against 127.0.0.1:8765, served by python3
                         http.server from www/
```

# Implementation Strategy

## B — a checklist line's key, a nested line's parent

> **Corrected during executor 1 (orchestrator, on the maintainer's
> objection, 2026-09-17; `40-log.md`, "Plan correction: a line's
> placement is one value").** `parent` and `rank` are one attribute, the
> placement `{parent, rank}`, written as one value; there is no
> "parent then rank" pair. Nesting a family on a drop (4.2) and
> indenting a family (4.3) write the head's placement alone, so the
> data may nest deeper than one level and the view renders every line
> under a flat line one level in. A family's concurrent split is not
> accepted and cannot happen. Where the table below says "each nested
> line in order" for 4.2 or 4.3, or "parent then rank", read the log.

**The carrier gains `key` and `parent`, and loses `indent`.** Both are
line attributes on the `\n`, `ExpandType::None`, the value naming the
`\n`, defaults written as values (the carrier's rule, unchanged). A key
is a 64-bit value; `parent` is none or a key. A line is nested when it
reads a parent. `Line.indent` and `LineAttribute::Indent` give way to
`Line.key`, `Line.parent` and their attributes; `is_nested()` and the
operations `indent`/`outdent` keep their names.

**The order** replaces `model::order`, one function every checklist rule
reads through `Body`:

```yaml
heads:        lines reading no parent, by (rank, text index)
a family:     a head, then the lines whose parent is its key, by (rank,
              text index), ticked ones included
unreadable:   a line with no rank, or whose parent names no head (no line
              holds that key, or its holder is itself nested), takes the
              parent and rank of the nearest readable line above it in
              text and sorts right after it; none above: a head at ""
a shared key: a key two lines hold names the first in text order; the
              other reads as holding none
the order:    each family, in the heads' order. Total, the same on every
              device, every line exactly once
```

**Keys are minted from a `\n`'s id** (prep). A line with no key gets a
64-bit hash of its own `\n`'s Loro id; the tail of a split inside a
line, whose `\n` keeps the item's key, gets one from the `\n` the split
inserted. Two devices showing checkboxes offline mint equal keys, tests
are deterministic, and no random source enters the crate. The id
reaches the editor through the `Document` trait, never as a `loro`
type. Hiding checkboxes clears every key.

**The write rule.** An operation that places a line writes its `parent`
then its `rank`, consecutively, even where one is unchanged; no rank is
written without its parent right before it. A key the placement needs
(the target head's) is written before the pair. Two devices placing one
line then resolve both values on the same device (the R1 fact,
`40-log.md`), now on one line instead of a family.

**What each operation writes to key, parent and rank** while checkboxes
show; while hidden nothing reads or writes them except the hide:

| Operation | Writes |
|---|---|
| `show_checkboxes` | each line without a rank: its key if missing, parent none, a rank among heads in text order (as today); no visible order changes |
| `hide_checkboxes` | the text into the order (heads by rank, each followed by its family), then every tick, key, parent and rank cleared; one commit |
| return at the end of an item (`split_line`) | the new line only: key, parent, rank; the new `\n` goes after the item's, whose attributes are not written. On a nested item: the item's parent, a rank after it among its siblings (4.1). **On a head with nested lines (C): parent = the head's key, a rank before its first nested line.** On a head without: parent none, a rank after it among heads |
| return inside an item | the item's attributes, key included, onto the inserted `\n`; the tail a fresh key, then parent and rank as at the end (a head with nested lines gets its tail as the first nested line, prep) |
| return at offset 0 | the new empty line above: key, the item's parent, a rank before the item among its siblings; the item not written |
| paste with newlines | as successive returns, each new line placed after the previous one |
| `append_item` | key, parent none, a rank after the last unticked head's family (confirmed) |
| `indent` (4.3) | the head above: its key if missing. The line, then each of its nested lines in order: parent = that head's key, a rank after that head's last nested line |
| `outdent`, or backspace at a nested unticked line's start | the line: its key if missing, parent none, a rank right after its head among heads; then each sibling below it, ticked included, in order: parent = the line's key, its rank. Nothing moves on screen (prep) |
| `drag` keeping the line's level (a head to a flat gap, with or without nested lines; a nested line to a nested gap) | the moved line's parent and rank only |
| `drag`, a nested line to a flat gap | its parent (none) and rank only |
| `drag`, a head without nested lines to a nested gap | its parent (the gap's head) and rank |
| `drag`, a head with nested lines to a nested gap (4.2) | the target head's key if missing; the head, then each nested line in order: parent = the target head's key, ranks at the gap |
| tie re-ranking | each re-ranked line's parent and rank, after the placement's writes |
| join or D15 cut removing a head with nested lines | the survivor as today; each nested line of the removed head, in order: parent = the survivor's head (the survivor itself when flat), a rank after that head's family |
| `delete_line` (the X) | nothing but the family's characters and `\n`s (D17) |
| `delete_checked_items` | each unticked nested line of a deleted head, in order: parent none, a rank where the head stood |
| `set_checked`, `uncheck_all` | as built; a head's family read by key |

**Landing places stay as the third round built them** (rows of the
unchecked view; the level of the row below the gap; own gaps write
nothing), with bounds read among siblings: a nested landing ranks
between the gap's neighbours under the gap's head, a flat landing
between the head of the row above and the next head.

**What two devices converge to**, each a test in both peer orders:

```yaml
bug 6:                   the maintainer's example gives line1, line3,
                         line2, 2.1, 2.2, a, 2.3 on both
one family, two drags:   once, whole, at one of the two places, the same
                         on both, also with unequal histories
drag against edit:       the edit in the item at its new place, either
                         device dragging
a nesting drop or a family indent against a flat drag of that family:
                         converges, every line once; the family may split
                         (accepted, ADR-0039)
checkboxes shown on both offline, then an indent on each:
                         both indents stand (equal keys)
the X on a head, a line added under it elsewhere:
                         the added line once, by the unreadable read
two returns inside one item on both:
                         converges, every line once (the shared-key read)
```

**D11 and R1, re-checked.** D11 holds by construction: a family is read
by key, ticked members included. The third round's R1 tests keep their
claims and a family keeping its shape now writes one line.
`a_family_dropped_nested_on_one_device_and_flat_on_the_other_keeps_one_drag`
no longer holds by design (a nesting drop writes every member) and is
replaced by the accepted-split row. The trap "A family's drag has to
write the same sequence on every device" becomes "a line's parent and
rank are written together".

## C and D (executor 1)

C is in the table. **D: `Session::delete_forward(caret)`** over an
editor operation, one commit, a no-op writing nothing:

```yaml
checkboxes shown, caret at a row's end:  nothing, whatever the next item
checkboxes shown, inside a row:          deletes the next character
checkboxes hidden, inside a line:        deletes the next character
checkboxes hidden, at a line's end:      joins the next line onto it (D7);
                                         F's empty-line rule is executor 2's
at the body's end, or an empty body:     nothing
undo:                                    grouped as a backspace's typing;
                                         disarms the armed edit
```

## E and F (executor 2)

**E, renumbering.** After a return continues "N. " as "N+1. ", walk the
consecutive lines below numbered at the same leading spaces: a line
whose number is not greater than the number above it (as renumbered)
becomes that number plus one; the first whose number is already greater
stops the walk, as does the first line not numbered at those spaces.
"9. a|" over "10. b" still gives "11. b"; "2. b|" over "4. c" leaves
"4. c". Still the automatic commit.

**F, headings.**

```yaml
5.1 return inside a line's characters:  both lines take its heading, in
                                        either mode (prep: checkboxes shown)
    return at offset 0:                 as built: the empty line above has
                                        none, the line keeps its heading
    return at the end:                  as built: the new line has none
                                        (not reviewed)
5.2 checkboxes hidden, backspace at a line's start, the line above with no
    characters:                         deletes the upper line's \n and
                                        writes no attribute: the lower line
                                        keeps its own (prep: any lower line,
                                        not only a heading)
    forward delete at the end of a line with no characters: the same edit
    the line above with characters:     the join keeps the upper line's
                                        attributes (D7), as built
    checkboxes shown:                   D15 unchanged
```

**B4.1 stays** ("2. b|" then "4. c" after Enter Enter Backspace): a
named test records it and the differences page names it.

## H — `doc/differences-from-keep.md` (executor 2)

One entry per intended difference: a one-line statement, or a short
title linking the doc with the detail. The page says what belongs: a
behaviour a Keep user would notice, chosen to differ. What does not: a
limitation not yet built, a shell's platform difference, a bug. Seed:
the dropped "x" ("Aliane1aBxb" against "Aliane1aBb", `one-text.md`),
B4.1, G ("mobileweb"). Then grep the repository's docs for recorded
divergences (`Keep` near `differ`, `unlike`, `deliberately`, `where
Keep`) and add the real product differences, one line each. Linked
from `README.md`'s index, from ADR-0039 where "Cost accepted" names
the "x", and from `one-text.md`'s known-difference section.

## I — `core/playground/` (executor 2)

```yaml
core/playground/:        a workspace member (members gains "playground";
                         lints, edition and wasm-bindgen from the
                         workspace; the crate by relative path):
                         Cargo.toml, src/lib.rs, www/index.html, www/app.js.
                         Not copied: its [workspace], rust-toolchain.toml,
                         .cargo/config.toml, Cargo.lock, server.log; core's
                         own apply
core/playground/driver/: package.json with playwright-core pinned to
                         exactly 1.63.0 (F096's pin, Chromium 1243) and its
                         lock; the scenario scripts, each opening with what
                         it reproduces; the Chromium path overridable as
                         check.mjs's is; exit non-zero on a page error.
                         Not copied: dbg*.mjs, *.png
adapted:                 lib.rs and app.js to key, parent and
                         delete_forward; a driver scenario per example of
                         this review (Bug 6, C, D, E, F, B4.1, G)
.gitignore:              core/playground/www/pkg/,
                         core/playground/driver/node_modules/
slice:                   core/doc/slices/playground/{meta.yml,playground.md}:
                         owns core/playground/**, may depend on document
                         via its src/lib.rs; slices/README.md's table and
                         edges
toolbox rows:            build: cd core && wasm-pack build playground
                         --release --target web --out-dir www/pkg
                         serve: python3 -m http.server 8765 --bind 127.0.0.1
                         --directory core/playground/www
                         drive: cd core/playground/driver && npm ci; then
                         node core/playground/driver/<scenario>.mjs
page:                    core/doc/architecture/playground.md: what it is for
                         (reviewing the core's editing behaviour, by hand and
                         headless), how to run it, what it does not prove
                         (not the web shell; no storage or sync layer, panes
                         exchange deltas in the page; not a test suite;
                         nothing about Keep); indexed in
                         core/doc/architecture.md and core/CLAUDE.md
the member choice:       recorded in playground.md: a member, so fmt,
                         clippy and Cargo.lock cover it, as bindings/wasm
```

## Shapes rejected on the way

- **A rank per line with nesting read from position** (the third round):
  Bug 6, and a family whole only while every writer kept one sequence
  (ADR-0039 alternatives).
- **The `\n`'s character id itself as the key**: undo re-inserts the
  `\n` under a new id; a key is a value its mark restores.
- **Random keys**: two devices showing checkboxes offline would mint
  different keys, and an indent made on the losing device would lose
  its parent.
- **Keys only on lines that have nested lines**: fewer marks, but a
  split's tail, left keyless on the `\n` its item's key was minted
  from, would later mint that same key.
- **A family nested on a drop keeping its members' parent, read as a
  flattened second level**: one write, but a nested line would carry
  hidden children every later nested operation has to re-parent.
- **Outdent leaving its lower siblings under the old head**: the line
  would jump below them on screen.

## Decisions

*maintainer* is a call of 2026-09-16 or 2026-09-17; *orchestrator* the
orchestrating session's design on the maintainer's instruction; *prep*
taken in this preparation, open to veto at `roady task ready`. The
executors change none without a log entry naming who decided.

```yaml
- D1-D3, D8-D10, D13, D14, D17, carrier: as built (document.md)
- D4:  # maintainer
       as built, and renumbering stops at a number already past the new
       one (E); B4.1 an intended difference
- D5:  # maintainer
       show mints missing keys and ranks; hide orders the text and clears
       ticks, keys, parents and ranks; only out-of-order lines move
- D6:  # maintainer; as built
- D7:  # maintainer
       a join keeps the upper line's attributes, except that an upper line
       with no characters simply goes (F 5.2; any lower line prep)
- D11: # maintainer; key and parent orchestrator
       a drag carries the family by key, ticked members included; rows of
       the unchecked view; the level of the row below the gap. A line
       keeping its level writes its parent and rank; nesting a family
       writes every member, its concurrent split accepted
- D12: # maintainer; one empty line becoming one item confirmed
- D15: # maintainer; the ticked-line backspace confirmed
- D16: # maintainer; the rankless sort and tie re-ranking confirmed
       a rank orders a line among its siblings; the order above
- D18: # maintainer; the context row read by key
- D19: # orchestrator; minting from a \n's id, the unreadable and
       # shared-key reads prep
       a checklist line has a key; a nested line's parent is its head's
       key; parent then rank, always together
- D20: # maintainer (C); a return inside such a head prep
       return at the end of a head with nested lines makes its first
       nested line
- D21: # maintainer (D)
       forward delete at a checklist row's end writes nothing
- D22: # maintainer (F 5.1); checkboxes shown prep
       a return inside a line gives both halves its heading
- D23: # prep
       outdent re-parents the siblings below it; delete_checked_items makes
       a deleted head's unticked nested lines flat where it stood; a join
       or cut removing a head re-parents its nested lines to the
       survivor's head
```

# Files to Modify

`C` is `core/crates/keepclone-document`; E is the executor.

| File | E | Why |
|---|---|---|
| `C/src/model.rs` | 1 | `Line.key`, `Line.parent`, their attributes, the order, `Checklist::of` by key |
| `C/src/document.rs` | 1 | a line's key minted from its `\n` id, on the trait |
| `C/src/loro/body.rs`, `C/src/loro/document.rs` | 1 | the `key` and `parent` keys, `indent` gone; the id |
| `C/src/editor.rs`, `C/src/editor/{checklist,ranks,text,lines}.rs` | 1 | the table above, C |
| `C/src/session.rs`, `C/src/editor/text.rs` | 1 | `delete_forward` (D) |
| `C/tests/*.rs`, `C/tests/support/mod.rs` | 1, 2 | the claims below; withdrawn names replaced |
| `C/examples/state_size.rs` | 1 | keys and parents in the history |
| `doc/adr/0039-…/state-size.md` | 1 | the new numbers and verdict |
| `C/src/editor/lines.rs`, `C/src/editor/text.rs` | 2 | E, F |
| `core/playground/**`, `.gitignore`, `core/Cargo.toml`, `core/Cargo.lock` | 2 | I |
| `core/doc/slices/playground/*`, `core/doc/slices/README.md` | 2 | the slice |
| `core/doc/architecture/playground.md`, `core/doc/architecture.md`, `core/CLAUDE.md` | 2 | the page and its index lines |
| `doc/toolbox.md` | 2 | build, serve, drive rows |
| `doc/differences-from-keep.md` (new), `README.md` | 2 | H |
| `core/doc/architecture/document.md`, `core/doc/slices/document/document.md` | 2 | the specification where this round changed it, the "Changing" note removed; the file list |
| `doc/adr/0039-a-note-is-a-crdt-document-of-our-own.md`, `…/one-text.md`, `doc/adr/README.md` | 2 | `built_note`, r10 if the numbers moved, one Revisions entry for the built revision; the links to the differences page; the README row |

# Task Checklist

## Executor 1

1. **Baseline.** Read `core/CLAUDE.md`, this plan, `10-description.md`,
   `40-log.md` from "Third round: baseline". Run executor 1's gate
   lines; log what is red.
2. **The carrier.** Claims: key and parent survive a checkpoint round
   trip; two concurrent writes of either on one line converge; a `\n`
   typed beside a keyed `\n` reads no key or parent, both peer orders;
   two devices minting a key for one line mint equal keys.
3. **The order.** Claims, on bodies whose text order differs from the
   order: families read by key; every line exactly once under the
   unreadable and shared-key reads; the view, the context rows and
   every checklist rule follow it.
4. **Operations.** Each row of the table writes exactly what it says and
   no other line's key, parent or rank.
5. **C.** `a_return_at_the_end_of_an_item_with_nested_lines_nests_the_new_item_first`;
   the item's `\n` and attributes are not written.
6. **D.** `a_forward_delete_at_the_end_of_a_checklist_row_writes_nothing`,
   next item ticked and unticked; inside a row a character goes; hidden,
   at a line's end, a join.
7. **Convergence** (`tests/convergence.rs`, both peer orders): each row
   of "What two devices converge to"; Bug 6 named
   `a_nested_line_added_while_its_item_is_dragged_elsewhere_follows_the_item`.
8. **Undo** (`tests/undo.rs`): one undo of a drag, a nesting drop, a
   family indent and the X restores every key, parent and rank, on both
   devices after sync.
9. **Size** (D9). Rerun `examples/state_size.rs` with keys and parents
   in its history; replace `state-size.md`'s table and verdict. **A
   failed gate stops the task** with an escalation.
10. **Handoff** entry in `40-log.md`: what was built, deviations and who
    decided, Loro facts learned (for executor 2's traps), the size
    numbers, what is red for executor 2.

## Executor 2

1. **Baseline.** Read the handoff; run the whole done gate; log what is
   red.
2. **E.** `a_return_does_not_renumber_a_number_already_past_the_new_one`
   ("1. a / 2. b| / 4. c", Enter); "9. a" over "10. b" still counts on;
   still one automatic undo step.
3. **F.** `a_return_inside_a_heading_keeps_both_halves_headings`
   (replacing `return_mid_heading_leaves_the_head_a_heading_and_the_tail_plain`),
   `a_backspace_at_a_heading_below_an_empty_line_removes_the_empty_line`,
   `a_forward_delete_at_an_empty_line_above_a_heading_removes_the_empty_line`;
   a join onto a line with text still keeps the upper line's attributes.
4. **B4.1.** `enter_enter_backspace_after_a_numbered_item_keeps_the_later_number`:
   "1. a / 2. b| / 3. c" gives "2. b" then "4. c".
5. **I.** Move, adapt, ignore, pin, slice, rows, page. Claims: the build
   row builds; served, each kept scenario runs headless without a page
   error and prints the maintainer's expected result for Bug 6, C, D, E
   and F; `cairn arch check` reports no finding for the slice.
6. **H.** The page and its links.
7. **Docs.** `document.md`: the model with key and parent, the order,
   every changed operation and its figure, forward delete, renumbering,
   headings, what two devices converge to, the accepted anomalies (the
   family split in; the drag-sequence trap replaced), traps from the
   handoff, the D-items above; "What is deliberately not here" states
   the key. The slice page's file list. ADR-0039's `built_note`, r10 if
   the numbers moved, one Revisions entry; the README row. `cairn adr
   check` clean.
8. **Close.** Run the whole done gate; rewrite `50-result.md` in place
   (true now; every *prep* item listed for the maintainer; open
   follow-ups); propose the commit with `Closes F097`; run
   `roady task review F097`.

# Boundaries

- **No wire code**: no envelope, padding, `kind`, record id or format
  constant; a checkpoint to the horizon is F098's.
- **No blocks, no movable list, no move primitive.** The body stays one
  text. The key is a line attribute that exists only while checkboxes
  show; nothing outside the checklist reads it, and nothing mints one
  while they are hidden.
- **A drag writes attributes, never text**; text moves only in the hide,
  the D15 cut and the text operations.
- **The carrier's reading rule in `src/loro/body.rs` is not changed**;
  `key` and `parent` are two more keys on it.
- **`loro` is named only in the crate's `Cargo.toml` and `src/loro/`**;
  the playground names `keepclone-document`, never `loro`.
- **`frontend/lib/**` is untouched**, and so are
  `frontend/doc/architecture/editor.md` and `editor-screen.md`.
- **`keepclone-core`, `keepclone-storage`, `keepclone-crypto` and both
  bindings are not edited.**
- **ADR-0039's model yaml, rationale and prose are not edited** beyond
  `built_note`, r10's numbers, a Revisions entry and the links to the
  differences page; `one-text.md` gains only that link. A model
  question goes to the maintainer.
- **Executor 1 does not touch E, F, H, I or `document.md`**; executor 2
  does not change B, C or D's rules.
- **Every operation is one commit and a no-op is none**, the automatic
  marker edit excepted.
- **The playground is a developer tool**: no shell code, no storage, no
  network beyond 127.0.0.1; no page or row claims it proves what a test
  does not.

# Definition of done

Each toolchain line is spelled as its `doc/toolbox.md` row. Executor 1
runs the lines marked `1`; executor 2 runs all.

```sh
cd core && cargo fmt --check                                  # 1 clean
cd core && cargo clippy --all-targets -- -D warnings          # 1 clean
cd core && cargo test -p keepclone-document                   # 1 all green
cd core && cargo build --target wasm32-unknown-unknown \
    -p keepclone-document                                     # 1 builds
cd core && cargo run -p keepclone-document --release \
    --example state_size                                      # 1 gate: pass
cd core && wasm-pack build playground --release --target web \
    --out-dir www/pkg                                         # builds
cairn arch check                                              # no finding
cairn adr check                                               # no findings
roady task check                                              # no findings

C=core/crates/keepclone-document
cd core && cargo test -p keepclone-document -- --list 2>/dev/null \
  | grep -cE 'a_nested_line_added_while_its_item_is_dragged_elsewhere_follows_the_item|a_return_at_the_end_of_an_item_with_nested_lines_nests_the_new_item_first|a_forward_delete_at_the_end_of_a_checklist_row_writes_nothing'
    # 1: 3 or more
cd core && cargo test -p keepclone-document -- --list 2>/dev/null \
  | grep -cE 'a_return_does_not_renumber_a_number_already_past_the_new_one|a_return_inside_a_heading_keeps_both_halves_headings|a_backspace_at_a_heading_below_an_empty_line_removes_the_empty_line|a_forward_delete_at_an_empty_line_above_a_heading_removes_the_empty_line|enter_enter_backspace_after_a_numbered_item_keeps_the_later_number'
    # 5
grep -rnE 'fn (a_family_dropped_nested_on_one_device_and_flat_on_the_other_keeps_one_drag|return_mid_heading_leaves_the_head_a_heading_and_the_tail_plain)' $C/tests
    # returns nothing
grep -rnE 'LineAttribute::Indent|Indent::Nested|"indent"' $C/src
    # 1: returns nothing
grep -rnE 'BlockId|BlockKind|MovableList|\.mov\(' $C core/playground/src
    # 1: returns nothing
grep -rl "loro" core/crates core/playground --include=Cargo.toml
    # exactly core/crates/keepclone-document/Cargo.toml
grep -rlE '(^|[^:[:alnum:]_])loro::' $C/src core/playground/src | grep -v "$C/src/loro/"
    # returns nothing

D=doc/adr/0039-a-note-is-a-crdt-document-of-our-own
grep -c "key and a nested line's parent (the third" $D.md     # 0
grep -n '^built: partial' $D.md                               # one line
grep -c 'differences-from-keep.md' README.md $D.md            # 1 or more each
grep -nE 'Changing \(F097|has to write the same sequence|Nesting is positional|the line after starts with none' \
    core/doc/architecture/document.md                         # nothing
grep -c '"playwright-core": "1.63.0"' core/playground/driver/package.json   # 1
grep -cE 'playground/www/pkg|playground/driver/node_modules' .gitignore     # 2
grep -c 'core/playground' core/doc/slices/playground/meta.yml doc/toolbox.md
    # 1 or more each
git diff --stat -- frontend/lib                               # empty
```

# Risks

- **R1 — the pair rule does not hold for marks.** That two devices
  writing parent then rank on one line resolve both on the same device
  rests on the third round's observation, not Loro's source. What shows
  it: step 7's family-drag rows in both peer orders with unequal
  histories. What to do: log the verbatim result and escalate; do not
  add a register beside the carrier.
- **R2 — a shared or dangling key after concurrency** reads a line
  twice or not at all. What shows it: step 3's every-line-once claim
  over the concurrent-returns and X-against-add rows. What to do: fix
  the read, not an operation.
- **R3 — a key copied by an attribute copy.** A join, split or paste
  copying "all attributes" puts one key on two lines. What shows it:
  step 4's writes-exactly claims. What to do: copies name the attributes
  they carry.
- **R4 — the hide under keys.** Text order must be the family order, and
  undo of a hide must restore keys and parents. What shows it: the
  third round's hide tests extended with nested lines, both devices.
- **R5 — the gate moves.** Two more marks per line; 1.31x has room. What
  shows it: step 9. What to do: stop, write the numbers, escalate.
- **R6 — `cairn arch check` reads no `.rs`**; the playground's reach is
  Cargo's, and the loro greps hold the boundary.
- **R7 — the playground breaks on executor 1's model change** (it reads
  `Line.indent`). Executor 2 adapts it; executor 1 does not move it.
- **R8 — a fresh agent re-decides a D-item.** The Decisions block is
  settled; a change needs a log entry naming who decided.
