# Result: T107

Branch `test/T107-long-checklist-cost` in agent2, tip `b31e0796`, cut
from `f435e901`. Three commits, made under the lead's permission (the
lead's brief took over the commit, the status changes and the store
commit; no roady status command was run):

```text
caa51523 test(editor): time hiding, unticking and pasting on long lists, and pin their writes
21ec17db fix(editor): keep hiding, unticking and pasting from slowing down on long checklists
b31e0796 test(editor): hold a hide clean where the race reveals the tick on the ticked line
```

## Commit

```text
fix(editor): keep hiding, unticking and pasting from slowing down on long checklists

Each read the whole note once or more for every line it changed, so
hiding a 1,000-line list took seconds. Each now decides its line
writes from one read and makes them in one batch, in the same
sequence, so another device receives the same operations. Moving
lines into order reads the body once, and a body write reads only
its last character. A hide reads again after its batch and clears
what a write revealed after a race, so nothing of the mode survives.

Closes T107
```

## Summary

Hide, Untick all, the paste and the return now build their
line-attribute writes as one list from one read and hand it to one
`write_line_attributes` call, in the per-line sequence. `move_into_order`
takes every moved line's content and position from one read;
`delete_lines` deletes from one read; `writable_body` reads the last
character. Hide ends with the closing pass (V11). No trait change, no
new `LineWrite` variant, `loro/body.rs` untouched, `Recording` untouched.

