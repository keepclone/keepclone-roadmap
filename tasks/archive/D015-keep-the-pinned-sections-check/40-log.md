# Log: D015

## Preparation

- The third criterion as filed ("the invariant is stated where the
  list's own documentation is") was already met on main:
  `notes-list.md:264-272` and `slices/list/list.md:64` state it. The
  criteria were rewritten to what is still missing: a test, and a
  heading that makes `cairn context` name the rule.
- The either/or between a test and a toolbox row was closed for the
  test. The existing widget test at `notes_list_screen_test.dart:301`
  catches a list that sections by the flag alone, but not one that also
  reads it, and it does not check which card sits in which section.

## Execution

Branch `test/D015-keep-the-pinned-sections-check`, cut from 9436ff80
as the lead's brief said (not from `main`'s tip). The lead took over
`roady task start`/`review` and the store commit; this log and the
result are written here, nothing in the store is committed.

Assumptions, checked at 9436ff80 before the first edit:

- Held: `_NotesScrollView.build` is the only split. It slices at
  `view.pinnedCount` (`notes_list_screen.dart:1130-1131`).
- Held: `grep -rn "\.pinned\b" mobile/lib/notes/list` answers one
  line, `selection.dart:96` (`everySelectedIsPinned`).
- Held: the `_Account` fake answers `ViewCount` with its own `pinned`
  field (test :98-102), and `_card` builds every card with
  `pinned: false` (:42). `_card` gains a `pinned` parameter, default
  `false`, inside the test file the plan allows.
- Held: no `trap:` block in `mobile/doc/` or `doc/` binds
  `open_notes_view.dart`; the only mention is the file list in
  `slices/list/list.md:22`.

The test checks by position (heading above card), not by the
sections' `ValueKey`s, so it asserts what is drawn and does not lean
on keys in `lib/`. Two mutations, both reverted: "also reads the flag"
fails only the new test; "flag alone" fails it and the test at :301.
`fvm dart format` reindented `_card` after the added parameter; the
diff is wider than the change (`git diff -w`).

Branch tip: a84dd2ea.

## Review round 1

Fresh reviewer, at a84dd2ea (detached), base 9436ff80. Exit: accept.

- `git diff -w 9436ff80..a84dd2ea`: two files; the test change is
  `_card` gaining `pinned` plus the new test; the doc adds the heading,
  its `trap:` block and one sentence. Nothing under `mobile/lib/`.
  The heading paragraph B127 changes (`notes-list.md:257-262`) and
  `headsOthers` are untouched.
- Mutation B (counted cards plus every flagged card go to Pinned):
  only the new test fails, `Expected: a value < <112.0> Actual:
  <192.0>`. Mutation A (flag alone): the new test and "Pinned and
  Others come from the core's count" fail. Both reverted.
- Own probe: the new test with card `a` six lines tall, `c` three, and
  text scale 1.6. Under mutation B it still fails (Others 518 not
  above b 124); on the real list it passes. The order checks hold
  because the Pinned section is a sliver before the Others heading,
  so card size cannot let a wrong split pass. Probe reverted.
- `trap:` block matches `doc/architecture/traps/schema.yml`.
  `cairn context` lists "A card's own `pinned` never sections the
  list" for both `notes_list_screen.dart` and `open_notes_view.dart`.
  The grep sentence is still true (one hit, `selection.dart:96`).
- `fvm dart format .` 0 changed; `fvm flutter analyze` no issues;
  `fvm flutter test` +2136 all passed; `cairn arch check` no findings.
- Findings: none.

- 2026-10-10 lead: review round 1 at a84dd2ea, exit accept, 0 findings, no RFC; the reviewer ran every probe itself, including one of its own on card height and text scale. Reviewed in the executor's worktree detached at the tip. Accepted at a84dd2ea; main at 9436ff80, no rebase needed.
