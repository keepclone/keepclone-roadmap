# Result: B237

Branch `fix/B237-tick-stays-on-its-line-after-a-return-beside-it` in
agent3, tip `04eee9fc`, rebased onto `f27ca811` (main). One commit, made
under the lead's permission. The lead's brief took over the status
changes (no roady status command run), the commit and the store
commit.

## Commit

```text
fix(editor): keep a tick on its own line when another phone pressed return beside it

A return typed on one phone beside a line the other phone was ticking
could land inside the tick's range. A later untick marked only the
line's own newline, and what was left of the range gave the tick to
the other newline alone: Untick all left "new" or "milk" ticked.

A newline alone in a run now takes a value only when the value names
it or names a newline no longer in the body. The second half keeps
what an undo restores under a new id. Nothing stored changes; a read
pays one id lookup per newline, as newline_keys does.

Closes B237
```

## Summary

The fix is in the read only, `Reader::close` in `loro/body.rs`, the
one-`\n` case (plan rows 1 and 2). A lone `\n` takes a value when the
value names it or names a `\n` no longer in the body; when it names
another `\n` still there, the line reads the default. The several-`\n`
case, every write, the editor and every stored byte are unchanged.

Ids are looked up once per `\n` per read (`NewlineIds`, by line index,
as `(peer, counter)`), shared by the four keys. The set of every `\n`'s
id is built only when a lone value names another `\n`.

Where to look: `loro/body.rs` (`close`, `NewlineIds`,
`parse_identity`), then the new test file.

## Acceptance Criteria

1. **After either layout, both peer orders, a write of any line
   attribute on one line leaves every other line as it read; the two
   unticks leave no tick.**
   `a_rewrite_after_a_return_beside_the_line_changes_no_other_line`:
   heading, tick, key and placement; the raced value rewritten to the
   default and (except the tick) to another value; layouts `new\n`
   before `eggs` and `\nnew` after `milk`; both peer orders; every
   other line compared whole. Session level:
   `untick_all_after_a_return_beside_a_ticked_line_leaves_no_tick` and
   `unticking_the_ticked_line_after_a_return_beside_it_leaves_no_tick`,
   on each device in turn, both peer orders, three layouts (T107's
   three: return at the start of `eggs`, return typed after `milk`,
   `\nnew` pasted after `milk`). All green at the tip, 20 of 20 runs.
   Can fail: on the base read all three are red (a heading left on
   `"new"`; `["new"]` ticked).
2. **A tick and an untick on one phone, both before the other phone's
   return arrives, leave no tick.**
   `a_tick_and_an_untick_before_a_return_beside_it_arrives_leave_no_tick`,
   three layouts, both peer orders: green. **It is green on the base
   too, so it is a guard, not evidence of this change.** The untick's
   range takes in the inserted `\n` as the tick's does, so nothing is
   left. The criterion holds, but this change is not what makes it
   hold. The description's claim was reasoning about a write-side fix,
   not a probe.
3. **An undo-restored `\n` reads its attributes; the undo and F097
   tests pass unchanged.** No existing test file changed; the whole
   suite is green. Can fail: with the "gone `\n`" half removed, 14
   tests are red, among them 8 of `tests/undo.rs` (undone join,
   deletions, hide, cross) and
   `an_undone_join_brings_the_line_back_with_its_attributes`
   (`40-log.md` lists all 14). With the id check of the several case
   removed, the F097 test fails (unchanged rule, `document.md`).
4. **One read of a 1,000- and a 2,000-line checklist costs at most one
   `newline_keys` pass more, and grows with the lines.** New arms "read,
   checklist" and "newline keys, checklist" in `long_checklist_cost.rs`.
   **About one pass, 3 to 5 percent over at the medians.** The
   review's runs (release, three per side, base and fix alternating,
   load 3-5): median `lines()` 3.07 -> 4.01 ms at 1,000 lines (+0.94;
   one `newline_keys` pass 0.89 ms), 6.57 -> 8.55 ms at 2,000 lines
   (+1.98; one pass 1.91 ms); every tip run slower than every base run;
   2,000/1,000 after 2.1. My own runs at load 6-11 moved by up to half
   from run to run and could not resolve the difference (`40-log.md`).
   The host was at load 8.5 when the finding came back, so I did not
   re-measure. By construction the extra work is one
   `character_identity` per `\n` with a lone value, the same lookup
   `newline_keys` makes per `\n`, plus the cache. The review's figures
   are on `document.md`.
5. **`document.md`'s carrier section, T107's batch section and the
   module doc say the rule as built and what it still misreads.**
   Carrier section: the read yaml, why the lone case is narrow, a yaml
   of the test that fails without each half, the one misread case
   (two anomalies at once, accepted), the cost and figures. The undo
   trap says why the restored `\n` reads (its old id is gone). T107's
   section: "A decision from one read…" now says a write changes
   another line's read only in the accepted case; the closing-pass
   paragraph says the first re-read finds nothing on the three races
   (checked: a hide stopped after its batch passes them, mutation
   reverted); the race-test paragraph says what the old read would
   have revealed and that this read reveals nothing.
   `body.rs` module doc: the rule as a table, why, and the misread
   case.
6. **Core gate clean.** `cargo fmt --check` 0; `cargo clippy
   --all-targets -- -D warnings` 0; `cargo test --no-fail-fast` 2,082
   passed, 0 failed, 64 ignored (base 2,078, +4); `cairn arch check`
   no findings. Rerun at `04eee9fc` after the rebase onto `f27ca811`,
   same counts.

## Changes

```yaml
core/crates/keepclone-document/src/loro/body.rs:
  Reader::close, the one-\n case; NewlineIds (ids by line, the set of
  every \n id built on demand); parse_identity; newline_positions; the
  module doc's read rule and the mark-not-map paragraph
core/crates/keepclone-document/tests/a_line_attribute_stays_on_its_line.rs:
  new; pair and exchange copied unchanged from tests/document.rs; the
  four tests above
core/crates/keepclone-document/tests/long_checklist_cost.rs:
  arms "read, checklist" and "newline keys, checklist"; module doc
core/doc/architecture/document.md:
  carrier section, undo trap, T107's batch section (as criterion 5);
  the cost table is the review's run at load 3-5
doc/toolbox.md:
  the long_checklist_cost row: eight arms, the read bound, the noise
```

## Tests

`cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`,
`cargo test --no-fail-fast` (2,082 / 0 / 64), `cairn arch check`, the
new test file 20 times, the release measurement three times on each
side. Mutations, each reverted: the gone half removed (14 red), the
closing pass cut (0 red). Nothing by hand or on a device; no live test
needed.

## Documentation

As criterion 5. Left alone: ADR-0039 (its sentence on the several-`\n`
run still holds and says nothing of the lone case); the accepted
anomalies list (its entries are unchanged; the misread case was
already listed in the carrier section, not in that list); T107's
measurement table (the read figures sit in the carrier section).

## Follow-up

None filed. Noticed: hide's closing pass (`editor/checklist.rs`
`clear_the_mode`) now writes nothing on any race the suite knows; plan
row 5 keeps it, and removing it is a later simplification if wanted.
