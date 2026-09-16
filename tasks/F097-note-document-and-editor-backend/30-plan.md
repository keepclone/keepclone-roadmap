# Plan — F097: give the core the note document and its editor

The third round, after the maintainer's review of the second pass on
2026-09-17. **One fresh agent executes it in one pass**, over the
uncommitted crate on `feat/F097-note-document`, and ends with the whole
done gate and `50-result.md`. The second pass's plan (three phases, the
operations table, the Loro notes, D1-D15) is in the store's history at
`chore(roadmap): review F097`; what still holds of it is restated here.

# Analysis

## What exists

The branch holds the one-text crate, uncommitted: 149 tests green
(operations 67, session 16, document 14, convergence 22, sync_surface
10, undo 20), the state-size gate passed (checkpoint 1.23x, keystroke
103 bytes), `core/doc/architecture/document.md` its specification.
Read `40-log.md` from "Second pass, Phase A" to the end before the first
edit: its Loro facts, the carrier's probes and the review are this
round's starting point.

```yaml
stays as built, confirmed by the maintainer:
  src/loro/body.rs:     the carrier: a line attribute is a mark over its \n,
                        ExpandType::None, value {value, line: <id of that \n>},
                        read per run; defaults written as values
  src/loro/{sets,tags}.rs, the registers, the sync surface: unchanged
  src/session.rs:       the pending toggle, the armed automatic edit, the
                        typing step over an injected Clock (D13), anchors (D14)
  src/marker.rs:        markers after leading spaces, the bullet, the
                        renumbering; the continuation carries the spaces
  the join rule (D7), the tick that moves nothing (D6), the D15 cut,
  the maintainer's experiment and its "x" (a known difference from Keep)
```

## What the review changes, and where it sits in the code

```yaml
order (ranks):
  there is no rank anywhere in core/: `grep -rniw rank core --include=*.rs`
    finds only MetaKey::Rank, the notes-list register
  the reference: frontend/lib/core/util/rank_between.dart and
    frontend/test/core/rank_between_test.dart (examples null/null "n",
    null/"n" "g", "n"/null "u", "m"/"n" "mn", "n"/"nb" "nan", "n"/"naz"
    "nam"; refusals of a bound ending in "a" or outside a-z, naming the
    parameter; "" means null; properties over 200 seeded insertions)
  text order is read everywhere a checklist rule needs an order:
    src/editor.rs            family(), repair_orphans(), Body
    src/model.rs             Checklist::of (text order)
    src/editor/checklist.rs  units_of(), reinsert(), drag(), append_item()
    src/editor/lines.rs      join_with_previous (rposition over text)
  the drag is a cut and reinsert: checklist.rs reinsert() over
    insert_lines/delete_lines
D12, the empty checklist:
  src/model.rs Checklist::of: `[only]` empty unchecked line reads as none
  checklist.rs append_item(): writes nothing on that body
  src/editor.rs Body::editable_len(): `lines.len() - 1`, assumes a line
  src/editor.rs delete_line_at(): the only line is emptied and reset
  src/loro/body.rs read_lines(): "" reads as one empty line
    (tests/document.rs a_blank_document_never_written_..._one_empty_line)
  src/loro/document.rs writable_body(): already adds a final \n to a body
    that does not end in one, before any body write
markers:
  src/editor/lines.rs continue_the_list(): commit 1 is the return AND the
    leading spaces, commit 2 the marker, so the armed backspace leaves the
    spaces; split_line() on a marker-only line deletes from
    `start + marker.spaces`, keeping them
4.1:  src/editor/text.rs split_attributes(): every line after the head gets
      Line::default(), so a nested item's return is flat
4.2:  checklist.rs drag(): a family moves among family units only and its
      head is forced Flat
4.3:  checklist.rs indent(): refuses a line whose family is longer than one
4.4:  model.rs Checklist::of: a checked nested item names its parent, and
      the checked section has no entry for an unticked parent
remove:
  src/editor.rs delete_line_at(): the last line goes by deleting the \n
    ABOVE it and re-giving that line its attributes, so the X writes a
    neighbour; insert_lines() after the last line re-assigns the last
    line's attributes the same way
  lines.rs join_with_previous(): a checked flat line joins the checked
    line above, a checked nested line outdents
```

## Loro facts this round leans on

