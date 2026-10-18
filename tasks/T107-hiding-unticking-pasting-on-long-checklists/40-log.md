# Log: T107

2026-10-18 lead: the preparer's signal (a rewritten tick moves onto
the line a concurrent return made) is filed as B237; T107 takes option
B, the lead's decision, open to veto.
- 2026-10-18 lead: ready on option B (V11), the lead's decision, open to veto. Waits for a core slot.
- 2026-10-18 lead: executor starts in agent2 from f435e901.

## Execution (agent2, branch test/T107-long-checklist-cost from f435e901)

Under a lead: the lead's brief took over the status changes (no roady
status command), the commit (permission given, the task branch only)
and the store commit (git, limited to this directory).

Assumptions, checked against the tree at f435e901 before the first
edit:

- `write_line_attributes` and `LineWrite { Set, MintKey }` as T072 left
  them: held (`document.rs` 117-127 and 297-314, `loro/document.rs`
  596-615).
- `split_attributes` has two callers: held (`text.rs` 53 `insert_text`,
  `lines.rs` 92 `split`).
- `delete_lines` callers: held (hide's `delete_where`,
  `move_into_order`, `delete_line`, `lines.rs` `cut_onto`, `content.rs`
  `replace_gap`); `insert_lines`: held (`move_into_order`,
  `append_item`, `content.rs`).
- `Placement::write_placed`/`write_reranked*` from `checklist.rs`,
  `text.rs`, `lines.rs`: held.
- No `Document` implementor but `LoroDocument` and test doubles: held
  (`Recording` in `tests/support` is the only double).

Baseline at f435e901, `cargo test --no-fail-fast`: 2,034 passed, 0
failed, 64 ignored (the 64 include the new ignored measurement).

Before, release, the measurement against the base editor (1,478 s on
a shared host; load printed per arm, 4-23):

```text
arm (load)                 250        1,000        2,000
hide, in order (12.7)     302 ms    5,628 ms    30,852 ms
hide, reversed (4.0)      890 ms   34,564 ms   122,976 ms
hide, with delete (7.5)   241 ms    8,532 ms    38,699 ms
untick all (23.1)          63 ms      917 ms     3,913 ms
paste, checklist (21.9)   449 ms    8,209 ms    29,284 ms
paste, plain note (18.2)   38 ms      591 ms     2,404 ms
```

How the plan's equivalence claims are held (a change of means, not of
claim): the plan names `Recording`'s `written()` lists. Those record
line attributes only, and a hide also cuts, inserts and marks text. So
the new test file has its own double, `Tracing`, that records every
write primitive (text, marks, attributes, the register, commits) and,
like `Recording`, does not override the batch. Each scenario's trace
was recorded from the base editor into a file under
`tests/hide_untick_paste_in_one_read/` (29 files) and is compared line
for line; the same scenario through `LoroDocument`'s batch must make
the same `operations_since` and lines. `Recording` and its assertions
are untouched.

How the references were recorded on the base: the source changes were
committed aside, `core/crates/keepclone-document/src` restored from
f435e901 (checked with `git diff --stat f435e901`: empty), the new test
file run (it writes a missing reference and fails), run again (32
passed; the three read counts failed, 30/114, 9/33 and 38/134 reads at
8/32 lines), then the branch rebuilt as two commits: the tests and
references on the base editor, then the change.

Additions the plan did not list, inside its Boundaries:

- `give_attributes` makes its writes as one batch (same writes; its
  other callers read less).
- The return at the end of an item (`lines.rs` `split`) batches its
  MintKey, tick and placement, since `tick_like` and `place_after` now
  return writes.
- `Placement::writes` gives placed then re-ranked writes as a list.

First after-run: hide reversed 2,000/1,000 was 3.5-3.8x and paste into a
checklist 3.2x, over the plan's bound of 3. Split with a timing double
(a temporary arm in the measurement file, removed): the editor's own
work in a reversed hide was 76 then 333 ms; the cause was
`RichText::len` (a character count) summed per move. Read the lengths
once: 8 then 30 ms. What is left is Loro's: `delete_text` 193 then
820 ms (1,999 calls at 2,000), the commit 97 then 396 ms; the paste's
commit 50 then 231 ms, its batch 22 then 45 ms. The plan's Risks say to
report this as a finding, not to work around it here.

Mutations, each on the new test file, each reverted:

- hide without its closing pass (return after the first batch): red,
  the race test: `"new" reads ticked after the hide`. The race test is
  green on the base editor, which re-read per line.
- `writable_body` by `len_utf16`: red, the final-newline test and 13
  others (out of bound on astral text).
- hide's writes from the last line up: red, 5 hide references
  (`hide_keyless_ties: the writes moved`).
- a moved line's heading left unwritten: red, `hide_reversed`,
  `hide_with_delete_reversed`.
- a moved line taken to inherit bold: red, 3 moving-hide references.
- the paste's last line keyed from its own `\n`: red, 4 paste
  references and the return inside an item.
- `delete_lines` from the first line up: red, the cross, Delete ticked
  items, hide with delete, and the hide read count.
- `LoroDocument`'s batch made in reverse: red, 19 scenarios, on the
  operations comparison (`the batch made other operations than the
  writes one by one`).
- The read counts: red on the base editor (above).

Branch tip 21ec17db: caa51523 (tests, measurement, references, toolbox
row) and 21ec17db (the change, `document.md`, the toolbox note).

- 2026-10-18 lead: the 2,000/1,000 bound is read on this crate's own code (now linear); the Loro remainder (hide reversed 3.7x) is filed as T120, milestone none; the lead's decision, open to veto.
