# Log

## Baseline (6a34cb1, before the first code edit)

```text
fvm dart format .     Formatted 204 files (0 changed)
fvm flutter analyze   No issues found!
fvm flutter test      +1356 -2: Some tests failed.
```

The two failures are the new tests: the suite was started in the
background and the test file was edited while it was still compiling,
so this run already carried them. Nothing else in the tree was red.

## Red before the fix (6a34cb1 code, new tests)

`fvm flutter test test/notes/list/notes_list_back_test.dart`:

```text
Expected: true
Actual: <false>
00:07 +10 -1: what Android is told, with the list as the first route on
  Notes, an open drawer keeps back in the app, and back closes it and
  hands back to Android [E]
Expected: true
Actual: <false>
00:07 +10 -2: what Android is told, with the list as the first route on
  Notes, a drawer dragged open from the edge keeps back in the app [E]
00:09 +16 -2: Some tests failed.
```

Both fail on the first claim (the last `setFrameworkHandlesBack` is
still `false` with the drawer open). Archive, Trash, Work, the selection
case and the drawer-shut case were green already, as the plan expected.

## Mutation

`canPop: leaves` (the drawer term dropped) turns the same two tests red
(`+16 -2`); restored to `leaves && !drawerOpen`.

## Beyond the plan's claims

- Added a drag test for the plan's second risk: `onDrawerChanged` does
  fire for an edge drag, so the notifier covers it.
- Added "the list can go while its drawer is open" for the first risk:
  children unmount before the state, so the drawer's close-on-dispose
  never reaches a disposed notifier; no exception.
- The lifecycle set to `resumed` is reset by the test binding after
  each test (`resetInternalState` in flutter_test's post-test reset), so
  nothing leaks; no explicit teardown is needed or possible without an
  `ignore:`.

## Hunks outside the PopScope region

The notifier's field sits beside `_scaffoldKey` and its dispose at the
end of `dispose()`; both are single lines away from B081's region.

## Done gate (final tree)

```text
fvm dart format .     Formatted 204 files (1 changed)  -- the new test
                      file; a second run: (0 changed)
fvm flutter analyze   No issues found! (ran in 13.7s)
fvm flutter test      02:17 +1360: All tests passed!
grep setFrameworkHandlesBack (test)   127, 139: the new group's reads
grep onDrawerChanged -A 3 (screen)    752-754: sets _drawerOpen, reads
                                      the labels on open
cairn context notes_list_screen.dart  traps: ... "A drawer on the first
                                      route leaves back with Android
                                      while the PopScope can pop"
```
