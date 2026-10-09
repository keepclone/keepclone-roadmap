# Result: T047

Branch `test/T047-record-the-other-walks`, one commit on main 2654b76c
(rebased with no conflict, review round 1 amended in); tip
`75323eef417614a6573f1174f8f3066fafde22e8`.

Steps the lead took over: the status changes, the store's commits and
`roady task review`. The commit in the repository was made here, with
the lead's permission.

## Commit

```text
test(core): record sync, pictures, trash, labels and checklists from a real session

Screen tests answered for the core with hand-built values, and only the
typing walk was recorded from a real Session and checked against it. A
checklist row with the wrong parent or a pass's events in another order
could stay green.

The golden path is now one file per walk: typing (now also a bold word
and the marks under it), sync, pictures, trash, labels and checklist.
The Rust replay runs every walk on an account of its own; another
device's actions are arrangements it runs before a named step, so no
secret and no bytes enter a walk. A pass's events are recorded apart
from the command's and reach a replaying test after the reply, as the
binding sends them. The Dart reader decodes every step of every walk,
takes one reply by its step's name, and the checklist editor is drawn
from the recorded note.

Closes T047
```

## Summary

The golden path is a directory of walks,
`core/crates/keepclone-core/fixtures/golden-path/<walk>.json`, written
by hand and filled in from the Rust replay's failure output (V5).

```yaml
typing:    15 steps (the ten of before, unchanged, then open, read,
           bold toggle, marksOn, close)
sync:      9 steps, 2 arrangements
pictures:  5 steps, 1 arrangement
trash:     17 steps
labels:    15 steps
checklist: 14 steps (the last but one asks MarksOn over plain text)
```

A pass is answered `accepted` at once. Its step records what the
command raised in `events`, which the binding sends before the reply.
What the pass's calls raised, up to `passFinished`, goes in
`eventsAfterReply`, which the binding sends after the reply. The
replaying fake raises the second list on a turn of the event loop after
the reply.

Where to look: `golden_path.rs` (the replay, the second device, the
arrangements), `golden_path.dart` (the decoder and the lookup by name),
`recorded_checklist_test.dart` (the screen test).

## Acceptance Criteria

| Criterion | Evidence |
| --- | --- |
| Recorded walks, each checked by `golden_path.rs` against a real `Session`, for sync, picture arrival, trash, labels and checklist | `cargo test -p keepclone-core --test golden_path`: 7 passed. Each walk failed step by step while being written (runs kept in the scratchpad), so the check can fail. Swapping the context row's hole `$party` for `$cake` in `checklist.json` fails step 12. Per walk: `sync` step 6 raises `noteChanged` with `origin: remote` for the open note and step 7 reads view 1 with "passport, charger"; `pictures` step 4 raises `attachmentsArrived [$picture]` and a transfer of 1 downloaded; `trash` step 9 has the card in the trash view, step 11 `trashedAt: 1700000000`, step 14 the card back in the notes view; `labels` step 8 card labels `["Groceries"]`, step 10 the label view counts 1, step 11 raises `labelsChanged`, step 13 card labels `["Food"]`; `checklist` step 12 unchecked rows `Party` and `cake` (parent 0), checked rows a context row on line 0 sharing `$party` and `balloons` (parent 0) |
| Typing walk kept; reads `MarksOn` over a styled word | `git diff f3c63e77 -M` of `typing.json` changes only the `about` lines, which it rewords and extends, and leaves steps 1-10 as they were; steps 11-15 add the bold toggle and `marksOn` answering `bold: true` (step named `marksOnTheBoldWord`) |
| `fvm flutter test` decodes every step of every walk | `test/core/golden_path_test.dart` "every step of every walk decodes". With the decoder's `labelsChanged` arm removed it fails: `UnimplementedError: CoreEvent.labelsChanged is in a walk and not here` |
| A widget test answers one command with one recorded reply, by name | `GoldenPath.reply(name)`; tests "a recorded reply is taken by its step's name, without the steps before it" and "a name no step has is refused, naming it". Neither method exists on the base |
| A widget test of the checklist editor draws a recorded checklist | `test/notes/editor/recorded_checklist_test.dart`: `NoteEditorScreen` answered with `checklist`'s `checklistNote` (and the same walk's `marksOnPlainText` for `MarksOn`); `cake` and `balloons` drawn one level in under `Party`, the greyed parent between "1 checked item" and `balloons`, one field for `Party` |
| (review round 1) No secret and no bytes in any part of a step, events included | `no_step_carries_a_secret` and `no_step_carries_bytes` go through `Step::values`. A planted `"bytes": [1], "secret": "s"` fails both, in a trash `events` entry and in a pictures `eventsAfterReply` entry. Both plants were removed |
| (review round 1) A replayed pass's events come after its reply, as from the binding | `golden_path_test.dart` "a replayed pass answers first, and raises its events up to passFinished after the reply, as the binding does". With the old order it fails: expected `[statusChanged]` by the reply, actual all five events |
| The pages that describe the recording say what it is now | `mobile/doc/slices/core/core.md` ("The fake answers the walks the core's own test replays"), `doc/toolbox.md` (the `cargo test` row), `core/doc/architecture/bindings.md`, and the doc comments of `golden_path.rs`, `golden_path.dart`, `fake_core_client.dart` |

## Changes

- `core/crates/keepclone-core/fixtures/golden-path.json` moved to
  `fixtures/golden-path/typing.json`, steps 11-15 added; five new walks
  beside it.
- `core/crates/keepclone-core/tests/golden_path.rs`: replays every file
  in the directory, each on an account of its own; drives a pass's calls
  to its end inside the step, their events kept apart as
  `eventsAfterReply`; opens a second device (recovery code, minted key)
  at the first `before` and runs the named arrangement; tests for holes,
  arrangements, unique step names, no secret and no bytes in any part of
  a step.
- `mobile/test/support/golden_path.dart`: `GoldenPath.read(walk)`,
  `walks()`, `step(name)`, `reply(name)`, `GoldenStep.eventsAfterReply`;
  the decoder learns every tag the walks hold.
- `mobile/test/support/fake_core_client.dart`: `replaying` takes the
  walk; a pass's events are raised after its reply.
- `mobile/test/core/golden_path_test.dart`: three call sites follow the
  new signature; four tests added.
- `mobile/test/notes/editor/recorded_checklist_test.dart`: new, two
  tests.
- The three doc pages above.

## Tests

```yaml
core:
  cargo fmt --check: clean
  cargo clippy --all-targets -- -D warnings: clean
  cargo test --no-fail-fast: 1757 passed, 0 failed, 58 ignored (on 2654b76c)
  golden_path: 7 tests (3 on the base)
mobile:
  fvm dart format .: clean (0 changed)
  fvm flutter analyze: no issues
  fvm flutter test: 2078 passed (6 added)
cairn arch check: no findings
by hand: none; no stack, no device (V4)
```

## Documentation

Updated the pages named under the criteria. `bindings.md` keeps its
quoted analyzer output naming `golden_path.dart:127`: it is a recorded
run, not a description of the file.

## Follow-up

None filed.

## Noticed

- The core answers an empty body line as `spans: []`; the hand-built
  `lineSaying('')` and `noteSaying('')` in
  `mobile/test/notes/editor/note_fixture.dart` build one span with empty
  text. Seen in the trash walk's `trashedNote`. Left alone: the fixture
  is outside the Boundaries, and `T083` owns the fakes' fidelity.
- One record pass raises `statusChanged` three times (sync step 2),
  around a single `viewChanged`. Recorded as the core answers it.
