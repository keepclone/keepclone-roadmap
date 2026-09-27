# Plan: T072, mint newline keys in one pass when checkboxes are shown

Core only, one crate: `keepclone-document`. No message, no binding,
no shell, no wire change. Host cargo only: no Android or wasm target,
no emulator step.

## Analysis

What a show costs today (`5bd312a6`):

```yaml
editor/checklist.rs show_checkboxes:
  1 set_meta(ShowCheckboxes, true)
  2 Body::read            one lines() read (to_delta), fine
  3 per unranked run of the heads, per line in it:
      key_of -> mint_key  newline_key(line)            1 read
                          set_line_attribute(Key)      2 reads
      place_line          set_line_attribute(Placement) 2 reads
  4 per line, per unranked run of its children:
      place_line          set_line_attribute(Placement) 2 reads
  5 finish -> one commit, one undo step
loro/document.rs:
  newline_position(body, line)  body.to_string(); count every \n;
                                newline_of scans to the line's \n
  writable_body()               body.to_string(); appends the last
                                line's \n when characters stand after
                                the final one
  set_line_attribute            writable_body + newline_position +
                                character_id + one mark
  newline_key                   newline_position + minted_key
```

So a keyless note of n lines of c characters materialises the body
5n times: quadratic, and every read is the whole body.

Facts the plan stands on:

- **Every write list is known from the one `Body` read in step 2.**
  Step 4 reads `body.key(above)` from that read, and a line has
  children only when the order already held its key, so no placement
  names a key minted in step 3. `spread` and `unranked_runs` read only
  the `Body`.
- **A mark moves no character**, so the Unicode position of every `\n`
  is the same before and after any number of line-attribute writes;
  `newline_position` already relies on that between two calls.
- **The only text write in the path is `writable_body`'s `\n`**, made
  by the first `set_line_attribute` of the show, before that write's
  mark, and only when the last line has no `\n` (read_lines counts the
  characters after the final `\n` as a line; `loro/body.rs` `finish`).
  A later `newline_key` for that last line mints from that `\n`. A
  show that writes no attribute appends nothing.
- **Loro turns an identical call sequence into an identical op
  sequence**: `mark_with_txn` (1.16.0) skips a mark whose value the
  range already holds, the same way on either path, and op counters
  follow the call order. The delta another device receives is that
  sequence. *Corrected in execution:* the sequence, yes; the bytes, no.
  The same writes made twice on one peer from one stored state export
  deltas of equal length and different bytes, because a line
  attribute's value is a map built from a std `HashMap`
  (`loro/body.rs` `attribute_value`) and Loro encodes its entries in
  the order its own hash map yields them (`40-log.md`). So equality is
  checked operation by operation, never byte for byte.
- `Recording` (`tests/support/mod.rs`) overrides every method it
  records through, and the crate has no other `Document` implementor
  than `LoroDocument`.

## Implementation Strategy

**Batch the writes, not only the minting** (this answers the open
question the task was filed with). Minting from `newline_keys()` alone
removes one read of five and stays quadratic.

One new `Document` method, with a default:

```rust
/// One line-attribute write of a batch.
pub enum LineWrite {
    /// Gives `line` the attribute's value, as `set_line_attribute`.
    Set(usize, LineAttribute),
    /// Gives `line` the key its `\n` mints, as `newline_key` then
    /// `set_line_attribute(line, Key(Some(..)))`.
    MintKey(usize),
}

/// The writes, in order, with exactly the effect of making each call
/// one by one; an error stops the batch where it occurs. The default
/// makes the calls one by one; an implementation may read the body
/// once for the whole batch. Writes nothing for an empty batch.
fn write_line_attributes(&mut self, writes: &[LineWrite])
    -> Result<(), DocumentError>;
```

