# Pin that an editor opened from the trash during Empty trash keeps the run's pause

# Abstract

A tap on a trashed card opens the read-only editor through
`OpenNotesView.pausedDuring`, and that tap is not behind the trash's
`_busy` flag, so it can land while Empty trash's run holds its own pause.
Nothing pins that the editor's resume leaves the run's pause standing.

# Context

- `mobile/lib/notes/list/open_notes_view.dart:218-243`: `pause()` counts
  up; `resume()` counts down and drains only at zero; `pausedDuring` is
  `pause()`, the route, `resume()` in a `finally`.
- `mobile/lib/notes/list/trash_screen.dart:186-201`: `_emptyTrash` pauses
  after the question is answered and resumes once `actOnEach` is done.
  `:106-119` `_read` opens the editor through `pausedDuring`; `:273` and
  `:430` wire the card's tap with no `_busy` check (only Restore and
  Delete forever are drawn off, `:434-437`).
- What the code does today, read at `d9e5509`: it nests correctly. Card
  tapped mid-run is pause 2; whichever ends first leaves 1 and draws
  nothing; the last one drains. No fix is expected.
- `mobile/test/notes/list/open_notes_view_test.dart:428-468` pins
  `pausedDuring` alone ("resumes the view once") and two bare `pause()`s
  ("two pauses stay quiet…"), never `pausedDuring` under a pause.

# Goal

A test fails if `pausedDuring`'s resume lifts a pause it did not take.

# Acceptance Criteria

- A test runs `pausedDuring` while the view is already paused, raises a
  view change inside it, and asserts that after it returns the view is
  still paused and has asked the core for nothing; one more `resume()`
  then drains once.
- Seen red against each mutation of `pausedDuring`'s `finally`:
  `_pauses = 0; await _drain();` in place of `await resume();`, and an
  unconditional `await _drain()` after it.
- Whether a widget test also drives it through the trash (card tapped
  while a `DeleteForever` of the run is withheld) is prepare's call.
- If reading at execution time finds the nesting wrong after all, the
  fix is in scope and this task says so.

# Evidence

Found reviewing F120 (`50-result.md`, "Where to look": every push over
the list and the trash resumes in a `finally`; `40-log.md` item 4). The
tests named above are the whole of `pausedDuring`'s coverage.
