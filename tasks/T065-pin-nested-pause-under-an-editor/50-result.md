# Result

## Commit

```
test(notes): pin that a note opened mid-empty keeps the run's pause

A card tapped in the trash while Empty trash runs opens the editor
through pausedDuring, under the run's own pause. Nothing said the
editor's resume leaves that pause standing, so a resume that lifted
every pause would redraw the list in the middle of the run.

Closes T065
```

## Summary

Test-only. The nesting is right today. Two tests now pin it: one on the
view and one through the trash screen. Both are red when `pausedDuring`
lifts a pause it did not take. The description's second mutation (an
extra `_drain()` after `resume()`) is equivalent, because `_drain` does
nothing under a pause. The tests turn red once that guard is also
removed (see `40-log.md`).

## Changes

- `mobile/test/notes/list/open_notes_view_test.dart`: "a route left
  under a standing pause leaves that pause standing, and the last
  resume drains once".
- `mobile/test/notes/list/trash_view_test.dart`, Empty trash: "a note
  opened while the run is out keeps the list quiet until the run ends,
  then redraws once". The run's `DeleteForever` is withheld, and a card
  opened and left sends no `ViewCount`. Releasing the run redraws once.

## Tests

`fvm dart format .` changed 0 files; `fvm flutter analyze` is clean;
`fvm flutter test` passed all 1072 tests. Each mutation was run by hand
and reverted, as `40-log.md` records.

## Documentation

None. No behaviour changed, and `pausedDuring`'s doc comment already
says the resume is counted.

## Follow-up

None.
