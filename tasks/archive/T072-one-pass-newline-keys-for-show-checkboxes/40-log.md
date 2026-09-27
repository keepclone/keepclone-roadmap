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

## Review round 1 (on f35ded0a)

Fresh reviewer, detached worktree at `f35ded0a`; every mutation
reverted, the probe test deleted, the tree clean at the end.

### Gate, re-run

```yaml
cargo fmt --check:                         clean
cargo clippy --all-targets -- -D warnings: clean
cargo test --no-fail-fast:                 1448 passed, 0 failed,
                                           54 ignored
measurement (load average ~30, one run each way):
  override compiled out:  250 95.7 ms, 1,000 1,380.3 ms, 2,000 6,328.0 ms
  at the tip:             250 13.0 ms, 1,000    69.2 ms, 2,000    90.6 ms
  1,000-line ratio 20x (gate >= 5x); 2,000 / 1,000 = 1.3x (gate <= 3x)
boundary diff --stat (core, bindings, mobile, body.rs, tests/support):
                                           empty
```

Under that load `keystroke_over_a_session` (keepclone-core) failed
once on its 2x timing bound and passed on the next full run; it does
not reach the show.

### The deviation: operation-identical, accepted

Own evidence, a scratch test on the per-line path (`Recording`, so the
trait default) run twice from the same stored bytes on `AUTHOR`:
20 of 20 pairs exported deltas of equal length and different bytes,
with `operations_since` equal in every pair. One-pass against per-line:
367 bytes each, bytes unequal, operations equal. So "byte for byte"
cannot hold even for the reference against itself; the claim is true.

Is `operations_since` a faithful equivalence? Yes for what ADR-0039
and ADR-0040 need (every peer holds the same state after the same
deltas), and stronger than that:

- It spells every op of every change with change id, Lamport,
  timestamp and deps, and each op's container and counter. A Loro
  document's state is a function of its op set, so equal lists give
  equal documents, and a peer merging either delta merges the same
  ops. Checked: a third peer that made its own concurrent show and
  imported the one-pass delta or the per-line delta read equal lines.
- Order is pinned, not only membership: the op counter and the
  change's Lamport are what Loro resolves two marks of one key on one
  line by, so an order difference that changes a concurrent merge
  changes the spelling. Change boundaries are not observable (merge
  interval 0 folds the commits of one second into one change), which
  is why the commit-per-write mutation needs the undo test.
- Sorting a map's entries loses nothing: keys are unique and unordered.
  `other => {other:?}` on an op carrying a nested map would spell it
  in hash order, which can only make a comparison fail, never pass.
- One gap (nit 2 below): the change id is spelled as the JSON schema
  gives it, `14@0`, where `0` is an index into `schema.peers`, which is
  not spelled. Two deltas made on different peers could compare equal.
  Harmless here: both copies are opened on `AUTHOR` by construction.

A `BTreeMap` in `attribute_value` is worth filing, at low impact: the
bytes are sealed with a fresh nonce before they leave the device, so
nothing on the wire or the server can compare them; it buys byte
comparison in tests and tools only (Findings to file).

### Write order, re-derived

```yaml
97197a79, per line:     set_meta; per heads' run (unranked_runs order):
                        spread, then per line key_of (from the one Body
                        read) then place_line; then per `above` in text
                        order, per children's run: spread, per line
                        place_line with parent = body.key(above)
f35ded0a, the list:     the same loops, MintKey where body.key(line) is
                        None, then Set(Placement); nested after heads;
                        parents read from the same Body, so none names
                        a key minted in the list
override:               writable_body once (the final \n, before any
                        mark), one scan, then per write in list order
                        minted_key at that \n where MintKey, one mark
commit:                 none in the batch; finish commits once
```

Checked empirically, not only on paper: the spelled operations and
lines of a show through `LoroDocument` at the tip, and through the
same with `editor/checklist.rs` of `97197a79` put back for one run
(the per-line calls on `LoroDocument` itself), were identical, file
for file, on six documents (keyless; keyed-unranked; tied ranks; a
nested run with flat keyless lines after it; a last line without its
`\n`; non-ASCII). Positions: a mark moves no character; `writable_body`
runs before the scan, so the appended `\n` is in `newlines` and a key
minted for the last line comes from it, as in the per-line path where
the first `set_line_attribute` appended it before the later
`newline_key` read.

A spread error returning before any line write: before, the heads'
runs ranked so far sat pending with the register; now the register
sits pending alone. In both cases `Session::run` returns the error
without a commit and the next edit's commit carries whatever is
pending, register included, into its own undo step and delta. The
difference is fewer stray placements riding on an unrelated edit:
better, not visible in practice (it needs a rank `rank_between`
refuses, i.e. a malformed rank from another device), and not atomic
either way (the register write is the pre-existing half, B193's open
question).

### Mutations

