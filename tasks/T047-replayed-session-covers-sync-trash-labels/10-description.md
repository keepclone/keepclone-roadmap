# Record sync, trash, labels and checklists for the tests' replayed session

# Abstract

The mobile widget tests answer for the core with values a test writes
by hand, and only one short walk — open the list, type one note — is
recorded from the real core and checked against it. So a test of
syncing, a picture arriving, the trash, labels or a checklist can be
green against an answer the core never gives: a checklist row with the
wrong parent, a trash reply missing a field, a sync pass whose events
arrive in another order. Recording those walks gives a test real values
to draw, and fails `cargo test` the day the core's answer moves.

# Context

Checked on main at 464892b1 (2026-10-09).

## How the recording works today

```yaml
recording:
  file: core/crates/keepclone-core/fixtures/golden-path.json
  written: by hand, in the core's own JSON for its messages
  proven: core/crates/keepclone-core/tests/golden_path.rs replays each
    step through a real Session (real document and database, a fake
    server and a fixed clock in-process) and fails when a reply or an
    event differs; the failure prints what the core did answer
  needs: cd core && cargo test - no running server, no device
  holes: "$name" stands for a value the core makes up (an id); the Rust
    replay binds it, the Dart side uses the name itself as the value
  never_in_it: secrets (no enrolment), encoded bytes (no picture data)
dart_side:
  decoder: mobile/test/support/golden_path.dart - JSON into the
    generated Dart classes; an unknown message name throws
    UnimplementedError
  fake: FakeCoreClient.replaying() in mobile/test/support/
    fake_core_client.dart - answers in the file's order only, and
    throws when the shell sends something else
  used_by: mobile/test/core/golden_path_test.dart only, through a
    test-only widget (the "probe"), not a screen
covers: openView, viewCount, createNote, openNote, two edits (title,
  one line), note, viewWindow, closeNote, closeView - ten steps
```

"Golden path" also names a different check: the device walk in
`mobile/tool/golden_path_check.py`. This task is not about that one.

## What every other test uses instead

Forty-two test files build a `FakeCoreClient(answering: ...)` and
answer each command with hand-built values:

```yaml
mobile/test/notes/editor/note_fixture.dart: noteSaying, checklistOf,
  rowOf, pictureOf - a Note and its checklist rows as a test writes them
mobile/test/sync/status_fixture.dart: aStatus - a sync Status
mobile/test/notes/pictures/picture_fixture.dart: picture bytes, arrivals
```

Nothing checks these against the core. `F112` (V12) found that a real
screen cannot drive the recording either: the file answers only in the
probe's order, and the list sends its commands in another.

## What changed since the task was filed (2026-09-22)

- The trash screen, the labels screen (`F120`), the checklist editor
  (`F122`) and the `#` label picker, also in checklist rows
  (`F134`), all landed with hand-built answers. None added a step.
- `F139` (`trashedAt`), `B041` (`view`), `B102` (`archivedCount`) and
  `B111` (`anchorId`) changed fields the file carries; the Rust replay
  caught each, which is the mechanism working.
- `F117` closed the Flutter transition; the file stayed in `core/`.
- `B043` (in review) adds a read, `MarksOn`, which the editor sends to
  show bold, italic and underline as on. It added no step.
- `B044` (in progress) moves the label picker in the editor screen; it
  sends nothing new.
- `T083` (backlog) makes the hand-built fakes refuse what the core
  refuses. It is separate: this task records values; it does not change
  the existing fakes.

Decided in preparation (2026-10-09), each open to veto in `30-plan.md`:
one file per walk; another device's actions done by the Rust test, not
written as steps; a test may take one recorded reply by name, besides
replaying a walk in order.

# Goal

The walks the screens are tested against are recorded from a real core
session, and a widget test can draw those recorded values.

# Acceptance Criteria

- Recorded walks exist, each checked by `golden_path.rs` against a real
  `Session`, for: a sync pass that brings in another device's note and
  its later edit into the open note; a picture another device attached
  arriving on this one; a note trashed, seen in the trash, restored; a
  label created, put on a note, filtered by and renamed; a checklist
  with an indented row and a ticked row, so both `uncheckedRows` and
  `checkedRows` hold rows, a parent and a context row among them.
- The existing typing walk is kept, and once `B043` is on main it reads
  `MarksOn` over a styled word.
- `fvm flutter test` decodes every step of every recorded walk, so a
  message name the Dart decoder lacks fails the suite rather than the
  first test that happens to replay it.
- A widget test can answer a command with one recorded reply, picked
  by name, without replaying the steps before it.
- A widget test of the checklist editor draws a recorded checklist
  note.
- The pages that describe the recording say what it is now.

# Evidence

- `core/crates/keepclone-core/fixtures/golden-path.json` - ten steps,
  `uncheckedRows: []`, `checkedRows: []`
- `mobile/test/support/golden_path.dart` `_unknown` and the `_command`,
  `_reply`, `_event`, `_operation` switches - only the ten steps' tags
- `mobile/test/core/golden_path_test.dart` - the only user of
  `FakeCoreClient.replaying()`
- `F112`'s `30-plan.md` V12 - a real list cannot drive the file's order
- `F122`'s `30-plan.md` V8 - no `showCheckboxes` step, because a step
  added to the one file changes every later step's recorded reply
- `B043`'s `50-result.md` - "No golden path step (V10)"
