- 2026-10-18 lead: prepared under a lead; ready, no signal. Waits for T107 to land (it edits T107's doc sections and measurement file).

## Execution (agent3, branch fix/B237-tick-stays-on-its-line-after-a-return-beside-it from 89a03e26)

Under a lead: the lead's brief took over the status changes (no roady
status command), the commit (permission given, the task branch only)
and the store commit (the lead's).

The plan predates T107's landing (roady warns: plan 12:26, T107's
result 12:50). Re-checked against the tree at 89a03e26, with T107's
`50-result.md` read, before the first edit:

- T107 is on main: `tests/long_checklist_cost.rs` and
  `tests/hide_untick_paste_in_one_read.rs` exist; `document.md`'s
  carrier section names B237 (lines 213-222). Held.
- `document.md` headings the plan names: "A line attribute is a mark on
  its `\n` that names that `\n`" (180), "Hiding, unticking and the
  paste write in one batch too" (1105), the paragraph "A decision from
  one read equals the re-reads only while…" (1139) and the closing-pass
  paragraph (1147), "Accepted anomalies" (1888). All present as named.
- T107's race test is three tests, one per layout
  (`a_hide_after_a_return_at_the_start_of_the_next_line_clears_the_mode`,
  `…_at_the_end_of_a_ticked_line_…`, `a_hide_after_a_line_pasted_after_a_ticked_line_…`).
  The third, `\nnew` typed in one insert at the end of `milk`, is this
  task's layout 2. The plan's boundary ("T107's test file passes
  unchanged") covers all three. No design change: the read rule is the
  same fix for every layout.
- `long_checklist_cost.rs`: one ignored test, six arms through
  `arm(name, note, run)`; a new arm fits as the plan says. Its toolbox
  row exists (`doc/toolbox.md` 307) and says "six arms".
- `read_lines` is called only from `LoroDocument::lines`
  (`loro/document.rs` 450). Held.
- `character_id` outside `Reader::close`: only `loro/document.rs` 368,
  the write that names a `\n`. Nothing reads a lone `\n`'s value
  elsewhere. Held.
- `pair` and `exchange` are in `tests/document.rs` 19-31, not in
  `support`. Held; the new test file copies them unchanged. `support`
  has `Devices` (`devices_over(document, phone_peer)`, `sync`), used for
  the session-level unticks.
- T109 (`attribute_value`'s field order) is merged (56613377); not
  touched.

Baseline at 89a03e26, `cargo test --no-fail-fast`: 2,078 passed, 0
failed, 64 ignored.

The new tests (`tests/a_line_attribute_stays_on_its_line.rs`) on the
base source: 3 of 4 red. The document-level rewrite test failed first
on a heading (`"new"` read `Heading::One` after the rewrite); Untick
all and the single untick failed with `["new"]` ticked.

**The tick-and-untick test is green on the base too** (criterion 2).
With a tick and an untick both made before the return arrives, the
untick's range takes in the inserted `\n` as the tick's does, so no
remnant is left. The description's claim was reasoning about a
write-side fix, not a probe. The criterion holds, but not because of
this change; the test stays as a guard. Not a signal: the criterion
asks for an outcome, and it is met.

Each half of the rule, by mutation (each reverted, `git diff` checked):

- Without the "gone `\n`" half (a lone `\n` reads only its own id): 14
  red. `tests/undo.rs` 8 (undone join, both deletions, hide, cross,
  the cross's one undo, the join against a return at the seam, the
  row's id), `tests/document.rs`
  `an_undone_join_brings_the_line_back_with_its_attributes`,
  `tests/checklist.rs` 3 (hide-and-delete undo, hide after a drag then
  undo, the cross), `tests/content.rs`
  `a_tick_stays_on_a_kept_row_and_goes_by_peer_on_a_rewritten_one`,
  and T107's one-undo-step test. The content test is not an undo: a
  row rewritten while ticked elsewhere; its pinned peer-order result
  relies on the gone half too. Written into `document.md`.
- Without the fix (the base read): the 3 race tests above red.
- Hide's closing pass cut to one read, with the fix in place: the
  whole crate green, T107's three race tests included. Plan row 5
  holds: the pass stays, and costs one read on these races.

The cost, first version: ids cached as `String`s in a `HashMap` by
position. One after-run read 6.3/13.1 ms at 1,000/2,000 lines against
3.8/9.3 before, over the bound. Reworked: ids as `(peer, counter)` in a
`Vec` by line index, the named id parsed once per lone run, no string
per `\n`. The figures below are of the reworked version.

Release, `long_checklist_cost.rs`, read arms, three runs each,
alternating base and fix, load 6-11 (whole runs in the scratchpad):

```text
                     1,000 lines           2,000 lines
lines() before       3.78  4.47  3.59      9.30 14.62  7.78
lines() after        4.65  4.63  5.63      8.94  8.88 12.75
newline_keys()       0.91-1.32 (all runs)  1.92-2.66 (one run 5.82)
median before/after  3.78 -> 4.65 (+0.87)  9.30 -> 8.94
```

Within one `newline_keys` pass at the medians; the run-to-run spread
is larger than the difference. 2,000/1,000 after: 1.9. The other six
arms moved within noise (untick all 13.1/27.0 before, 13.5/28.8
after).

`tests/a_line_attribute_stays_on_its_line.rs`: 20 runs in a row, 4
passed each time. Peer ids are fixed per order.
- 2026-10-18 lead: review round 1, exit back, 1 finding (document.md's cost table at :257-261 says 2,000 lines got faster; the reviewer's quieter runs show about one newline_keys pass more, slightly over); no RFC; the reviewer ran every probe. The reviewer also notes criterion 2's test is green on the base (a guard, not evidence) and criterion 4 is weakened at the bound. The executor fixes the table and the result's criterion 4, and rebases onto f27ca811 (T108, mobile only).

## Answer to review round 1

- Finding fixed: `document.md`'s cost table now carries the review's
  runs at load 3-5 (1,000 lines 3.07 -> 4.01 ms, +0.94, one pass 0.89;
  2,000 lines 6.57 -> 8.55 ms, +1.98, one pass 1.91), and the sentence
  says "about one `newline_keys` pass (3 to 5 percent over it at the
  medians)", every run after slower than every run before. My figures
  above, at load 6-11, could not resolve the difference; "within one
  pass" was wrong. Not re-measured: `uptime` showed load 8.5.
  `50-result.md` criterion 4 says the same.
- Criterion 2 in `50-result.md` says its test is green on the base, a
  guard and not evidence of this change.
- Plan row 1: criterion 2's outcome removes one of its reasons (a
  tick and an untick made before the return arrives leave no
  remnant), but its conclusion still stands on others: a write-side
  fix writes marks on lines nobody touched, and cannot see a return
  still in flight when a third device unticks.
- Rebased onto `f27ca811` without conflict; the fix folded into the one
  commit with `git commit --amend`. Tip `04eee9fc`.
- Gate at `04eee9fc`: `cargo fmt --check` clean, `cargo clippy
  --all-targets -- -D warnings` clean, `cargo test --no-fail-fast`
  2,082 passed 0 failed 64 ignored, `cairn arch check` no findings, the
  new test file 20 of 20 runs green.
- 2026-10-18 lead: re-check round 2 at 04eee9fc (rebased onto f27ca811, no conflict, gate rerun by executor and reviewer), exit accept, 0 findings, one nit (1,000 lines is 5.6 percent over, the doc says 3 to 5). Accepted by the lead.
