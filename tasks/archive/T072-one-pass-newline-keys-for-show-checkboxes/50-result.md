# Result: T072

## Commit

Committed on `refactor/T072-one-pass-newline-keys-for-show-checkboxes`,
three commits over `8c044ab8`, tip `dd978bfe`:

```text
test(editor): measure what showing checkboxes costs on a long note
refactor(editor): let a document make a batch of line attributes at once
refactor(editor): show checkboxes in one read of the body

  ... Closes T072
```

## Summary

`show_checkboxes` wrote each line's key and placement one call at a
time, and each call read the whole body again (five reads per keyless
line). It now builds the list of writes from its one `Body` read and
hands it to one `Document::write_line_attributes` call, in the
sequence the calls had one by one (per flat line its key where missing,
then its placement; then the nested runs). `LoroDocument` makes the
batch after one `writable_body` and one scan for every `\n`'s position.
The trait's default makes the calls one by one and is the reference
the batch is held to.

**The deltas are equal operation for operation, not byte for byte.**
Two exports of the same writes are not the same bytes even on the
per-line path alone (a mark value's map entries are encoded in no
fixed order; `40-log.md`). The tests compare
`LoroDocument::operations_since`, a new inherent method that spells
the peers and then each operation with its maps sorted. Review round 1
accepted this, having found the per-line path's bytes differ 20 times
out of 20 against itself; the plan is corrected and says so.

The equivalence tests take both sides' writes from the one list the
show builds, so the list's order is pinned by a test of its own: the
sequence `Recording` records on a body with keyless flat lines either
side of a nested run, which the per-line show of `97197a79` passes.

```text
release, median of 5, keyless note x 80 characters, load ~1.6
lines     before       after     ratio
  250      32.8 ms      3.1 ms    10x
1,000     470.0 ms     13.2 ms    36x    gate: at least 5x
2,000   1,832.8 ms     27.9 ms    66x
2,000 / 1,000:  3.9x before, 2.1x after     gate: at most 3x
```

## Changes

```yaml
core/crates/keepclone-document/src/document.rs:
  LineWrite {Set(line, attribute), MintKey(line)};
  Document::write_line_attributes with its contract (and the one case
  where a batch succeeds and the calls one by one fail) and its
  per-line default
core/crates/keepclone-document/src/lib.rs:        exports LineWrite
core/crates/keepclone-document/src/loro/document.rs:
  the override (one writable_body, one scan, then per write the minted
  key where asked and one mark); mark_newline, shared with
  set_line_attribute, whose effect is unchanged; newline_positions;
  LoroDocument::operations_since, for tests
core/crates/keepclone-document/src/loro/operations.rs:
  new: a delta's peers, then its operations spelled with map entries
  sorted, and why
core/crates/keepclone-document/src/loro/mod.rs:   the module line
core/crates/keepclone-document/src/editor/checklist.rs:
  show_checkboxes builds the writes (heads_to_place,
  children_to_place) and makes one call; its doc says why
core/crates/keepclone-document/tests/show_checkboxes_in_one_pass.rs:
  new: the batch against the per-line default (Recording) on keyless,
  keyed-unranked, tied, nested, no-final-\n and non-ASCII bodies; the
  show's write sequence; a ranked body writes the register alone; an
  empty batch writes nothing on a body missing its final \n; one undo
  step
core/crates/keepclone-document/tests/show_checkboxes_cost.rs:
  new, ignored: the measurement
core/doc/architecture/document.md:
  two traps: "Showing checkboxes writes in one batch, in the per-line
  sequence" (with the numbers) and "Two exports of the same writes
  need not be the same bytes"
doc/toolbox.md:                                   the measurement's row
```

Untouched, as the Boundaries say: `loro/body.rs`, `tests/support`
(`Recording` has no override), every other operation's per-line calls,
`spread`/`unranked_runs`/`ranks.rs`, every existing assertion, the
wire, the bindings, the shell.

## Tests

- Baseline at `97197a79`: fmt and clippy clean; `cargo test` 1440
  passed, 0 failed, 53 ignored.
- Tip `dd978bfe`, rebased on `8c044ab8`: fmt and clippy clean;
  `cargo test` 1455 passed, 0 failed, 54 ignored (the new main's tests
  included).
- Every new claim was seen red: against a broken override (reordered,
  a write dropped, byte positions, no `writable_body`, a commit per
  write, an empty batch that writes, the empty-batch guard removed)
  and a broken builder (keys sorted first, nested runs first);
  `40-log.md` has which test caught which.
- The plan's grep lines: 0; 2 lines; empty diff; the toolbox row.
- No device step; host cargo only.

## Documentation

`core/doc/architecture/document.md` carries both traps and the numbers
(read back by `cairn context` on `editor/checklist.rs` and
`loro/operations.rs`); `doc/toolbox.md` the measurement's row. The
Checkboxes yaml is unchanged. No ADR: ADR-0039 r6's one trait holds,
and the default keeps any other implementor valid.

## Findings

- **A delta's bytes vary run to run for the same operations.**
  `loro/body.rs` `attribute_value` builds `{value, line}` and
  `{parent, rank}` in a std `HashMap`; Loro encodes the entries in its
  own hash map's order, which follows insertion. Convergence is
  unaffected, and sealed bytes differ per nonce anyway; what it costs
  is byte comparison of deltas, checkpoints or stored rows in tests
  and tools. A `BTreeMap` there (and a look at whether Loro's own map
  then encodes in a fixed order) would settle it; outside T072's
  Boundaries. Low impact.
- **B193 is wider than a one-line note**, as B193 already says: any
  body whose first keyless line in the order is the last line with no
  `\n`. The batch stops the failure incidentally (it writes the `\n`
  first); nothing here claims or tests it.

## Follow-up

- T107 (hide, untick, paste in one read) can use the same
  `write_line_attributes`.