```yaml
one key, one \n, two concurrent writes: resolve to one value, Lamport then
  peer (40-log.md, "Step 3"; tests/convergence.rs)
a commit's operations take consecutive Lamport numbers from one base:
  Loro's change model; not probed in this task. The family-drag claim
  (R1) is what shows whether it holds for marks
undo re-inserts deleted text under new ids and restores its marks: the
  carrier's one-\n rule reads them (document.md trap)
```

# Implementation Strategy

```text
CD  the crate after this round

  rank       rank_between(prev, next) -> Result<String, RankError>  NEW
  model      Line gains rank; Checklist in rank order, with context
             entries; Note.lines may be empty
  document   trait unchanged in shape; a line attribute can be a rank
  editor     one order (Body::order) read by every checklist rule
  marker     unchanged
  session    unchanged, except what the editor's edits change
  loro/      body.rs: the rank key; "" reads as no lines
```

**Ranks are ADR-0015's.** `src/rank.rs` ports `rankBetween` line for
line: alphabet `a`-`z`, `None` and `""` as no bound, a bound ending in
`a` or outside the alphabet refused with a `RankError` naming the
parameter and the rank, no returned rank ending in `a`. It is public, so
the facade can order the notes list with it later. Its tests are the
Dart file's, examples and refusals verbatim, properties over a seeded
generator.

**A rank is a line attribute on the same carrier** (key `rank`,
`ExpandType::None`, value `{value: "<rank>", line: "<id>"}`). A line
without a rank is written as the value `""`, never as an unmark, per the
carrier's rule. A
stored value that `rank.rs` would refuse as a bound reads as no rank, so
nothing malformed ever reaches `rank_between`. `Line.rank` is
`Option<String>`.

**The checklist's order is one function, and every checklist rule reads
it.** `Body` gains the order: text indices sorted by (effective rank,
text index), a line's effective rank being its own, else that of the
nearest ranked line above it in text order, else `""`. So a line without
a rank sorts right after the line before it, and the order is total and
the same on every device. Family, orphan repair, the view, the drag's
units, D15's "item above", indent's "line above" and a return's "next
item" all read this order while checkboxes show. **Indices on the API
stay text indices**; only their order changes. While checkboxes are
hidden nothing reads a rank.

**Minting.** A rank between two neighbours in the order is
`rank_between` of their ranks. Where the two tie (concurrent mints on
two devices give equal ranks), the operation also re-ranks the tied
lines, in order, between the last rank below them and the first rank
above, in the same commit.

**The operations that change** (the rest of the second pass's table
stands):

