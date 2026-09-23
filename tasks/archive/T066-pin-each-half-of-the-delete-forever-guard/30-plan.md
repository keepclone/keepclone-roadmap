# Plan

Since this task was filed, B071 moved the trash into the list: the handler
guard is `_once` in `mobile/lib/notes/list/trash_actions.dart`, the
drawn-off buttons are `_TrashMasonry` in `trash_view.dart`, and the tests
are in `mobile/test/notes/list/trash_view_test.dart` (group `one card`).

## Tests

1. Handler half: tap Delete forever on `a` and then on `b` with no pump in
   between, so the second tap lands on a button still drawn on. Assert one
   question is up and, once confirmed, one `DeleteForever` is out.
2. Button half: the existing second-tap test also asserts that `b`'s
   Delete forever `IconButton` has a null `onPressed` while the first
   delete is out, before its drawn-off tap.

## Mutations each must catch (each alone, seen red, logged)

- `if (_busy) return;` removed from `_once`: test 1 red.
- `widget.busy ? null :` removed from `onDeleteForever`: test 2 red.

## Boundaries

Test-only, `mobile/test/notes/list/trash_view_test.dart`. Production code
changes only if a half turns out to be missing.

## Done gate

- `cd mobile && fvm dart format .` (no diff)
- `cd mobile && fvm flutter analyze` (clean)
- `cd mobile && fvm flutter test` (all pass)
