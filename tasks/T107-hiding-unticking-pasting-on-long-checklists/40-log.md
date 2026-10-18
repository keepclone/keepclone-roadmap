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

## Review round 1 (2026-10-18, agent2 at 21ec17db, base f435e901)

Exit: **back**, one finding; one signal for the lead.

```yaml
criteria:
  - criterion: one write_line_attributes call each
    shown: yes
    by: the diff; the read counts green at the tip, red on the base
      editor (30/114, 9/33, 38/134), re-run here
  - criterion: same operations as the starting commit, no race
    shown: yes
    by: caa51523 changes no file under src/ (git diff --stat
      f435e901 caa51523); with src/ restored from f435e901 all 29
      references pass and only the 3 read counts fail. Mutations, each
      reverted, each red only in its own tests: Loro batch in reverse
      (19 references at the operations comparison, plus T072's 6 show
      tests that guard the same batch); delete_lines from the first
      line up (the cross, Delete ticked, undo and content tests, 3
      references); a moved line's heading unwritten (2 references and
      one drag test); mine, a moved line keeping its tick, key and
      placement for the closing pass to clear (same lines, 3 hide
      references and the hide read count red); mine, a paste above an
      item writing its placements before its keys (same lines, 3
      references and one checklist test red)
  - criterion: move_into_order reads bounded, plus one per heading
    shown: yes
    by: the code (one Body::read; give_attributes only for a moved
      line whose attributes are not the default), the hide-reversed
      read count, the heading mutation above
  - criterion: after a hide, no tick, key or placement, both orders
    shown: partly
    by: the race test passes 20 of 20 runs; red without the closing
      pass ("new" reads ticked), nothing else red. It does not hold
      the probed layout where today's hide is wrong (finding 1)
  - criterion: one undo step; existing tests unchanged
    shown: yes
    by: the undo test; the branch adds files only under tests/
  - criterion: measurement, 5x and 3x
    shown: partly
    by: my run at the tip, load 17-19 on 12 cores: 1,000 lines 1.7 to
      360 ms, every arm far past 5x of the before figures. 2,000/1,000:
      hide in order 1.9, reversed 3.3, with delete 1.8, untick 2.0,
      paste checklist 3.3, paste plain 2.0. Two arms over 3 (signal 1)
  - criterion: core gate
    shown: yes
    by: fmt 0, clippy 0, cargo test --no-fail-fast 2,069 passed,
      0 failed, 64 ignored
```

The time split, re-measured with my own timing double over the trait
(release, median of 5, run twice, reverted):

```text
                      1,000 lines        2,000 lines
hide reversed:
  Loro delete_text    122 ms (999)       415 ms (1,999)
  Loro commit          60 ms              210 ms
  body reads (3)        8 ms               17 ms
  editor's own work     4 ms               11 ms
paste, checklist:
  Loro commit          39 ms              123 ms
  the one batch        19 ms               23 ms
  editor's own work   1.3 ms              2.6 ms
```