| Behaviour | Operation | Rule this round |
|---|---|---|
| show checkboxes | `show_checkboxes()` | sets the register and, in the same commit, gives every line without a rank one between its neighbours in the order; the visible order does not change. A body of one empty line becomes one empty item; an empty body stays empty |
| hide checkboxes | `hide_checkboxes(delete_checked)` | one commit: checked lines deleted if asked; the lines moved so text order is the order; every tick, indent and rank cleared; the register cleared. A note already in order moves no line |
| the checked section | `checklist()` | both sections in the order. Before a checked nested line whose parent is unticked, the checked section holds that parent once as an entry with `context: true`, per run of such lines under that parent; the parent also stands in the unchecked section. Where a context entry is tapped is the shell's |
| return, checkboxes shown | `split_line(at)` | the head keeps its attributes; the new line is unchecked, no heading, **the head's indent** (4.1), a rank between the head and its successor in the order. At offset 0 of a non-empty item the empty line goes above with the item's indent and a rank between the item's predecessor and the item. A pasted `\n` does the same for each line it makes |
| return, checkboxes hidden | `split_line(at)` | unchanged: the tail starts with none |
| return on a marked line | `split_line` + automatic commit | commit 1: the return alone. Commit 2, automatic: the leading spaces, the next marker, the renumbering. The armed backspace takes commit 2 back and leaves an empty line |
| return on a line of only spaces and a marker | `split_line` | deletes the spaces and the marker, inserts no line; the caret at the line's start |
| drag by the handle | `drag(line, gap)` | an unticked line carries its family in the order, ticked members included (D11), and aims at every gap of the unchecked view outside its own family. **Level** (4.2): the head takes the level of the unticked line below the gap, flat at the end; nested members stay nested. **Place**: new ranks between a lower and an upper bound in the order: for a nested landing the unticked line above the gap; for a flat landing the last member, ticked ones included, of that line's family; the upper bound is the next line in the order that is not moved. **Writes**: the rank of every member, head first in order, as consecutive writes with nothing between them and none skipped, then the head's indent, always, changed or not (corrected in execution: see `40-log.md`, "R1"), then any re-ranking of tied neighbours. **No text is written.** A drop into its own gap writes nothing |
| indent | `indent(line)` | a flat, unticked line whose nearest flat line above it in the order exists and is unticked, **its nested lines or not** (4.3); one write, the head's indent. The first item writes nothing |
| backspace at a line start, checkboxes shown | `join_with_previous(line)` | a **ticked** line, flat or nested, empty or not: nothing. An unticked nested line: outdents. An unticked flat line: the item above it in the unchecked view (the order); when that item is the line above in text order, a join (the survivor takes the first line's attributes, rank included), otherwise the D15 cut |
| the X on an item | `delete_line(line)` | deletes each family member's characters and **its own** `\n`, in either mode, and writes no other line's text or attribute. The last item leaves an empty body |
| `+ List item` / "add item" | `append_item()` | an empty unticked flat line with a rank after the last unticked line in the order, inserted in text right after that line (at the body's end on an empty body); caret at it. Only while checkboxes show |
| uncheck all, delete checked items | as built | `delete_checked_items` may leave an empty body |

**The body may be empty.** Every line ends in its own `\n`, the last
included, so the body is either `""` or ends in `\n`. `read_lines` of
`""` is no lines, `Note.lines` may be empty, `plaintext()` is `""` and
`is_empty()` holds. **Whole-line writes touch only their own lines**:
deleting the last line deletes its characters and its own `\n`;
inserting after the last line inserts after the final `\n`, at the
body's end; neither re-writes the line above. A caret still stands at
most before the final `\n` (at 0 in an empty body). With checkboxes
hidden an empty body is an empty note: a character typed, a return or a
paste writes the final `\n` first (`writable_body`), in the same commit.
`LoroDocument::new()` keeps writing `"\n"`: a new note is one empty
line. Characters after the last `\n` (the only item's `\n` deleted on
one device while typed into on the other) read as a last line with no
attributes, and the next body write adds its `\n`.

**Hiding moves text, and nothing else does except the D15 cut.** The
hide's move is cut and reinsert of the lines out of place, with their
marks and attributes (the second pass's `reinsert`, which the drag no
longer uses). Its concurrent anomaly, an edit to a moved line landing
at the old place, is accepted (ADR-0039).

## Shapes rejected on the way

- **Cut and reinsert for the drag** (the second pass): duplicates under
  concurrent drags and leaves an edit behind; Keep does neither
  (ADR-0039 r18, alternatives).
- **A movable list, or a line id beside the text**: the structure whose
  undo broke (r13), for what a rank gives without it.
- **Ranks minted lazily on the first drag**, as the Flutter tree did:
  the maintainer chose show-time minting; a lazy first drag would write
  every line's rank, so two first drags would write unequal sets.
- **Keeping ranks through a hide**: stale ranks would meet text-mode
  edits whose new lines carry none, and a concurrent drag's ranks would
  reorder, on the next show, lines the user had arranged as text.
  Clearing them lets show start from the text.
- **The context row computed in the shell**: parentage is positional in
  the core's order; a shell recomputing it is the rule written twice.
- **"No items" as one rankless empty line**: "no items" and "one empty
  item" would differ by an absent attribute; the maintainer asked for a
  body with no lines.

## Decisions

*maintainer* marks a call made on 2026-09-16 or 2026-09-17; *prep* one
taken in preparation, open to veto at `roady task ready`. The executor
changes none without a log entry saying who decided.

```yaml
- D1:  loro "=1.16.0"; yrs only after a failed gate, escalated
- D2:  labels and attachments add-wins, tagged keys, as built
- D2a: an attachment's reference is its add's value, as built
- D3:  payload generation stays 1
- D4:  # maintainer
       markers are text after leading spaces; "* " becomes "• ", "- " and
       "N. " stay; return continues with the spaces and the next marker,
       spaces and marker being the automatic commit; the backspace right
       after, or a return on a line of only spaces and a marker, removes
       spaces and marker and leaves an empty line. Not while checkboxes show
- D5:  # maintainer; clearing ranks prep
       show_checkboxes is a register; showing mints missing ranks; hiding
       orders the text, clears ticks, indents and ranks, optionally
       deleting checked lines first, one commit
- D6:  # maintainer
       a tick sets `checked` and moves nothing; the checked section is a
       view in the order; a checked line is not draggable; ticking a flat
       line ticks its family
- D7:  # maintainer
       a join keeps the first line's attributes; characters merge across
       lines; Keep's dropped "x" is a known difference, accepted for now
- D8:  updated_at is the newest change's timestamp
- D9:  # maintainer
       checkpoint <= 4x the body's UTF-8, keystroke delta <= 512 bytes
- D10: plaintext() only
- D11: # maintainer
       a drag carries the family, ticked members included; it rewrites
       ranks and the head's level, never text; the head takes the level of
       the unticked line below its landing gap (4.2)
- D12: # maintainer; one empty line becoming one item on show prep
       registers LWW by Lamport then peer. An empty checklist is an empty
       body; "add item" creates the first item
- D13: # maintainer
       typing grouped; the session's group, injected clock, 1000 ms from
       the step's first edit; an automatic edit a step of its own
- D14: # maintainer
       carets cross an import as anchors
- D15: # maintainer; the ticked-line rule prep beyond Keep's empty item
       backspace at an unticked flat item's start joins the item above in
       the unchecked view, as a cut across other lines; a ticked line's
       writes nothing; an unticked nested line outdents
- D16: # maintainer; tie re-ranking and the rankless sort prep
       every line carries a rank while checkboxes show; ADR-0015's
       function, ported to src/rank.rs (prep: this crate); the order is
       (effective rank, text index)
- D17: # maintainer
       the X removes the family's own characters and newlines and writes
       no other line
- D18: # maintainer; the entry's shape prep
       a ticked nested line under an unticked parent follows a context
       entry for that parent in the checked section
- carrier: # maintainer
       a mark on the \n whose value names that \n, as built
```

# Files to Modify

`C` is `core/crates/keepclone-document`.

| File | Why it changes |
|---|---|
| `C/src/rank.rs` (new) | the port of `rankBetween`, `RankError` |
| `C/src/lib.rs` | `pub mod rank`; re-exports |
| `C/src/model.rs` | `Line.rank`, `LineAttribute::Rank`, `ChecklistItem.context`, `Checklist::of` over the order, no D12 special case; `Note.lines` may be empty |
| `C/src/editor.rs` | `Body::order`, rank minting and tie re-ranking, `family`/`repair_orphans` in the order, an empty body, `delete_line_at`/`insert_lines` touching only their own lines |
| `C/src/editor/checklist.rs` | show, hide, drag over ranks, indent (4.3), append_item, delete_line |
| `C/src/editor/lines.rs` | return in checklist mode (4.1), markers ending with their spaces, `join_with_previous` over the order and the ticked line |
| `C/src/editor/text.rs` | `split_attributes` in checklist mode; a paste's new lines |
| `C/src/loro/body.rs` | the `rank` key and its value, the refused-rank read, `""` as no lines, characters after the last `\n` |
| `C/src/loro/document.rs` | only if the empty body needs it beyond `writable_body` |
| `C/src/session.rs` | only where an editor change reaches it (the armed backspace, `backspace` on an empty body) |
| `C/tests/*.rs`, `C/tests/support/mod.rs` | the changed rows rewritten, the new claims; a `rank.rs` test file |
| `C/examples/state_size.rs` | ranks in the history (show, drags); rerun |
| `core/doc/architecture/document.md` | the rank model, the order, every changed operation, the empty body, the markers, the context entry, the anomalies list, the D-items, a trap per Loro fact learned |
| `core/doc/slices/document/document.md` | `src/rank.rs` in the file list |
| `doc/adr/0039-…/state-size.md` | the new numbers and verdict |
| `doc/adr/0039-a-note-is-a-crdt-document-of-our-own.md` | `built_note` (the revision built), r10 if the numbers move, one Revisions entry |
| `doc/adr/0015-ordering-via-rank-strings.md` | `binds` gains `core/crates/keepclone-document/src/rank.rs` once it exists |
| `doc/adr/README.md` | the 0039 row |

# Task Checklist

1. **Baseline.** Read `core/CLAUDE.md`, this plan, `10-description.md`,
   and `40-log.md` from "Second pass, Phase A". Run the done gate before
   the first edit and log what is red (the new test names and greps).
2. **`rank.rs`.** Claim: every example, refusal and property of
   `rank_between_test.dart` holds for the port.
3. **The rank on the carrier.** Claims: a rank survives a checkpoint
   round trip; two concurrent rank writes on one line converge to one; a
   `\n` typed concurrently beside a ranked `\n` reads no rank, both peer
   orders; a refused value reads as no rank.
4. **The order and the view.** Claims: with checkboxes shown, the view,
   family, orphan repair and every checklist rule follow the order, on a
   body whose text order differs from it; a line without a rank sorts
   right after the line before it in text; showing checkboxes mints the
   missing ranks and leaves the view as it was; 4.4's context entry
   appears once per run under an unticked parent and never for a ticked
   parent.
5. **The drag over ranks, and 4.2.** Claims: a drag changes no character
   of the body; a family lands whole; the level rule of D11 on each kind
   of gap the description names; a ticked member of the family above a
   flat landing stays under its parent; a drop into its own gap writes
   nothing; one undo restores every rank and level, on both devices.
6. **4.1, append.** Claims: return at the end and at offset 0 of a nested
   item gives a nested unticked item next to it in the order; "add item"
   lands after the last unticked item in the order; a mint between tied
   ranks re-ranks the tie and orders the new line where it was asked.
7. **4.3.** Claims: indenting a flat item with children nests the family
   under the item above; the first item, or one under a ticked flat line,
   writes nothing.
8. **Backspace and the X.** Claims: a backspace at the start of a ticked
   line, empty or not, flat or nested, writes nothing; an empty unticked
   item still joins the item above; the join/cut choice follows the
   order; the X writes no line outside the family, the last line
   included.
9. **The empty body.** Claims: every public operation on an empty body
   either writes nothing or writes the final `\n` first, and none
   panics; the last item removed gives no lines and no items; "add item"
   then gives one; with checkboxes hidden, typing into an empty body
   gives that text as one line; show and hide on an empty body write
   only the register.
10. **Hide.** Claims: after a drag, hide leaves the text in the order,
    every tick, indent and rank cleared, one commit, one undo step that
    restores the order and the ranks; hide on an ordered note moves no
    line.
11. **Markers.** Claims: the description's `"  * hello\n  * "` example,
    for both the armed backspace and the return; the numbered
    continuation and its renumbering still undo as one automatic step;
    `* milk` is still three undo steps.
12. **Convergence** (`tests/convergence.rs`, both peer orders, both
    arrival orders). Claims:
    - `the_same_item_dragged_to_two_places_offline_comes_out_once`: one
      copy, its family whole, at the same place on both
    - `an_edit_follows_an_item_dragged_on_the_other_device`, and the
      same with the drag and the edit on swapped devices: the edit's
      characters in the item at its new place
    - `hiding_checkboxes_after_a_drag_elsewhere_orders_the_text_by_rank`:
      a drag on one, sync, hide on the other, sync: both hold the same
      text in the dragged order
    - two returns on the same item on two devices: converge, the order
      total, and a later return between the tied lines works
    - the only item removed on one while typed into on the other: both
      read the typed characters as one line
    - the X on one while the line above is ticked on the other: the tick
      stands
    - the withdrawn anomaly tests
      (`the_same_line_dragged_to_two_places_offline_converges`,
      `a_drag_lands_and_a_concurrent_edit_of_the_line_stays_at_the_old_place`)
      replaced, not kept beside the new ones
13. **The size** (D9). Rerun `examples/state_size.rs` with ranks in its
    history; replace `state-size.md`'s table and verdict. **A failed gate
    stops the task** with an escalation.
14. **Docs and records.** `document.md` rewritten where this round
    changed it: the model and the order, each changed operation and its
    figure, the empty body, the markers, the context entry, undo of a
    hide, "What two devices converge to" and the accepted anomalies (the
    drag's two gone; the hide's move, the concurrent `\n` written into an
    empty body, and Keep's dropped "x" added), the D-items as above, a
    `trap:` block for each Loro fact this round learns. The slice page's
    file list. ADR-0015's `binds`. ADR-0039's `built_note` and, if the
    numbers moved, r10, with one Revisions entry; the README row.
    `cairn adr check` clean.
15. **Close.** Run the whole done gate; rewrite `50-result.md` in place
    (what is true now, every *prep* item listed for the maintainer, the
    open follow-ups: forward delete, a whole line selected from its
    start); propose the commit with `Closes F097`.

# Boundaries

- **No wire code**: no envelope, padding, `kind`, record id or format
  constant; a checkpoint to the horizon is F098's.
- **No movable list, no block identity, no id per line, no move
  primitive.** A drag writes ranks and levels, never text; text moves
  only in the hide, the D15 cut and the text operations.
- **Nothing reads a rank while checkboxes are hidden**, and no
  operation mints one then.
- **The carrier's reading rule in `src/loro/body.rs` is not changed**;
  the rank is one more key on it.
- **`loro` is named only in the crate's `Cargo.toml` and `src/loro/`.**
- **`frontend/lib/**` is untouched**, and so are
  `frontend/doc/architecture/editor.md` and `editor-screen.md`.
- **`keepclone-core`, `keepclone-storage`, `keepclone-crypto` and both
  bindings are not edited**; the rank function lives in this crate.
- **ADR-0039's model yaml, rationale and prose are not edited** beyond
  `built_note`, r10's numbers and a Revisions entry; ADR-0015 gains a
  `binds` line and nothing else; `one-text.md` and the design notes are
  not edited. A model question goes to the maintainer.
- **The sets and registers stay as built.**
- **No forward delete and no change to a whole-line deletion's
  attributes** (open follow-ups, not this round).
- **Every operation is one commit and a no-op is none**, the automatic
  marker edit excepted.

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
grep -c 'pub fn rank_between' $C/src/rank.rs                  # 1
cd core && cargo test -p keepclone-document -- --list 2>/dev/null \
    | grep -cE 'the_same_item_dragged_to_two_places_offline_comes_out_once|an_edit_follows_an_item_dragged_on_the_other_device|hiding_checkboxes_after_a_drag_elsewhere_orders_the_text_by_rank|a_line_joined_away_keeps_the_characters_typed_into_it_elsewhere'
    # 4 or more (the edit claim may be two tests)
grep -rnE 'fn (the_same_line_dragged_to_two_places_offline_converges|a_drag_lands_and_a_concurrent_edit_of_the_line_stays_at_the_old_place|a_body_of_one_empty_line_reads_as_a_checklist_with_no_items|the_backspace_after_a_continued_dash_leaves_the_leading_spaces_alone)' $C/tests
    # returns nothing
grep -rnE 'BlockId|BlockKind|block_fields|MovableList|\.mov\(' $C
    # returns nothing
grep -rl "loro" core/crates --include=Cargo.toml
    # exactly core/crates/keepclone-document/Cargo.toml
grep -rlE '(^|[^:[:alnum:]_])loro::' $C/src | grep -v "$C/src/loro/"
    # returns nothing

D=doc/adr/0039-a-note-is-a-crdt-document-of-our-own
grep -c 'line ranks and the drag over them' $D.md             # 0
grep -n '^built: partial' $D.md                               # one line
cairn adr for $C/src/rank.rs | grep -c ADR-0015               # 1
grep -nE 'one empty unchecked line|the spaces kept|a drag cuts and reinserts' \
    core/doc/architecture/document.md                         # nothing
grep -c 'src/rank.rs' core/doc/slices/document/document.md    # 1
git diff --stat -- frontend/lib                               # empty
```

# Risks

- **R1 — a family dragged on two devices comes out split.** Per-line
  last-writer-wins resolves each member's rank separately; the members
  stay together only if both drags write the same shape, so every
  member's rank wins on the same device. What shows it: step 12's first
  row, in both peer orders, with a family of three. What to do: hold the
  write shape (every member, head first, consecutive, none skipped, the
  indent after); if it still splits, stop and escalate. Do not add a
  family id.
- **R2 — an empty body reaches code that assumes a line.** `Body`,
  `line_at`, `editable_len` and the session's backspace index into
  `lines`. What shows it: step 9's every-operation claim. What to do:
  guard at `Body`, not per operation.
- **R3 — text indices and the order get mixed.** Most existing tests
  build notes whose text order is the order, so a rule reading text
  order passes them. What shows it: each checklist claim of steps 4-8 is
  also checked on a body after a drag. What to do: read the order
  through one `Body` function and nowhere else.
- **R4 — undo of a hide.** It moves text and clears ranks in one step;
  Loro's undo re-inserts the moved lines under new ids. What shows it:
  step 10's undo claim, on both devices. What to do: the carrier's
  one-`\n` rule is what restores them; if a rank reads wrong after the
  undo, log the probe and escalate rather than change the reading rule.
- **R5 — the gate moves.** A rank mark per line and the show's writes
  add bytes; 1.23x has room under 4x. What shows it: step 13. What to
  do: stop, write the numbers, escalate.
- **R6 — `cairn arch check` reads no `.rs` imports** (F096); the grep
  lines hold the boundary.
- **R7 — a fresh agent re-decides a D-item.** The Decisions block is
  settled; a change needs a log entry naming who decided.
