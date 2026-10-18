# Plan: B237, a lone `\n` reads a value only if it names that `\n` or a gone one

Core only, one crate: `keepclone-document`, plus
`core/doc/architecture/document.md` and `doc/toolbox.md`. No message,
no binding, no shell, no wire change, no stored byte changed. Host
cargo only.

Cut the branch from main **after T107 has landed** (depends_on). T107
rewrites the carrier section of `document.md`, adds the section
"Hiding, unticking and the paste write in one batch too", the hide
race test and `tests/long_checklist_cost.rs`; this task edits all
four. If T107 is not on main when execution starts, stop and say so.

## Open to veto

| # | Default taken | Why | The other choice |
| --- | --- | --- | --- |
| 1 | Fix the read rule (`Reader::close`, one-`\n` case), not the write | Covers every order, including a tick and an untick both made before the other phone's return arrives, which no writer can see; writes nothing, changes no stored byte | Fix the write: a rewrite also re-marks the other `\n`s left in its old range. Writes marks on lines nobody touched, adds bytes, and misses the case above |
| 2 | The rule: a run holding one `\n` takes the value when it names that `\n` **or names a `\n` no longer in the body**; when it names another `\n` still in the body, the default | The second half is exactly the undo case (undo re-inserts a `\n` under a new id; the old id is gone); the race case always names a `\n` still there | Take the value only when it names this `\n`: breaks the undone-join, undone-deletion and undone-hide tests (the carrier section says so) |
| 3 | The cost bound: one read of a 1,000- and 2,000-line checklist costs at most one `newline_keys` pass more than before, and 2,000 lines at most about twice 1,000 | `newline_keys` is one id lookup per `\n`, which a note snapshot already pays; this rule needs at most the same | A fixed millisecond figure: the host is shared, figures move ±30% (`doc/toolbox.md`) |
| 4 | The measurement is a new arm in T107's `long_checklist_cost.rs`, "read, checklist", timing `lines()` and `newline_keys()` at its three sizes, before and after | One file for long-checklist cost; its row exists | A new ignored file and a new toolbox row |
| 5 | T107's closing pass in hide stays as it is | Behaviour change beyond the fix is not admitted in v2.1; after this fix its first re-read finds nothing on the race the tests know, so it costs one read | Remove it as now unneeded: a simplification for a later task |
| 6 | The case "two anomalies at once" stays accepted and unchanged: a lone `\n` whose value names a `\n` that was deleted later still takes the value | It is the price of rule 2; the carrier section already accepts it | Read the default there too: then the undo case breaks |
| 7 | Tests sit at the document API (`set_line_attribute`, as the F097 test) for all four attributes, plus Untick all and the single untick through the session | The rule lives at the document; the person meets it through the two unticks | Document level only |
| 8 | `Note` and `newline_keys` are not restructured to share the id lookups with the read | Scope: one read rule; sharing is an optimisation for the measurement to justify | Share them now |