With `writable_body`'s last-character check switched off, `delete_text`
still grew 4.3x (208 then 894 ms, a slower run), so the growth is in
Loro's delete and commit, not in this crate's wrapper. The executor's
split is credible. This crate's own part is not strictly linear:
`move_into_order` sums the lengths before a position for every moved
line, and `longest_ascending` is quadratic, both in integer work only
(4 then 11 ms here, 8 then 30 ms in the executor's run). It is under 3%
of the time; the reads are bounded. The reading "the bound holds on
this crate's code" stands; "now linear" is loose.

**Finding 1: the race test does not hold the probed layout where
today's hide leaves a tick.** `tests/hide_untick_paste_in_one_read.rs`
1072-1077, `at_the_end_of_the_ticked_line`, types a return through
`split_line` and then `new`. That reveals the tick on `new` (later in
the text), as the first layout does. The layout the description probed,
`\nnew` typed at the end of `milk`, reveals it on `milk` itself (earlier
in the text). A scratch probe (reverted) over `ticked_beside_a_return`:

```text
layout                        base hide, phone peer 1    tip hide
split_line, then "new"        clean                      clean
editor::insert_text "\nnew"   "milk" reads ticked        clean
raw insert_text "\nnew"       "milk" reads ticked        clean
```

So the base editor's hide passes the race test, and the case that made
option C a regression is not in the suite. The tip handles it. Add that
layout (for example `editor::insert_text(laptop, end(laptop, 0),
"\nnew", &[])`) to the test, and see it red on hide without the closing
pass and on the base hide.

**Signal 1 (for the lead): the paste into a checklist is over the bound
too.** My run: 56 then 186 ms, 3.3x; the result calls it "on the
bound" (2.8x, 3.2x in three other runs). Its growth is Loro's commit
(39 then 123 ms), T120 names it. The lead's decision names only hide
reversed; it should name both arms.

Boundaries: nothing outside the crate but `document.md` and
`doc/toolbox.md`; no trait or `LineWrite` change; `loro/body.rs`,
`longest_ascending`, `tests/support` untouched; the listed per-line
loops stay; one commit per operation in every reference; no caching.
Lines T107 touches in the files T109 shares: `loro/document.rs` 283-291
at the tip (`writable_body`, base 285-287); `loro/body.rs` none.
`cairn context` on `editor/checklist.rs`: the new trap is listed.
Agent2 left clean at 21ec17db.
- 2026-10-18 lead: review round 1 at 21ec17db, exit back, 1 finding (the race test lacks the layout where the revealed tick lands on the typed line itself) and 1 correction (paste into a checklist is over the 3x bound too, 3.3x, also Loro's commit); reviewer ran its own probes and confirmed the time split. The lead's reading now names both arms, covered by T120. Round 2 follows.

## Answer to review round 1

- Finding 1, fixed in b31e0796: the race test is three tests, one per
  layout; the new one types `\nnew` at the end of `milk` in one insert
  (`editor::insert_text`). Green 20 of 20 runs. Without the closing
  pass (mutation, `git diff` checked, reverted) all three are red, the
  new one with `"milk" reads ticked after the hide`. On the base
  editor's sources (restored from f435e901, `git diff --stat` empty,
  put back after) the new one is red with the same message and the
  other two green.
- Correction: `50-result.md` names both arms over the bound, the split
  for each, and the lead's reading as the lead's decision; "now
  linear" is replaced by what the review measured (bounded reads, under
  3% of the time, small quadratic integer work). T120 named both arms
  already; its ratio line now says 2.8-3.3x (5a1d3cc2).
- `document.md` names the three layouts.
- Gate at b31e0796: fmt 0, clippy 0, `cargo test --no-fail-fast` 2,071
  passed 0 failed 64 ignored, `cairn arch check` no findings.

## Review round 2 (2026-10-18, agent2 at b31e0796)

Exit: **accept**.

- Finding 1 closed. `git diff 21ec17db b31e0796` changes only the
  test file and `document.md`. The three race tests together
  (`cargo test -p keepclone-document --test
  hide_untick_paste_in_one_read a_hide_after_a`) passed 20 of 20 runs.
  Without the closing pass (mutation, `git diff` checked, reverted),
  `cargo test -p keepclone-document --no-fail-fast` turns exactly those
  three red, the new one with `"milk" reads ticked after the hide`, the
  other two with `"new"`.
- The signal is answered. `50-result.md` names both arms over the bound
  (hide reversed 3.7x, paste into a checklist up to 3.3x). It gives the
  split for each, and the lead's decision covers both, with T120 for
  the rest. It no longer says "now linear": bounded reads, under 3% of
  the time, small quadratic integer work. That matches my measurement.
  The new `document.md` sentence on the three layouts is true to my
  round-1 probe.
- Noticed: T120's abstract still says "T107 made the editor's own work
  linear" (line 10); the result's wording is the accurate one.
- Agent2 left clean at b31e0796.
- 2026-10-18 lead: round 2 at b31e0796, exit accept, 0 findings; reviewer ran its own probes both rounds. Rebased without conflict onto 56613377 (T109, same two files): tip 4f69110b; core suites and cairn arch check rerun by the lead in agent2; the release measurement not rerun after the rebase (T109 touches no code the arms time). T120's abstract reworded on the reviewer's note.
- 2026-10-18 lead: tip 4f69110b; cargo fmt, clippy, cargo test --no-fail-fast (2078 passed, 0 failed, 64 ignored; T109's tests included) and cairn arch check clean in agent2.
