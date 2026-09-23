# Plan

Read at 7b8e129: `OpenNotesView.pausedDuring` resumes through `resume()`,
which drains only at zero, so the nesting is right and no fix is planned.

## Tests

1. `mobile/test/notes/list/open_notes_view_test.dart`, beside "two pauses
   stay quiet…": `pausedDuring` run under a standing `pause()`, a view
   change raised inside it; after it returns the view is still paused and
   has sent nothing, and one more `resume()` sends one count and one
   window.
2. `mobile/test/notes/list/trash_view_test.dart`, group "Empty trash": the
   run's first `DeleteForever` withheld, a card tapped mid-run opens the
   editor, leaving it sends no `ViewCount`; releasing the run redraws
   once and the trash says it is empty.

## Mutations each must be seen red under (then reverted)

- M1: `pausedDuring`'s `finally` as `_pauses = 0; await _drain();`.
- M2: an unconditional `await _drain();` after `await resume();`.
  `_drain`'s loop itself stops while `_pauses > 0`, so M2 may be
  equivalent; if it is, the log says so rather than weakening a guard.

## Gate

`cd mobile && fvm dart format .`, `fvm flutter analyze` clean,
`fvm flutter test` green. Test-only; nothing outside `mobile/test/`.