**Against the Definition of done:** two arms' 2,000/1,000 ratio is over
3: hide reversed 3.7x, paste into a checklist 2.8-3.3x over six runs
(3.3x in the review's run). The growth is Loro's own (`delete_text` per
call and the commit); this crate's part is bounded and under 3% of the
time. The lead's decision on both arms is under criterion 6.

Where to look: `editor/checklist.rs` (`clear_the_mode`,
`move_into_order`), `editor/text.rs` (`split_attributes`).

## Acceptance Criteria

1. **Untick all, hide's attribute writes and the paste's attribute and
   placement writes each go through one `write_line_attributes` call.**
   The code: `uncheck_all`, `clear_the_mode` (first pass),
   `split_attributes`. The read counts (`Counting` forwards the batch
   and counts it as one read) are equal at 8 and 32 lines for hide in
   order, reversed and with delete, Untick all, and pastes at the end
   of an item, above an item and into a plain note. On the base they
   fail: 30/114, 9/33, 38/134.
2. **Same operations, operation for operation, on documents no race
   disturbed.** 29 scenarios in `tests/hide_untick_paste_in_one_read.rs`
   (hide in order, keyless ties, no final `\n`, moving marked and heading
   lines, a moving nested run, with delete twice; Untick all twice; six
   checklist pastes; three plain pastes; four returns; the cross,
   Delete ticked items, `write_content`, both backspaces, a delete across
   a line break, Add item). Each trace was recorded from the base editor
   and matches line for line after the change; each batch run makes the
   same `operations_since` and lines as the per-line run. Can fail: the
   mutations in `40-log.md` turned 3 to 19 of them red.
3. **`move_into_order` reads a bounded number of times, plus one per
   moved line with a heading, same sequence.** The hide-reversed read
   count is equal at 8 and 32 lines; `hide_reversed` (bold and heading
   moved lines) matches its reference; dropping the heading write or
   inheriting bold turns the moving-hide references red.
4. **After a hide, no tick, key or placement, after a concurrent return
   beside a ticked line, both peer orders.** Three tests, one per
   layout, each in both peer orders with a hide on both devices:
   a return at the start of the next line; a return typed alone at the
   end of `milk`; `\nnew` typed at the end of `milk` in one insert. All
   green, 20 of 20 runs. Without the closing pass all three are red
   (`"new" reads ticked` twice, `"milk" reads ticked` on the third). On
   the base editor the third is red (`"milk" reads ticked after the
   hide`) and the first two green: the third is the probed layout where
   the per-line hide leaves a tick.
5. **One undo step each; existing tests unchanged.**
   `each_operation_is_one_undo_step_that_gives_the_lines_back` (hide
   three ways, Untick all, three pastes) green. No existing test file
   changed; the suite: 2,034 passed before, 2,071 after (37 new), 0
   failed.
6. **Measurement before and after, ratios.** Release, median of five,
   `long_checklist_cost.rs`:

   ```text
   arm                 before 1,000  after 1,000  faster | before 2,000  after 2,000  2,000/1,000 after
   hide, in order          5,628 ms      89 ms     63x  |   30,852 ms     175 ms     2.0x
   hide, reversed         34,564 ms     318 ms    109x  |  122,976 ms   1,190 ms     3.7x  over 3
   hide, with delete       8,532 ms      71 ms    121x  |   38,699 ms     143 ms     2.0x
   untick all                917 ms      31 ms     30x  |    3,913 ms      64 ms     2.1x
   paste, checklist        8,209 ms     102 ms     80x  |   29,284 ms     290 ms     2.8x  over 3 in 4 of 6 runs (3.2x, 3.3x)
   paste, plain note         591 ms     3.1 ms    191x  |    2,404 ms     6.1 ms     2.0x
   load: before 4-23, after 15-16, printed per arm
   ```

   Every arm is at least 5 times cheaper at 1,000 lines (30x to 191x).
   The 2,000/1,000 bound of 3 holds for four arms.

   **Over the bound: hide, reversed (3.7x) and paste into a checklist
   (up to 3.3x).** The split (timing double, run once; the reviewer's
   own split agrees): reversed hide, Loro `delete_text` 193 then 820 ms
   and commit 97 then 396 ms, this crate's work 8 then 30 ms; checklist
   paste, Loro's commit 50 then 231 ms, the batch 22 then 45 ms, this
   crate's work 3 then 7 ms. This crate's part is bounded in reads and
   under 3% of the time; its integer work (`longest_ascending`, the
   position sums) is quadratic but small. The lead's decision
   (2026-10-18, open to veto): the bound is read on this crate's own
   code, so the task stands; the Loro remainder of both arms is filed
   as T120, milestone none. The toolbox row is added; `document.md` has
   the numbers and the split.
7. **Core gate clean.** `cargo fmt --check` 0, `cargo clippy
   --all-targets -- -D warnings` 0, `cargo test --no-fail-fast` 2,071
   passed 0 failed 64 ignored; `cairn arch check` no findings.

## Changes

```yaml
core/crates/keepclone-document/src/editor.rs:
  attribute_writes (current, wanted -> writes); give_attributes batches
  them; write_pieces (insert_pieces with known inherited marks);
  insert_line_at (a whole line at a line start, no reads unless it
  carries an attribute); delete_lines from one read
editor/checklist.rs:
  uncheck_all one batch; hide: clear_the_mode (batch, then re-read
  until clean, bounded) and mode_writes; move_into_order from one read,
  lengths counted once
editor/text.rs:
  split_attributes builds one list (hidden_writes, writes_after,
  start_fresh, tick_like, place_before, place_after return writes)
editor/lines.rs:   the return at an item's end batches its writes
editor/ranks.rs:   Placement::writes (placed then re-ranked)
loro/document.rs:  writable_body reads the last character
tests/hide_untick_paste_in_one_read.rs (+ 29 reference files):
  Tracing and Counting doubles, the claims above, three race layouts
tests/long_checklist_cost.rs:  the ignored measurement, six arms
core/doc/architecture/document.md:
  the carrier section names the second misread case (B237); new trap
  "Hiding, unticking and the paste write in one batch too" with the
  numbers, the split and the three race layouts; the show trap's last
  sentence made true
doc/toolbox.md:    the measurement's row
```

## Tests

`cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`,
`cargo test --no-fail-fast` (2,071 passed, 0 failed, 64 ignored),
`cairn arch check`, and the release measurement before and after. The
new test file on the base editor: references green, read counts red
(3), the third race layout red, undo and final-newline green. Nothing
by hand or on a device.

## Documentation

`core/doc/architecture/document.md` and `doc/toolbox.md` as above. The
operations list under "Checkboxes" stays true and was left alone.

## Follow-up

- Loro's `delete_text` and commit cost grow with the note when one
  operation makes many text writes (a hide that moves most lines; the
  commit of a many-line paste): filed as T120, milestone none.
- B237 stays open for Untick all, a single untick and the paste.

Tip after the rebase onto 56613377: 4f69110b (the same three commits; core suites and cairn arch check rerun green by the lead).
