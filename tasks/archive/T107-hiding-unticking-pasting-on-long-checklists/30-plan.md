# Plan: T107, hide, untick and paste in a bounded number of reads

Core only, one crate: `keepclone-document`, plus
`core/doc/architecture/document.md` and `doc/toolbox.md`. No message,
no binding, no shell, no wire change. Host cargo only.

## The race: option B, the lead's decision (2026-10-18)

A line-attribute write can hand the line's old value to another line
(`10-description.md`, Context, probed). A batch decided from one read
cannot see that, so on such a document no batch makes today's
operations. Today's hide is itself wrong in one of the two orders.
The read-rule bug itself is B237, which T107 does not fix and does not
depend on.

| # | Option | For | Against |
| --- | --- | --- | --- |
| A, rejected | Fix the read rule first (B237); T107 depends on it | T107's equivalence then holds on every document | The fix's shape is unknown (`loro/body.rs`, on every read); T107 waits on an unprepared task |
| **B, taken** | Hide ends with one more read, and a second batch for any line still holding a tick, key or placement, until a read finds none. Untick all and the paste decide from one read | Outside the race nothing a person sees or any operation hide makes changes; inside it hide ends clean, as it promises; no dependency | On a race-disturbed document hide's operations differ from today's (fewer, or in another order); the bug stays in Untick all and the paste until B237 |
| C, rejected | One read each, no closing pass | Simplest | On the forward layout, hide leaves the revealed tick (today it cleans it): a regression in v2.1 |

## Open to veto

| # | Default taken | Why | The other choice |
| --- | --- | --- | --- |
| 1 | One task; the paste is not split off | Same mechanism and the same equivalence tests; one review | The paste first, alone, as the keystroke path |
| 2 | `move_into_order` takes each moved line's content and the text positions from its one `Body` read, and inserts at a line start with no inherited marks, without a read | Moves change no other line's text; at a line start the inherited marks are always none | A batched text move: a new trait method, for one caller |
| 3 | `writable_body` decides from the body's last character, not the whole body | Every text write materialises the body today, so a cut-and-reinsert per moved line stays quadratic without it; same effect, also cheaper per keystroke | Leave it; `move_into_order` stays quadratic in moved lines |
| 4 | A moved line with a heading keeps one read for its heading write | Keeps the operation order (text, marks, heading per line); headings in a checklist are rare | Defer the heading writes after all moves: same state, another operation order |
| 5 | `delete_lines` computes every range from one read | Hide's "delete ticked" goes through it; it deletes from the last line, so the ranges are those of one read; same operations | Leave it per line: hide with delete stays quadratic |
| 6 | The paste takes its keys from one `newline_keys()` read after the insert, as `LineWrite::Set` | The insert has written the final `\n`, so every line has its `\n`; no new `LineWrite` variant | A `LineWrite::DeriveKey` variant for the tail's derived key |
| 7 | A paste into a plain note is in scope | Same function (`split_attributes`, hidden branch), and the commonest long paste | Checklist pastes only |
| 8 | One ignored file, six arms, one toolbox row; gate by ratios | T072's form; the host is shared, so absolute figures move | Absolute milliseconds |
| 9 | Equal "operation for operation", not byte for byte | Bytes differ run to run on one peer (T072, T109) | Byte equality after T109 |
| 10 | A counting test in `cargo test` holds the bounded-read claim | `doc/toolbox.md`: a timing claim is held in the suite by a test that counts work | Only the ignored measurement guards it |
| V11 | Hide ends with a re-read and a second batch until no line holds a tick, key or placement | The lead's decision; options A and C rejected (above) | A: wait for B237; C: no closing pass |

## Analysis

What each operation reads today (`488d77c4`):

```yaml
uncheck_all (checklist.rs 274-286):
  1 lines(); per ticked line set_line_attribute: writable_body
  (to_string) + newline_position (to_string, scan): 2 reads a line
hide_checkboxes (checklist.rs 114-131):
  delete_where: 1 lines(); delete_lines: a Body::read per line
  move_into_order, per moved line:
    lines()                       1 read
    delete_lines: Body::read      1 read; delete_text: writable_body
    insert_lines: Body::read      1 read
      insert_pieces: Body::read   1 read; insert_text, set_mark per
                                  marked piece: writable_body each
      give_attributes: Body::read 1 read; a heading write: 2 reads
  attribute pass: 1 lines(); per line give_attributes: Body::read,
    then up to 4 set_line_attribute: 2 reads each
split_attributes (text.rs 111-156), after the insert:
  hidden: per made line give_attributes: 1 read (+ 2 a write)
  shown, above the item: per new line mint_key (3 reads), tick_like
    (2 when ticked); place_before: 2 reads per placement
  shown, anywhere else: give_attributes on the line; per new line
    newline_key (1), start_fresh (1 + 2 per write, key always);
    place_after: 2 reads per placement
```

Facts the plan stands on:

- **A mark moves no character**, so `\n` positions hold across a
  batch (T072). The only text write in an attribute batch is
  `writable_body`'s missing final `\n`, before the first mark.