No signal: nothing stored, sent or shown outside the race changes, and
ADR-0039 ("a run of one value covering several newlines applies only to
the one it names") holds as written; it says nothing of the lone case.

## Analysis

The read today (`loro/body.rs`, main 78e67c58):

```yaml
read_lines:      to_delta(); per segment, per line key, a Run of equal
                 values; close() on every change of value
Reader::close:
  one \n:        that \n takes the value, whatever its id     # the bug
  several \n:    only the \n whose character_id equals the
                 value's `line` takes it                       # F097
character_id:    convert_pos (Unicode -> Event) + get_cursor;
                 O(log n) per call
callers:         LoroDocument::lines (document.rs), so every editor
                 read (Body::read), every Note, the session after
                 every operation
```

How the bug arises (SD, two peers, layout 1):

```text
A                         doc                         B
| tick \n1 {true,\n1}      milk\n1 eggs\n3           | insert "new\n2" at 5
|------------- exchange: \n2 lands inside the tick's range ---------|
|  run [\n1 new \n2] {true,\n1}  -> several: only \n1 ticked  (ok)  |
| untick \n1 {false,\n1}                                             |
|  runs [\n1]{false,\n1}  [new \n2]{true,\n1}                        |
|  lone \n2 takes {true,\n1}            -> "new" reads ticked (bug)  |
after the fix: \n1 is still in the body, so \n2 reads the default
```

Layout 2 (`"\nnew"` inserted before `\n1`) is the mirror: the remnant
is the inserted `\n` before `\n1`, "milk" reads ticked after Untick
all. The editor's return at an item's end while checkboxes show makes
layout 1 (`document.md`, "Return: `split_line(at)`": the new `\n` goes
after the item's `\n`).

The undo case the rule must keep (`document.md`, "Loro's undo
re-inserts deleted text under new ids, marks included"): a join
deletes `\nX`; undo re-inserts it as `\nX'` carrying `{v, X}`. `X` is
no longer in the body, so rule 2 gives `\nX'` the value.

Why the fix is convergent: the read is a function of the document
state alone, and both devices hold the same state after `exchange`.

## Implementation Strategy

1. In `Reader::close`, the one-`\n` case: take the value when the
   value's `line` is that `\n`'s id, or is the id of no `\n` in the
   body; otherwise the line reads the default (nothing applied).
2. How liveness is found is the executor's choice, held to row 3's
   bound. A note: a mismatch is rare (a race, an undo), so the set of
   live `\n` ids, or a per-id lookup, is needed only when one occurs;
   the common case pays one id per lone valued `\n`, and one per `\n`
   at most if ids are cached by position across the four keys.
3. The several-`\n` case is unchanged.

Rejected on the way: the write-side fix (row 1); dropping the
"whatever its id" case (row 2); writing a default onto every new `\n`
(`document.md`, "An undo's restoring mark spills…": Loro's delta shows
one winner per key, so it would not help).

## Files to Modify

```yaml
core/crates/keepclone-document/src/loro/body.rs:
  Reader::close, the one-\n case; the module doc's read rule and
  "Why a mark and not a map" paragraph
core/crates/keepclone-document/tests/:
  the race tests (a new file, or tests/document.rs beside the F097
  test: executor's choice), and the session-level unticks
core/crates/keepclone-document/tests/long_checklist_cost.rs:
  the "read, checklist" arm (row 4)
core/doc/architecture/document.md:
  carrier section: the read yaml, the misread cases, the test that
  breaks without each half; T107's "A decision from one read equals
  the re-reads only while…" paragraph and the closing-pass paragraph
  made true; the measured figures
doc/toolbox.md:
  the long_checklist_cost row names the new arm
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Write the race tests first and see them fail on the base, then make
   the fix. Each test names one claim:
   - after layout 1 and layout 2, in peer orders 1 and 2, a write of
     each of heading, tick, key and placement on the item changes
     what that line reads and nothing on any other line;
   - Untick all and the single untick of the line that reads ticked
     leave no line ticked, both layouts, both orders (session level);
   - a tick and an untick on one device, both before the other
     device's return beside it arrives, leave no line ticked, both
     orders;
   - an undo-restored `\n` reads its attributes (the existing
     `tests/undo.rs` tests hold this; no new one unless a gap shows).
   Peer ids are fixed per order (`pair(_, first)`); run the new tests
   20 times in a row and report the count.
3. Show each half of the rule is needed: with the "gone `\n`" half
   removed the undo tests fail; with the fix removed the race tests
   fail. Record which test fails for each in `40-log.md`.
4. Add the measurement arm; run it before and after, release, median
   of five, with the load printed.
5. Update the docs (Files to Modify).
6. Run the gate.

## Boundaries

- **No write changes.** `attribute_value`, `mark_newline`,
  `write_line_attributes`, `set_line_attribute` and every editor
  operation write exactly what they write today. Stored bytes and the
  delta do not change (ADR-0039, ADR-0040).
- **The several-`\n` case of `Reader::close` stays as is**; it is the
  F097 rule and its test.
- **The editor is not touched** (`editor/*.rs`, `session.rs`):
  T107's closing pass stays (row 5), Untick all and the paste keep
  deciding from one read.
- **Character marks** (bold, italic, underline) and `marks_of` are not
  touched; nothing reads a line key on a non-`\n` character.
- **`Note`, `newline_keys`, `minted_key`** keep their shape and output
  (row 8); a row's id must not change.
- **`attribute_value`'s field order** is T109's (review): do not touch
  it; if T109 is merged, rebase over it.
- **No existing test is edited.** The F097 tests of
  `tests/document.rs`, every test of `tests/undo.rs`, T107's
  `tests/hide_untick_paste_in_one_read.rs` and its reference files
  pass unchanged. A test that fails is a finding, not a test to fix.
- **No ADR edit.** ADR-0039's sentence on the carrier stays true.
- The accepted anomalies list in `document.md` keeps its entries.

## Definition of done

Product checks (from `core/`, as `core/CLAUDE.md` and `doc/toolbox.md`
give them):

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo test --release -p keepclone-document --test long_checklist_cost -- --ignored --nocapture --test-threads=1
cairn arch check
```

Not needed: the wasm32 test run (no target-specific code), the
backend, the mobile suite, `state_size` (no stored byte changes).

Assumptions about the tree, to check before the first edit:

- `Reader::close` in `loro/body.rs` is the only place a line attribute
  is read; `read_lines` is called only from `LoroDocument::lines`.
- T107 is on main: `tests/long_checklist_cost.rs` and
  `tests/hide_untick_paste_in_one_read.rs` exist, and `document.md`'s
  carrier section names B237.
- `pair` and `exchange` live in `tests/document.rs` (not in
  `tests/support`); a new test file copies or moves them only into
  `support` without changing them.
- No code outside `loro/body.rs` depends on a lone `\n` taking a value
  that names another live `\n` (search for `character_id` and
  `read_lines`).

## Risks

- **The rule misses an undo path.** An undo that brings a `\n` back
  while the id its value names is still in the body would now read
  the default. Shows as: an undo test red. None is known (an undo only
  re-inserts deleted text); if one appears, stop and report, do not
  widen the rule.
- **The cost exceeds row 3.** Shows in the new arm. Then report the
  figures and stop: a slower keystroke on long notes is not traded
  away silently.
- **The accepted "return at the seam of an undone join" anomaly reads
  differently on the new line.** The test asserts only the restored
  lines, so it stays green; the new line may now read the default in
  another case. Say so in the anomaly's entry if it is observed.
- **Merge with T109** in `loro/body.rs`: different functions, a text
  conflict at most.
