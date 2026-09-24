# Log: B103

## Baseline (6a34cb1, before the first edit)

```text
fvm dart format .     Formatted 204 files (0 changed)
fvm flutter analyze   No issues found!
fvm flutter test      01:14 +1352: All tests passed!
```

`dart format` also printed `Failed to resolve package URI
"package:flutter_lints/flutter.yaml" in include.` on the fresh
worktree; it changed nothing and `analyze` resolved the lints, so it is
noise from the formatter reading `analysis_options.yaml` before any
`pub get` in that checkout.

## Red before the fix

The four checklist tests (group "a composing row's caret stays on its
character when another device moves its line") and the two body tests
were run on 6a34cb1's `open_note_editor.dart`:

```text
a line added above keeps the caret at the word's end            [E]
  Expected: <TextSelection.collapsed(offset: 4, ...
  Actual:   <TextSelection.collapsed(offset: 0, ...
a one-letter line added above keeps the caret at the word's end [E]
  Expected: <TextSelection.collapsed(offset: 4, ...
  Actual:   <TextSelection.collapsed(offset: 2, ...
a line removed above keeps the caret and the focus, and the row
below is not touched                                             [E]
  Expected: true   Actual: <false>
  at _keeps (the Wond row's focusNode.hasFocus): the focus moved to
  the row below
a caret moved away and back ... stays at the word's end          passed
00:13 +132 -3: Some tests failed.
```

The body tests passed before the fix, as the plan derived:
`_answered` keeps an answered caret only while the rows are drawn, so
the one field's caret after a remote edit is always the resolved
anchor's. The tests make the body's fake answer `at + len` to every
insert (`answersInsertCarets`, off by default) so they would see it if
that ever changed.

## A test that could not fail, and how it was made to

Step 5 asks for a keyboard's return typed as text into a row. No test
covered it, so one was added ("a return a keyboard types as text moves
the caret to the row the core answers"). Written first with the fake's
anchor unmoved, it passed with `decidesCaret: false` forced on the
break path too: the fake resolves the anchor held after the value to
the same offset the answer names. It now sets `rebase` to send the
anchor to the first row, so only the answer can put the caret in the
tail; with the break path forced to `false` it fails (`Expected: true,
Actual: <false>` on the tail's focus), and passes with `breaks != 0`.

## After the fix

```text
fvm flutter test test/notes/editor/   00:16 +385: All tests passed!
```

## Done gate (branch tip)

```text
fvm dart format .     Formatted 204 files (0 changed) in 1.15 seconds.
fvm flutter analyze   No issues found! (ran in 3.0s)
fvm flutter test      01:12 +1359: All tests passed!    (1352 + 7)
git diff --stat 6a34cb1 -- core/ mobile/packages/ \
  mobile/lib/notes/editor/input/composing_region.dart   (empty)
cairn context mobile/lib/notes/editor/open_note_editor.dart \
  | grep -c "answer carries a caret the row already has"  1
```

## Device check

APK from the branch: the `cargo ndk` row (arm64-v8a, x86_64) with
`CARGO_TARGET_DIR` on the main checkout's warm target, every core `.rs`
touched first, then `fvm flutter build apk --debug --target-platform
android-arm64,android-x64`.

**No second client could be had, so the remote half was not run,
before or after.** The web app on `:9090` loads (slowly; the renderer
froze twice for 30 s) but stands at its first-run screen, server URL
then sign-in: it has never been signed in to the test account. Signing
it in needs the account's password, and an agent does not enter one.
There is no other client on the account at hand, and the emulator alone
cannot make an edit that arrives as another device's.

What did run on the emulator, with the branch's APK: the local paths the
change reroutes. In the checklist `2` (`Wond`): caret at the end of
`Wond`, `a` typed, a return (key), `b` typed into the new row, giving
rows `Wonda` / `b`; then backspace, a backspace at the row's start (a
join) and a backspace, giving `Wond` again. The return and the join put
the caret where the answer said, and typing went on in the right row.
The `044e912` APK was reinstalled afterwards and the lock removed.

## Review round 1

- The body test with a line removed above could not fail when the body
  was allowed to keep an answered caret: the stale caret 10 was clamped
  to the end of a body 7 long, the expected value. It now has `L4xx`
  after the word. Under that mutation (`_answered` keeping every caret,
  checkboxes or not) both body tests fail: `Expected: collapsed(offset:
  14) Actual: collapsed(offset: 10)` and `Expected: collapsed(offset:
  7) Actual: collapsed(offset: 10)`.
- Nothing pinned the join's `decidesCaret`. "a join puts the caret
  where the core answers, in the row above" does; with the join's flag
  `false` it fails (`Expected: true Actual: <false>`, the joined row's
  focus: the anchor put the caret in `milk`).
- The editor page names `_picture` among the answers that decide the
  caret, and the paragraph that ran past 80 columns is rewrapped.
- B094: in a checklist row, a remote insert exactly at the caret now
  lands the caret after the inserted text, through the anchor, as the
  body already did; before, the stale typed character's caret put it in
  front by accident. B094 is not built and not blocked by this; its
  option A comes through the anchor when it lands.

Gate after review round 1:

```text
fvm dart format .     Formatted 204 files (0 changed) in 3.35 seconds.
fvm flutter analyze   No issues found! (ran in 9.5s)
fvm flutter test      02:52 +1360: All tests passed!    (1352 + 8)
```