`LoroDocument` overrides it: for a non-empty batch, `writable_body`
once, then the position of every `\n` in one scan, then per write in
order the key minted at its `\n` where asked and the one mark, the
same mark `set_line_attribute` makes (a shared private helper for
"mark this `\n`" keeps the two identical). `show_checkboxes` builds
the whole list from its `Body` (the heads' runs, each line's
`MintKey` where it holds no key then its `Set(Placement)`; then the
nested runs' placements), and makes one call, then `finish`.

The default is the per-line reference: a document double that does not
override it (`Recording`) runs today's calls, so it is what the
one-pass path is held to, and `Recording`'s existing record of which
line got which attribute keeps working.

Rejected on the way:

```yaml
keys from newline_keys(), plain Set writes:
  a last line with no \n has no key until the first write appends it;
  needs a second, per-line path for that line
a trait method that ends the body in its \n, then newline_keys():
  two methods, and the carrier's repair exposed to the editor
keys first, then placements:
  the same state, a different op order, so a different delta on the
  wire; forbidden here
caching \n positions inside LoroDocument:
  state to invalidate on every text write, import and undo
```

## Files to Modify

```yaml
core/crates/keepclone-document/src/document.rs:
  LineWrite; Document::write_line_attributes with its default and its
  contract (what it expects, returns, and on error)
core/crates/keepclone-document/src/lib.rs:
  export LineWrite beside Document
core/crates/keepclone-document/src/loro/document.rs:
  the override; the shared "mark this \n" helper;
  LoroDocument::operations_since, inherent, for the tests (added in
  execution, 40-log.md)
core/crates/keepclone-document/src/loro/operations.rs, loro/mod.rs:
  new: a delta's operations spelled with every map's entries sorted
  (added in execution)
core/crates/keepclone-document/src/editor/checklist.rs:
  show_checkboxes builds the list and makes one call; its doc says
  why (one read of the body)
core/crates/keepclone-document/tests/ (checklist.rs or a file of its
own):
  the equivalence claims below
core/crates/keepclone-document/tests/show_checkboxes_cost.rs:
  new, #[ignore]d, the measurement
core/doc/architecture/document.md:
  a heading stating the claim, with a trap block binding
  editor/checklist.rs and loro/document.rs, and the numbers; the
  Checkboxes yaml unchanged in substance
doc/toolbox.md:
  the measurement's row
```

## Task Checklist

1. Baseline: the core gate green at the starting commit; the
   measurement test written against today's code and run; its figures
   go to `40-log.md` as "before".
2. `LineWrite` and `write_line_attributes` with the per-line default.
3. The equivalence claims as tests, each seen red against a broken
   override (for instance one that reorders or drops a write):
   - on each document below, a show through `LoroDocument` and one
     through the per-line default, from the same bytes and peer,
     export the same operations in the same sequence
     (`operations_since`; not the same bytes, see the corrected fact
     above) and read the same lines:
     keyless lines; keyed but unranked lines; lines tied on one rank;
     an unranked run under a keyed line; a multi-line body whose last
     line has no `\n`; a body with non-ASCII text before the `\n`s
     (positions are Unicode, `character_id` converts to event
     indices)
   - a show on a body where every line is ranked writes the register
     alone: no `\n` and no mark. *Corrected in execution:* not "on a
     body whose last `\n` is missing too": the line after the last
     `\n` has no `\n` to carry a rank, so such a body always has an
     unranked line and the show always writes
   - showing checkboxes is still one undo step, and the undo leaves
     the lines as they were
4. The `LoroDocument` override.
5. `show_checkboxes` on the batch.
6. The measurement "after"; both figures into `40-log.md` and
   `50-result.md`, the after figures and the shape onto `document.md`.
7. `document.md` heading and trap; the toolbox row.
8. The done gate.

## Boundaries

- **Nothing outside `core/crates/keepclone-document/`**, apart from
  `core/doc/architecture/document.md` and `doc/toolbox.md`. No change
  to `keepclone-core`, `messages.rs`, the bindings, generated code or
  `mobile/`. The delta, the snapshot and every reply are unchanged, so
  nothing on the wire moves.
- **The write sequence is today's**: per line of a heads' run, its key
  (where missing) then its placement, runs in `unranked_runs` order;
  then the nested runs in today's loop order. `set_meta` stays before
  it. Do not group keys apart from placements.
- **`set_line_attribute`, `newline_key` and `newline_keys` keep their
  behaviour and their Loro implementations' effect.** They are the
  per-line reference and every other operation's path. Extracting the
  shared mark step out of `set_line_attribute` is allowed; changing
  what it marks is not.
- **The carrier is not touched**: `loro/body.rs` (value encoding,
  `minted_key`, `read_lines`, `newline_of`) stays as it is.
- **Only `show_checkboxes` moves to the batch.** `mint_key`, `key_of`,
  `place_line`, `writable`, `append_item`, `indent`, `outdent`,
  `drag`, `as_one_item`, the paste in `editor/text.rs`,
  `hide_checkboxes`, `uncheck_all` and `delete_checked_items` keep
  their per-line calls (the quadratic ones are findings, filed apart).
- **`spread`, `unranked_runs` and `editor/ranks.rs` unchanged**: the
  ranks written are the ranks written today.
- **One commit**: `write_line_attributes` never commits; the show ends
  in `finish` as today, so it stays one undo step and one change.
- **`tests/support/mod.rs` `Recording` is not given an override**: it
  is the per-line reference the equivalence claims compare against,
  and the existing `writes_of`/`written()` assertions stay as they are.
- **No existing test's assertion changes.** No ADR changes: ADR-0039
  r6's one trait holds, and the default keeps any other implementor
  valid.
- **No caching of `\n` positions** in `LoroDocument` between calls.

## Definition of done

```sh
cd core && cargo fmt --check                                  # clean
cd core && cargo clippy --all-targets -- -D warnings          # clean
cd core && cargo test                                         # green
cd core && cargo test --release -p keepclone-document \
    --test show_checkboxes_cost -- --ignored --nocapture \
    --test-threads=1
# before (step 1) and after, 250 / 1,000 / 2,000 lines x 80 characters,
# keyless (a note that never showed checkboxes): the 1,000-line figure
# at least 5x lower than before; the 2,000-line figure at most 3x the
# 1,000-line one
sed -n '/^pub fn show_checkboxes/,/^}/p' \
    core/crates/keepclone-document/src/editor/checklist.rs \
    | grep -c -e key_of -e place_line -e set_line_attribute \
      -e newline_key                                          # 0
grep -n "fn write_line_attributes" \
    core/crates/keepclone-document/src/document.rs \
    core/crates/keepclone-document/src/loro/document.rs     # 2 lines
git diff --stat <starting commit> -- core/crates/keepclone-core \
    core/bindings \
    mobile core/crates/keepclone-document/src/loro/body.rs \
    core/crates/keepclone-document/tests/support             # empty
grep -n "show_checkboxes_cost" doc/toolbox.md               # the row
```

The equivalence and undo claims of step 3 are in the `cargo test`
line, each seen red first (`40-log.md` says against what).

## Open to veto

The maintainer is away; each row is a default this preparation took.

| # | Default taken | Alternative |
| --- | --- | --- |
| 1 | Batch the writes, not only the minting | Minting from `newline_keys()` alone: a fifth of the reads, still quadratic |
| 2 | One trait method with a per-line default, `write_line_attributes(&[LineWrite])`, the key minted inside after the body's last `\n` is written | Plain writes keyed from `newline_keys()` plus a fallback for a last line with no `\n`; or a trait method that repairs the `\n` first, then `newline_keys()` |
| 3 | Today's op sequence exactly, so the delta is byte-identical | Keys first, placements after: same state, different delta |
| 4 | Only `show_checkboxes` changes; the other quadratic loops are findings | Fold `hide_checkboxes`, `uncheck_all`, the paste into this task |
| 5 | The measurement is committed: an ignored test in `keepclone-document`, a toolbox row, numbers on `document.md` | A scratch test as in T068 (the reviewer cannot rerun it); an arm in `editor_write_cost` (measures storage too) |
| 6 | Gate by ratios (≥5× at 1,000 lines; 2,000 ≤ 3× 1,000), not by milliseconds | Absolute figures, which move with the host |
| 7 | A body of one line with no `\n` fails to show today (`NoSuchLine` from `newline_key` before any write appended the `\n`); the batch appends first, so it no longer fails. T072 claims and tests nothing about it: filed apart | Pin it here with a test and a doc line |

## Risks

- **A different delta for the same state.** Would show as the byte
  comparison of step 3 failing while the lines read equal. The fix is
  the call order, never loosening the comparison to the lines.
- **Positions drifting inside the batch** (a mark shifting what
  `to_string` returns, or event against Unicode indices on non-ASCII
  text): would show as a mark on the wrong `\n`, caught by the
  non-ASCII case.
- **Loro's own per-mark cost is not constant.** Would show as the
  2,000-line figure above 3× the 1,000-line one after this change. Then
  the executor splits the after-figure (our reads against the marks
  and the commit) and reports it; a cost inside Loro is a finding, not
  something to work around here.
- **A test double silently taking the fast path** would make the
  equivalence compare the override with itself; the claim holds only
  while the reference runs the per-line default, which the boundary on
  `Recording` keeps.