```yaml
override: keys sorted first:                the 6 equivalence tests
override: last write dropped:               the 6 equivalence tests,
                                            checklist, convergence
                                            (51 red)
override: char_indices (bytes) for the \n:  the non-ASCII test only
override: self.body() for writable_body:    the last-line-without-\n
                                            test only
override: a commit after every write:       the undo-step test only
override: empty-batch guard removed:        nothing
override: empty batch mints line 0's key:   ranked-lines-register-alone;
                                            checklist's two empty-body
                                            tests
override compiled out (#[cfg(any())]),
  LoroDocument on the per-line default:     nothing in cargo test
                                            (clippy's dead_code on the
                                            helpers, incidentally); the
                                            ignored measurement only
builder (checklist.rs): keys sorted first:  nothing (whole suite green)
builder: nested runs before the heads:      nothing (whole suite green)
```

### Defects

1. **The write sequence the show builds is pinned by nothing.**
   `tests/show_checkboxes_in_one_pass.rs:48-52`: the reference
   `per_line` runs the tip's `editor::show_checkboxes`, so both sides
   take their list from the same `heads_to_place`/`children_to_place`
   (`editor/checklist.rs:36-37`); the tests hold the override to the
   trait default and never the list to the sequence of `97197a79`.
   The only test of the show's sequence
   (`checklist.rs` `showing_checkboxes_writes_a_key_and_a_placement_on_each_unranked_line`)
   has one line, where keys-first and key-then-placement coincide.
   Failing scenario: a builder that groups every `MintKey` first, or
   puts the nested placements first, gives the same state and a
   different delta on every other device, the exact thing the
   Boundaries forbid, and the 1,448 tests stay green (both mutations
   above). The tip itself is right (the dump above), so this is an
   unguarded property, not a wrong output.
2. **The override's empty-batch contract is untested.** No test calls
   `write_line_attributes(&[])` on a `LoroDocument` whose last line has
   no `\n`; through `show_checkboxes` that call cannot happen (the
   `40-log.md` note above), so removing the guard stays green. The
   trait doc (`document.rs:256`) promises it.
3. **The trait doc overclaims "exactly the effect"**
   (`document.rs:252`): when the first write is `MintKey` of a last
   line with no `\n`, the default fails `NoSuchLine` (its
   `newline_key` reads before any write appended the `\n`) and the
   override succeeds. Veto 7 keeps B193 out of scope, but the contract
   should not state an equivalence the one implementation breaks.

Not a defect, recorded: nothing automated fails if `LoroDocument`
quietly makes the batch one call at a time (mutation above); only the
ignored measurement sees it, as veto 5 and 6 chose. A cheap guard would
have to pin B193's success, which veto 7 filed apart.

### Doc nits

1. `core/doc/architecture/document.md:1046`: "the paste) still write
   one line at a time": "still" reads as narration against the batch;
   "write one line at a time" says the same.
2. `loro/operations.rs:23-26`: the header says "the change's id"; it is
   the schema's peer index and counter. Spell `schema.peers` once (or
   map the index back to the peer) so the spelling is what it says.
3. The two traps follow `doc/architecture/traps/schema.yml` (heading as
   a claim, a `trap:` block with `binds`, prose after) and read back
   through `cairn context`; both are true as written, including "the
   batch keeps the sequence the writes had one by one" (verified by the
   dump, not by a test: defect 1). The toolbox row's command is the
   one run above and the guard admitted it; its heading and link run
   past 80 columns as every row heading on that page does. No
   "now"/"used to"/"no longer" in any added line.

Boundaries hold: nothing outside `keepclone-document` but
`document.md` and `toolbox.md`; `body.rs` and `tests/support`
untouched; `Recording` has no override; only `show_checkboxes` calls
the batch; `set_line_attribute` differs only by the extracted
`mark_newline`, `newline_key`/`newline_keys` unchanged; no `\n`
positions cached; no existing assertion touched.
`operations_since` is `pub` on the crate's API and says only tests read
it; the manifest's rule that tests may not name `loro` is why, and
`export_snapshot` is the precedent.

### Verdict: accept after fixes

Smallest first:

1. `document.rs:252`: one clause, that the batch also succeeds where
   the first write mints the key of a last line whose `\n` is missing,
   which one by one fails with `NoSuchLine` (defect 3).
2. `operations.rs`: spell the peers (doc nit 2), and drop "still" at
   `document.md:1046` (doc nit 1).
3. A test that an empty batch on a `LoroDocument` whose last line has
   no `\n` writes nothing: no operation since, no `\n` (defect 2),
   seen red against the guard removed.
4. A `Recording` test of the show's full `written()` sequence on a body
   with keyless heads before and after a keyed line's unranked nested
   run, e.g. the nested case's lines with a keyless flat line after
   them: each head's key then placement, runs in order, the nested
   placements last (defect 1), seen red against both builder
   mutations above.

### Findings to file

