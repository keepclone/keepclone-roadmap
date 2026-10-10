# Log — T061

Executed under the milestone lead's brief, in the slot `agent2`, on
branch `refactor/T061-empty-the-trash-in-one-command` cut from main
`7a590648` (F154 is in, as `1b1a9d03`).

## The plan's assumptions, checked against `7a590648`

```yaml
per-note commands and write():   held. Command and Reply as Analysis
                                 says; write() at application.rs:538,
                                 writes_into_the_note :990,
                                 moves_the_account :1008 (lines moved,
                                 shapes did not)
actOnEach callers:               held. Defined in act_on_selection.dart,
                                 called from notes_list_screen.dart
                                 (_run, _runForTheSheet) and
                                 trash_actions.dart (emptyTrash)
RunOverNotes suppliers:          held. The list (_runForTheSheet) and the
                                 editor (_sendEach); the sheet's own test
                                 supplies a default too
pause() callers:                 held. The drag (_lifted), _run,
                                 _runForTheSheet and emptyTrash; the rest
                                 are open_notes_view_test.dart's
new names:                       held. No EmptyTrash, ActOnNotes,
                                 NoteAction, ActedOnNotes or NoteRefusal
                                 in core/ or mobile/
golden-path decoder:             held. One hand-written case per tag in
                                 mobile/test/support/golden_path.dart
```

## Steps the lead's brief took over

The lead runs `roady task start` and `roady task review` and commits
this log and the result in the store; this session committed the code
on the task branch with the lead's permission.

## What the plan did not foresee

- **`NoteAction` crossed the binding as an empty handle at first.** A
  foreign enum with a data-carrying variant is opaque unless
  `core/bindings/flutter/src/third_party/keepclone_core/application/messages.rs`
  names it (`bindings.md`, "A third-party enum with data is opaque
  unless an override says not"). The plan's file list missed that stub
  file; `tests/vocabulary_stubs.rs` failed until it was added, and the
  regeneration was run again. Not `api.rs`, so inside V-boundaries.
- **The trash walk's views moved to the manual order.** All steps of a
  golden-path walk run in one second of the replay's clock, so under
  "last edited" two notes tie and stand in the order of their random
  ids: the ranges of the new create and restore steps changed from run
  to run. Under the manual order a new note ranks above the others and
  the walk is the same every run (checked six times). Steps 1–15 answer
  the same under either order.
- **No `CoreNotes` method lost its last caller.** The editor still sends
  the single-note commands (V7), the `#` picker sends `AddLabel`, and
  the card sends `Restore`/`DeleteForever`; the checklist's "drop an
  extension no caller uses" had nothing to drop.
- **Two shell sentences became unreachable and were removed** from
  `trash_actions.dart`: "N notes were no longer in the trash." and the
  silent pass over `NoteNotInTrash`. `EmptyTrash` names no ids, so the
  core never answers `NoSuchNote` or `NoteNotInTrash` for it. No
  sentence a person can still meet was reworded.
- **A whole-command refusal of `EmptyTrash` needed a sentence.** It
  reuses the generic "N notes could not be deleted. Try again." with
  the count the question named, and `SignedOut`'s own sentence.
- **One widget test was deleted, not rewritten:** "a note opened while
  the run is out keeps the list quiet until the run ends". Its subject
  was the run's view pause nesting inside the editor route's pause; the
  batch no longer pauses, and with one command the core's events and
  reply arrive together, so a withheld reply with events already out
  models nothing a real core does.
- **Fault test.** No existing helper faults a delete part-way; the new
  `application_empty_trash.rs` adds a `BEFORE DELETE` trigger on the
  later note's `sync_records` row through a second connection. A
  mutation to one transaction per note made that test fail (the earlier
  note was gone), so it tests the one-transaction claim.

## Rebase onto main `adbb5139`

At the lead's request, after B128 landed on top of `7a590648`.
`git rebase adbb5139` applied with no conflict: B128's change to
`_openLabels` and this task's removal of `run: _sendEach` both stand.
New tip `a6612b15`, still one commit. Run after it:

```yaml
fvm dart format .:              0 files changed
fvm flutter analyze:            no issues
fvm flutter test:               2242 passed
cargo test --no-fail-fast:      1848 passed, 0 failed, 60 ignored
```
- 2026-10-10 review round 1 at a6612b15: exit back, 2 findings (notes-list.md still says a batch pauses the view at 229 and 886-888; messages.rs:947 is 126 characters). No RFC. The reviewer ran its own probes and skipped the emulator step.

## Review round 1

```yaml
finding 1, notes-list.md says a batch pauses the view:
  fixed. "Pauses nest" now names the drag alone; the labels-count
  paragraph says "a drag pauses the view too". Only the drag pauses
finding 2, messages.rs:947 at 126 characters:
  fixed, wrapped to 80; bindings regenerated once (the doc line is
  copied into messages.dart). awk over the added lines of every
  touched core/ and mobile/ file, generated code and the fixture left
  out: no line over 80
rebase:
  onto 6271aaa7 (T082, T080), no conflict; T080's admission rules and
  counts in notes_list_selection_test.dart and trash_view_test.dart
  merged cleanly beside the batch answers
new tip: 86f316a7, one commit
checks after it:
  cargo fmt --check:                         clean
  cargo clippy --all-targets -- -D warnings: clean
  cargo test --no-fail-fast:                 1848 passed, 0 failed, 60 ignored
  cargo build -p keepclone-flutter:          ok
  fvm dart format .:                         0 files changed
  fvm flutter analyze:                       no issues
  fvm flutter test:                          2244 passed
  cairn arch check:                          no findings
```
- 2026-10-10 review round 2 at 86f316a7: exit accept, 0 findings, no RFC. The reviewer ran its own probes; the emulator step was the executor's only.
