# Result: D015

## Commit

Branch `test/D015-keep-the-pinned-sections-check`, cut from 9436ff80.
Tip: a84dd2ea (committed under the lead's permission).

```text
test(notes): fail a list that sections by a card's own pinned flag

The only check that the list splits Pinned and Others by the core's
count, never by Card.pinned, was a grep one finished task ran by hand.
The existing widget test caught a list that sections by the flag
alone, not one that also reads it. A new widget test puts a flagged
card where the core's count says Others and asserts it is drawn below
the Others heading. The rule gets its own trap heading on the list's
architecture page, bound to both files a flag read would go into, so
cairn context names it there.

Closes D015
```

## Summary

- One widget test in `notes_list_screen_test.dart`, beside the test at
  :301. `_card` gains a `pinned` parameter, default `false`; the
  formatter reindented the helper, so `git diff -w` shows the real
  change.
- `notes-list.md`: the paragraph that was :264-272 now stands under
  its own heading with a `trap:` block binding `notes_list_screen.dart`
  and `open_notes_view.dart`, and one added sentence names the test
  file as the check. The grep sentence stays.
- Nothing under `mobile/lib/` changed. The header rule and its
  paragraph (B127's) are untouched.

## Acceptance Criteria

1. **A widget test asserts a flagged card the core counts under Others
   is drawn under Others, and fails when the list sections by the
   flag.** Test: "a card the core counts under Others is drawn under
   Others even when its own pinned flag is set". Cards `a` (flag set),
   `b` (flag set), `c`; core count 1. It checks by position:
   Pinned heading < `a` < Others heading < `b` and `c`.
   - Base list: passes.
   - Mutation B, the list also reads the flag (`pinned` = the counted
     cards plus every flagged card after them, `others` = the rest
     unflagged): the new test fails at line 340,
     `Expected: a value < <112.0> Actual: <192.0>` (`b` drawn above
     the Others heading). The test at :301 passes under this mutation,
     so the new test is the only one that catches it.
   - Mutation A, sections by the flag alone: the new test fails the
     same way, and the :301 test fails too ("Found 0 widgets with text
     Pinned").
   - Both mutations reverted; `git status` shows no change under
     `mobile/lib/`.
2. **The rule and the one allowed read stand under a heading of their
   own with a `trap:` block binding both files, and the page names the
   test.** `notes-list.md` heading "A card's own `pinned` never sections
   the list". `cairn context` on `notes_list_screen.dart` and
   `open_notes_view.dart` lists it for both and sends the reader to
   `notes-list.md#a-cards-own-pinned-never-sections-the-list`. At
   9436ff80 the same command listed no `notes-list.md` trap for
   `open_notes_view.dart`. `cairn arch check`: "no findings".
3. **`fvm flutter analyze` and `fvm flutter test` are clean.** Analyze:
   "No issues found!". Test: "01:58 +2136: All tests passed!".

## Changes

- `mobile/test/notes/list/notes_list_screen_test.dart`: `_card` takes
  `pinned`; the new test after the one at :301.
- `mobile/doc/architecture/notes-list.md`: the new heading, its
  `trap:` block, and the sentence naming the test. The "A section per
  masonry, an index space per section" trap keeps its own prose
  (:237-262).

## Tests

- `fvm dart format .`: one file changed, the test file (the `_card`
  reindent).
- `fvm flutter analyze`: no issues.
- `fvm flutter test`: 2136 passed, none failed.
- `cairn arch check`: no findings.
- Nothing run on a device; the plan names no by-hand check.

## Documentation

- Updated: `mobile/doc/architecture/notes-list.md`, as above.
- Left alone, by the plan: `mobile/doc/slices/list/list.md:64`,
  `doc/toolbox.md` (no grep row; the test is the check), and the
  heading-rule paragraph B127 is changing.

## Steps taken over by the lead

- `roady task start` and `roady task review`, and every store commit.
- The branch was cut from 9436ff80, not from `main`'s tip.
- The commit in this repository, made under the lead's permission.

## Follow-up

None.