- **uncheck_all already decides from one read**, so its batch is the
  same writes on every document.
- **hide's and the paste's per-line path re-reads between lines.** On
  a document no race disturbed, no write changes another line's read,
  so decisions from one read equal those re-reads. On a disturbed one
  they do not (the signal).
- **move_into_order moves each line once**, and a whole-line cut or
  insert at a line start changes no other line's text or marks; the
  inserted line's `\n` is new and reads no attribute.
- **delete_lines deletes from the last line up**, so each range is
  the one a single read gives; the largest index is validated first
  both ways.
- **After `insert_text` the body ends in `\n`** (`writable_body`), so
  `newline_keys()` covers every line the paste made.
- `Recording` (`tests/support/mod.rs`) has no override of
  `write_line_attributes`: it is the per-line reference.

## Implementation Strategy

Build each operation's writes as one `Vec<LineWrite>` from one read,
in the order the per-line calls make them today, and hand it to one
`write_line_attributes`. No new trait method, no new `LineWrite`
variant.

```yaml
uncheck_all:      [Set(line, Checked(false)) per ticked line]
hide:             delete_where (delete_lines from one read);
                  move_into_order (below); one Body::read; per line in
                  text order the attributes of text_mode(line) that
                  differ, in Line::attributes() order; one batch; then
                  the closing pass (V11): read again and batch, for
                  every line still holding a tick, key or placement,
                  the writes that clear it, until a read finds none;
                  then the register
move_into_order:  one Body::read: content = text_mode(lines[moved]);
                  positions from the read's line lengths, kept in step
                  with each cut and insert; per moved line today's
                  delete_text, insert_text, set_mark per piece, then
                  the heading write if any
paste, hidden:    one Body::read after the insert; per made line the
                  writes give_attributes would make
paste, above:     per new line MintKey, Set(Checked(true)) if the item
                  is ticked; then the placement's writes
paste, elsewhere: the line's give_attributes writes; per new line
                  heading and tick where they differ, then
                  Set(Key(newline_keys()[..])), the tail's key derived
                  as today; then the placement's writes
Placement:        a method giving its placed and re-ranked writes as
                  a list (shifted), beside write_placed and
                  write_reranked*, which stay for the other callers
writable_body:    appends the \n when the last character is not one,
                  read by position, not by to_string
```

A helper that turns (current line, wanted line) into its `LineWrite`s
serves `give_attributes` and the batches alike, so the "only what
differs" rule is written once.

Why the closing pass terminates: every write in it gives one
`(\n, key)` pair a default, and that newest mark covers the `\n` from
then on, so a pair written once never reads a value again. On a
document no race disturbed the first re-read finds nothing.

Rejected on the way:

```yaml
a batched text move in the trait:
  one caller; the trait (ADR-0039 r6) grows for it
heading writes after all moves:
  same state, different operation order
caching \n positions inside LoroDocument:
  state to invalidate on every write, import and undo (T072)
a faster longest_ascending:
  it must pick the same lines to stay; quadratic in integers only
```

## Files to Modify

```yaml
core/crates/keepclone-document/src/editor/checklist.rs:
  uncheck_all, hide_checkboxes (list, closing pass), move_into_order
  (content and positions from its read); docs say why (one read)
core/crates/keepclone-document/src/editor.rs:
  the (current, wanted) -> writes helper under give_attributes;
  delete_lines from one read; an insert at a known line start with
  no inherited marks, for move_into_order
core/crates/keepclone-document/src/editor/text.rs:
  split_attributes builds one list; start_fresh, tick_like,
  place_before, place_after give writes (split_line's return still
  makes today's operations)
core/crates/keepclone-document/src/editor/lines.rs:
  only if place_after's or tick_like's shape changes for split
core/crates/keepclone-document/src/editor/ranks.rs:
  Placement gives its writes as a list
core/crates/keepclone-document/src/loro/document.rs:
  writable_body from the last character
core/crates/keepclone-document/tests/ (a new file):
  the claims below
core/crates/keepclone-document/tests/long_checklist_cost.rs:
  new, #[ignore]d, the measurement
core/doc/architecture/document.md:
  the batch trap widened to hide, untick and paste, with the numbers;
  "The other checklist loops ... write one line at a time" made true;
  the carrier section's "The one case it misreads is two anomalies at
  once" corrected by the probed case, naming B237
doc/toolbox.md:
  the measurement's row
```

## Task Checklist

1. Baseline at the starting commit: the core gate green; the
   measurement written against today's code and run; figures to
   `40-log.md` as "before", with the load.
