# Log: T072

Branch `refactor/T072-one-pass-newline-keys-for-show-checkboxes`, cut
from `97197a79` (main).

## Baseline, at 97197a79, before any edit

```yaml
cargo fmt --check:                           clean
cargo clippy --all-targets -- -D warnings:   clean
cargo test --no-fail-fast:                   1440 passed, 0 failed,
                                             53 ignored
gate line, show_checkboxes's per-line calls: 3 (key_of, place_line x2)
```

The measurement (`tests/show_checkboxes_cost.rs`) was written against
the code at `97197a79` and run before any edit. Release,
`--test-threads=1`, median of 5, keyless note, 80 characters a line:

```text
               before #1           before #2           after #1          after #2
               load 7.5 -> 6.5     load 1.65 -> 1.63   load 2.0          load 1.5
  250 lines      39.54 ms            32.76 ms            3.19 ms           3.13 ms
1,000 lines     583.49 ms           470.04 ms           13.18 ms          13.15 ms
2,000 lines   2,280.28 ms         1,832.84 ms           28.68 ms          27.89 ms
```

"before #2" was taken with `editor/checklist.rs` of `97197a79` put
back in the tree for one run (the rest of the branch leaves the
per-line path as it was), so that a before and an after were measured
under the same load; the file was restored straight after. The gate
reads the pair #2: 1,000 lines 470.04 / 13.15 = 35.7x (at least 5x);
2,000 over 1,000 after 27.89 / 13.15 = 2.12x (at most 3x; 3.9x before).
Neither is near its bound, so no repeat was needed.

## The plan's byte-identity fact is false

The first run of the equivalence tests compared `export_delta` bytes
and failed on every case. A probe (a scratch unit test, removed) ran
the *per-line* writes twice on one peer from one stored state:
deltas of equal length (313 bytes), different bytes; the decoded
operations (`export_json_updates`) identical apart from the order of
a map value's entries: `{"line": .., "value": ..}` in one,
`{"value": .., "line": ..}` in the other. `loro/body.rs`
`attribute_value` builds the mark value from a std `HashMap`, whose
seed differs per map, and Loro 1.16.0 encodes a map's entries in the
order its own hash map yields them. So no implementation can export
the same bytes as the per-line reference, which cannot export the
same bytes as itself.

What was done, inside the crate and without touching `body.rs`:

- `loro/operations.rs` (new) spells a delta's operations, one line
  each, change id, Lamport, timestamp and dependencies included, with
  every map's entries sorted; `LoroDocument::operations_since(version)`
  (inherent, like `export_snapshot`) returns it. The tests compare that,
  which pins the same operations in the same order, and the lines.
- The plan's fact, its step 3 wording and its Files list are corrected
  in `30-plan.md`, each marked "corrected in execution".
- The acceptance criterion says "byte for byte"; what holds, and is
  tested, is "operation for operation". That is for the reviewer to
  accept or to send back: the other way to keep the words is to make
  the encoding deterministic in `body.rs` (a `BTreeMap`), which the
  Boundaries forbid here. Filed as a finding in `50-result.md`.

Tests cannot name `loro` (the crate manifest says only `src/loro/` may),
which is why the spelling lives in the crate and not in the test.

## A claim of step 3 that cannot be set up

"A show on a body where every line is ranked writes the register
alone, on a body whose last `\n` is missing too": the characters after
the last `\n` have no `\n` to carry a rank, so such a body always has
an unranked line and the show always writes it. The test written for
it failed by writing a key and a placement on that line (the B193 case,
which the batch now shows where the per-line path fails with
`NoSuchLine`). Dropped; the ranked case with its final `\n` stays.
The override's empty-batch guard is therefore observable only as the
"no mark" half, which is what that test is seen red against.

## Seen red

Each break was made in `loro/document.rs`'s override alone, run with
`cargo test -p keepclone-document --test show_checkboxes_in_one_pass`,
and reverted:

```yaml
keys sorted before placements:        the 6 equivalence tests red
the last write dropped:               the 6 equivalence tests red
byte positions for the \n (char_indices):
                                      the non-ASCII test red only
self.body() in place of writable_body:
                                      the last-line-without-\n test red
                                      (NoSuchLine)
a commit after every write:           the undo-step test red only; the
                                      operations stay equal because
                                      Loro merges the commits into one
                                      change (merge interval 0)
an empty batch minting line 0's key:  the register-alone test red only
```

## Also

- A spread error in the nested runs now returns before any line write,
  where it returned after the heads' writes were made and pending. The
  register is written first either way (B193's open question). Not a
  claimed behaviour; noted for the reviewer.
- `editor/checklist.rs`'s module doc has a line over 80 columns at
  `97197a79` (line 6); left as it was.

## Done gate, at the tip

```yaml
cargo fmt --check:                           clean
cargo clippy --all-targets -- -D warnings:   clean
cargo test --no-fail-fast:                   1448 passed, 0 failed,
                                             54 ignored (+8 tests, +1
                                             ignored measurement)
measurement:                                 above, pair #2
show_checkboxes grep count:                  0
fn write_line_attributes:                    2 lines (document.rs,
                                             loro/document.rs)
git diff --stat 97197a79 -- keepclone-core, bindings, mobile,
  loro/body.rs, tests/support:               empty
show_checkboxes_cost in doc/toolbox.md:      the row (line 178)
```

Tip: `f35ded0a`.