- **Deterministic line-attribute encoding.** `loro/body.rs`
  `attribute_value` builds its maps in std `HashMap`s (random seed);
  the same writes export different bytes on one peer. Low impact:
  sealed bytes differ per nonce anyway; the value is byte comparison
  in tests, tools and state-size checks. A `BTreeMap` (and a look at
  whether Loro's own map then encodes in a fixed order) would settle
  it.

## Round 2 (on dd978bfe)

Rebased onto `8c044ab8` (`git rebase 8c044ab8`, clean, no conflict),
then the four fixes folded into the commits they belong to: 1 and the
peers into the batch commit (`49866442`), the rest into the show's
(`dd978bfe`, the one with `Closes T072`). Tip `dd978bfe`.

```yaml
fix 1, document.rs:     the trait doc says "with the effect of", and
                        names the one case that differs: a first write
                        minting the key of a last line with no \n fails
                        NoSuchLine one by one, succeeds in LoroDocument
fix 2, operations.rs:   a first line spells schema.peers; the header
                        doc says an id is <counter>@<peer index>.
                        document.md: "still" dropped
fix 3:                  an_empty_batch_writes_nothing_on_a_body_missing_its_final_newline
                        (the version is unchanged after the empty
                        batch and a commit)
fix 4:                  a_show_writes_each_flat_line_key_then_placement_then_nested_lines
                        (Recording.written(): tea key, tea placement,
                        map key, map placement, cheese placement, oil
                        placement)
```

**Fix 4's body needed ties, not unranked lines.** The first draft
(the nested case's lines with a keyless flat line after them) recorded
`map` as a nested line: a line with no rank takes the placement of the
readable line above it, which was the last nested line, and an
unranked nested line reads as flat. The body used: `tea` unranked,
`food` ranked `n` (keyed, since lines are placed under it), `bread`,
`cheese`, `oil` nested under it all ranked `n`, `map` flat ranked `n`.
So `tea` is a flat run before `food`, `map` a flat run after it (tied),
and `cheese`, `oil` the nested run (tied under `bread`). The nested
equivalence test (`a_show_on_an_unranked_run_under_a_keyed_line_writes_the_same`)
now uses the same body: its round-1 body had no nested run at all, for
the same reason.

Seen red, each break made alone and reverted:

```yaml
builder, keys sorted first (a stable sort after the list is built):
                                  the sequence test only (keepclone-
                                  document suite: 1 failed)
builder, nested runs before the heads:
                                  the sequence test only (1 failed)
override, empty-batch guard removed:
                                  the empty-batch test only (1 failed)
editor/checklist.rs of 97197a79 put back (the per-line calls):
                                  the one-pass file green, the sequence
                                  test included: it pins what the
                                  per-line show wrote
```

Gate at `dd978bfe`, on the agent2 target, every source touched first:

```yaml
cargo fmt --check:                         clean
cargo clippy --all-targets -- -D warnings: clean
cargo test --no-fail-fast:                 1455 passed, 0 failed,
                                           54 ignored (the new main's
                                           tests included; this file
                                           holds 10)
show_checkboxes grep count:                0
boundary diff --stat against 8c044ab8:     empty
```

The measurement was not re-run (the round's instruction).

## Review round 2 (on dd978bfe)

Same reviewer, detached worktree at `dd978bfe`; read `git diff
f35ded0a..dd978bfe -- core doc` for the T072 part (document.rs,
operations.rs, the one-pass test file, document.md; the rest is
main's). Every mutation reverted, the probe deleted, the tree clean.

```yaml
cargo fmt --check:                         clean
cargo clippy --all-targets -- -D warnings: clean
cargo test --no-fail-fast:                 1455 passed, 0 failed,
                                           54 ignored
builder, keys sorted first:                a_show_writes_each_flat_line_
                                           key_then_placement_then_
                                           nested_lines only
builder, nested runs before the heads:     the same test only
override, empty-batch guard removed:       an_empty_batch_writes_nothing_
                                           on_a_body_missing_its_final_
                                           newline only
checklist.rs of 97197a79 put back:         the one-pass file green, 10
                                           of 10 (the sequence test pins
                                           the per-line show's order)
```

**The executor's note on the nested body holds.** A probe on round 1's
body (`food`, `bread`, `cheese` nested, `map`, `pins` nested, all
unranked) read every nested line with its parent before the show and
wrote them all as flat heads: key and placement on `bread`, `cheese`,
`pins`, parent none after. So round 1's "unranked run under a keyed
line" test had no nested run and `children_to_place` wrote nothing in
it; the same holds for my round-1 dump's "nested run" document, whose
order check therefore covered no nested run either. The new body
(`tea` unranked; `food` ranked with `bread`, `cheese`, `oil` nested
tied on its rank; `map` tied flat) gives a flat run on each side of a
real nested run, and both the equivalence test and the sequence test
use it. The sequence test records names, not values: the parent and
ranks of the nested placements are pinned by the equivalence test's
operations, which is where they belong.

Trait doc: "with the effect of" plus the named B193 case is true, and
names the one implementation that differs. `operations.rs`: the peers
line and the `<counter>@<index>` sentence match what the schema gives
(round 1's dump read `14@0` for peer 7). `document.md`: "still" gone;
the added sentence on the sequence test is true.

Round 1's four fixes are all in and each seen red against its
mutation. No new defect.

### Verdict: accept