2. The claims as tests, each seen red against a break of the code it
   guards (the executor picks the break), and the ones about today's
   behaviour seen green against the starting commit's editor:
   - each operation's attribute and placement writes, as `Recording`
     records them, are the starting commit's, in order, on: keyless
     and keyed lines, ticked and unticked, headings, a nested run,
     tied ranks, non-ASCII text, a last line with no `\n`
   - through `LoroDocument` and through `Recording`, each operation
     makes the same operations (`operations_since`) and the same
     lines: hide (in order; out of order; with delete), Untick all,
     a paste above, inside and at the end of an item, a paste into a
     plain note, a return at the end and inside an item
   - a hide that moves lines makes the starting commit's operations,
     marks and headings on moved lines included
   - `delete_lines`' other callers (the cross on an item, Delete
     ticked items, `write_content`) make the starting commit's
     operations
   - `writable_body` appends the `\n` exactly when the last character
     is not one, an astral last character included
   - after a concurrent return beside a ticked line (both probed
     layouts: at the start of the next line and at the end of the
     ticked one), hide ends with no stray tick, and no line reads a
     key or a placement, in both peer orders (V11); seen red against
     hide without its closing pass
   - each operation is one undo step, and its undo gives the lines
     back
   - the number of reads each operation makes through the trait does
     not grow with the lines it changes (lines without headings)
3. `Placement`'s list, the shared writes helper, `delete_lines`.
4. `writable_body`.
5. `uncheck_all`; `split_attributes` and its helpers.
6. `move_into_order`; hide's list; the closing pass (V11).
7. The measurement "after"; both figures to `40-log.md` and
   `50-result.md`, the after figures onto `document.md`.
8. `document.md` and the toolbox row.
9. The done gate.

## Boundaries

- **Nothing outside `core/crates/keepclone-document/`** but
  `core/doc/architecture/document.md` and `doc/toolbox.md`. No change
  to `keepclone-core`, the bindings, generated code or `mobile/`.
- **No trait change**: no new `Document` method, no new `LineWrite`
  variant; `write_line_attributes`' default and override keep their
  behaviour.
- **`loro/body.rs` is not touched**: the read rule is the filed bug's,
  not this task's.
- **Today's operation sequence** on every document no race disturbed,
  for hide, Untick all, the paste, the return, and every caller of a
  changed helper (`delete_lines`, `place_before`, `place_after`,
  `tick_like`, `give_attributes`). Do not group writes by attribute.
- **`longest_ascending` unchanged**: the lines that stay are today's.
- **Their own per-line loops stay** in `set_checked`,
  `untick_items_holding_unticked_rows`, `drag`, `indent`, `outdent`,
  `append_item`, `as_one_item`, `delete_checked_items`' orphan loop,
  `write_content` and the joins; a helper they call may read less,
  with the same operations.
- **`set_line_attribute`, `newline_key`, `newline_keys`** keep their
  behaviour; `writable_body`'s effect is unchanged, only how it reads.
- **One commit per operation**, as today; the bullet's second commit
  after a paste is untouched.
- **`Recording` gets no override**; the existing `written()`
  assertions stay.
- **No existing test's assertion changes.** One that fails is the
  signal showing up: stop and report it.
- **No caching** of positions or lines across operations.

## Definition of done

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo test --release -p keepclone-document \
    --test long_checklist_cost -- --ignored --nocapture \
    --test-threads=1
```

The measurement, before (step 1) and after, release, median of five,
lines of 80 characters, 250 / 1,000 / 2,000 lines, one arm each:

```yaml
hide, in order:      keyed, ranked, every other line ticked
hide, reversed:      the order the reverse of the text: all but one
                     line move
hide, with delete:   every other line ticked, delete_checked
untick all:          every line ticked
paste, checklist:    n lines pasted at the end of a one-item checklist
paste, plain note:   n lines pasted into a one-line note
```

Fails if, after the change, any arm's 1,000-line figure is not at
least 5 times lower than before, or its 2,000-line figure is more
than 3 times its 1,000-line one. Note the load beside each run; re-run
a pair before and after under the same load if a ratio is near its
bound.

Assumptions about the tree, to check before the first edit:

- `write_line_attributes` and `LineWrite { Set, MintKey }` are as
  T072 left them, in `document.rs` and `loro/document.rs`.
- `split_attributes` has two callers: `insert_text` and
  `lines.rs` `split`.
- `delete_lines` has four callers (hide's `delete_where`,
  `move_into_order`, `delete_line`, `lines.rs`) plus `content.rs`;
  `insert_lines` is used by `move_into_order`, `append_item` and
  `content.rs`.
- `Placement::write_placed`/`write_reranked*` are called from
  `checklist.rs`, `text.rs` and `lines.rs`.
- No `Document` implementor other than `LoroDocument` and the test
  doubles in `tests/support`.

## Risks

- **A different sequence for the same state.** Would show as the
  `Recording` sequence or the operations failing while the lines read
  equal. The fix is the build order, never loosening the comparison.
- **Content from the one read differing from a re-read** (marks of a
  moved line, a line with no final `\n`): would show in the moved-line
  operations test.
- **`writable_body` by position on astral text** (event against
  Unicode positions, `document.md`): would show in its test.
- **Loro's own per-operation cost, or `longest_ascending`, not
  constant**: would show as a 2,000/1,000 ratio over 3, likeliest on
  "hide, reversed". Then split the after figure (our reads, Loro's
  text writes, the integer work) and report it: a finding, not a
  workaround here.
- **The closing pass writing on an undisturbed document**: would
  show in the operations tests, which run hide on undisturbed
  documents only.
