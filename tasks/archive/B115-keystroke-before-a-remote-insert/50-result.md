# Result: B115

Branch `fix/B115-keystroke-before-a-remote-insert`, four commits on
main's `e185e52`, tip `74b466fa`:

```text
ff2b464b test(editor): let a test pin the peer each device writes as
50cde676 fix(editor): keep a character typed at a remote insert on its word
91a11b53 test(editor): pin where a backward rebase carries the operation
74b466fa doc(editor): say a typed character ties as the caret and a return after
```

## Commit

As committed (the tip alone carries `Closes B115`; the others say
`Part of B115` in the body).

## Summary

A character the shell sent against a view older than text another
device put exactly at its offset landed after that text, splitting the
word being typed (`Wond` + `REMOTE` + `e` read `WondREMOTEe`) while
B094 already drew the caret before `REMOTE`. A typed insertion
(`InsertText`, `TitleInsert`) now takes the held caret's tie: before
the remote text, after it on a line's start in the document (V2, B094's
rule verbatim); the title is always before. A return (`SplitLine`)
keeps its forward tie (V1, the maintainer's 2026-09-26 decision): the
other device's text stays on its line and the new row is empty, as a
Keep list item's return does. The view log transforms its kept entries
with the tie the operation was mapped with, in both halves of the
transform. Where to look: `ViewLog::rebase`, `tie_of`, and
`Application::rebased`/`caret_tie`.

## Changes

```yaml
core/crates/keepclone-core/src/application/editor.rs:
  caret_tie (held_offset's rule, answering an Anchoring); held_offset
  over it; typed_tie (InsertText asks the document, the rest Backward);
  rebased answers (Editing, Anchoring) and a NotRebased error whose
  Account variant is refused as the hold is; account_for takes the tie
core/crates/keepclone-core/src/application/view_log.rs:
  Anchoring's doc states both rules and why; rebase(field, delta, tie)
  gives the tie to the same side in both calls; rebase_operation takes
  the typed tie and answers (operation, tie); tie_of is the one match of
  which operation takes which tie; two unit tests for the op-first pair
  and the log's backward rebase
core/crates/keepclone-core/tests/support/two_devices.rs:
  TwoDevices::shell_on_peer: a shell over a database file whose peer_id
  meta row is written first
core/crates/keepclone-core/tests/application_view.rs:
  a Pair of two shells on pinned peers; 12 new tests; row 3 renamed and
  flipped, two composition rows and the property model flipped
core/doc/architecture/application-api.md:
  the tie paragraphs restated; new trap "An insertion's tie is decided
  once, and both halves of the rebase read it"
core/doc/architecture/document.md:
  the HoldCaret paragraph and the anchor trap's last sentence
```

## Tests

- `cd core && cargo fmt --check`: clean. `cargo clippy --all-targets --
  -D warnings`: clean. `cargo test`: 1256 passed, 0 failed, 46 ignored
  (baseline 1241: 12 new session tests, 3 new unit tests).
- `application_view`: 46 at the base, 58 after (12 new); 9 red at the
  base (5 new, 3 flipped rows, the property model), all green after.
- Required-green at the base and after: both return tests (V1), D1,
  the two-entry composing pair, forward delete and backspace at the
  tie, rows 13 and 22, the range-end row, every B094 caret test.
- Mutations M1a-M7 each turned their tests red (the log lists them).
  The rebase's operation half answered entry-first under Backward is
  also pinned by a two-entry unit test of `ViewLog::rebase`, red under
  that mutation.
- Both peer orders: the split word, reverse race and both returns run
  with the peers swapped; a guard test shows swapping them does swap
  the order of inserts neither device had seen, so the two orders are
  real.
- No phone check (the window is milliseconds; the plan asks none).

## Documentation

`application-api.md` and `document.md` as above; the paste cost is
named in the API page as what it is: a paste arrives as pieces, its
text goes before the remote text and its return after it, so
`a\nb` at `Wond|` reads `WondaREMOTE\nb` (V1's two rules, not the
line-start rule). B129's description says the same (store,
uncommitted). ADR-0039 untouched: the plan asks nothing of it.
`mobile/doc` states nothing about the operation's tie and is untouched.

## Drift and deviations

- The plan's code lines at d04fe2b all stand at e185e52; the doc lines
  moved (application-api 758-773 to 802-817, document 1101-1104 to
  1106-1109 and 1131-1134 to 1138-1139), same text.
- The plan's gate `git diff d04fe2b --stat -- messages.rs ...` cannot be
  empty (messages.rs and two_devices.rs moved since); run against
  e185e52, it is.
- `SplitLine` maps through `tie_of` (Forward) rather than a literal
  `Forward` arm, so its map and rebase share one answer; the plan's grep
  for Forward insertion arms is then empty (it was written before V1).

## Follow-up

- `/tmp` holds ~4.2 GB in ~55k `keepclone-core-*.sqlite` files: the test
  support's `temporary_location` (and this task's `shell_on_peer`, which
  follows it) never removes a database. The disk filled during this
  task (a link failed with a bus error). Worth a small task: remove the
  file when the test is done, or place them under one directory a run
  clears.
- The first-letter replacement cost of V2 and the paste cost of V1 are
  B129, already on the board.
