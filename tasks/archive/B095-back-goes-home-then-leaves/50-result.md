# Result

## Commit

`10e2b63 (8ef7748 rebased onto 01449a9, no conflict; mobile gate re-run green)` on `review/B095`, on
46b3ce5 (the executor's cc24aa6 rebased, with the review's changes
squashed in; 40-log.md, Review).

```text
fix(notes): send back from trash, archive or a label to notes first

Back left the app from every drawer destination, as the old client's
did. Keep's rule is one step to Notes, then out: back from a label,
Archive or Trash now shows Notes, and only back from Notes leaves.

The order is the drawer, then a selection, then the destination. A
PopScope that cannot pop keeps the drawer open on back, so the screen
closes it itself through its Scaffold's key.

Closes B095
```

## Summary

`NotesListScreen`'s `PopScope` lets the pop through only on Notes with
nothing selected. Otherwise back takes one step: an open drawer
closes, else a selection clears, else the screen goes to Notes through
`_show(NotesDestination.notes)` — the drawer tile's own call, so Notes
opens at the top, the trash is left, the plus returns and the drawer
marks Notes. The veto table V1-V5 stands as prepared.

## Changes

```yaml
mobile/lib/notes/list/notes_list_screen.dart:
  a GlobalKey<ScaffoldState> on the Scaffold; canPop is
  !selecting && showing Notes; _stepBack takes the first step that
  applies (drawer, selection, Notes)
mobile/test/notes/list/notes_list_back_test.dart (new):
  ten tests through tester.binding.handlePopRoute(), over a host
  route, on a hand-written fake core (the tenth, the editor over
  Archive closing onto Archive, added in review)
mobile/test/notes/list/trash_view_test.dart:
  the two "back from Archive/Trash leaves the screen" tests removed;
  the host's comment says what it is still for
mobile/doc/architecture/notes-list.md:
  "Selecting notes": back clears the selection and the destination
  stays; "One screen, several destinations": the rule and its order;
  new trap "A PopScope that cannot pop keeps the drawer open", bound
  to notes_list_screen.dart
```

## Tests

```yaml
fvm dart format .: changes no file
fvm flutter analyze: No issues found
fvm flutter test: all green (1339; 1331 before, +10 new, -2 removed)
new tests red first: six of nine against 340f469; the Notes, the
  Notes-drawer and "twice from Archive" claims hold today (40-log.md)
mutations: M1-M5 each caught (40-log.md)
greps: 10 testWidgets; the three "returns nothing" lines return nothing
cairn context notes_list_screen.dart: lists the new trap
cairn arch check: 10 notices, all in core/ slice registries, none new
```

Not checked on a phone. What to try there:

- Archive, back: Notes, at the top; back again: the app closes.
- Trash, back: Notes, the trash bar gone, the plus back.
- A label, back: Notes, and the drawer marks Notes.
- Archive, open the drawer, back: the drawer closes, Archive stays.
- Notes, open the drawer, back: the drawer closes, the app stays.
- Archive or a label, long-press a card, back: the selection clears;
  back again: Notes.
- Android 14+ predictive back: no "back to home" preview off Notes, the
  preview on Notes.

## Documentation

`mobile/doc/architecture/notes-list.md` as above. The card paragraphs
(T073's) were not touched.

## Follow-up

None filed. B057's back edge (the batch run) has to keep this order
when it lands on the same handler.

## Device check, 2026-09-24, build 044e912

Walked by the maintainer on a Galaxy S23.

- Steps 1 to 4: pass.
- Step 5: broken. Back with the drawer open on Notes closes the app; filed as B104.
- Step 6: pass on Archive and Notes. A label view could not be tested because it showed no notes; filed as B102.
- Step 7: skipped, and accepted.

## Device check, 2026-09-24, build e6a87a6

```yaml
date:    2026-09-24
by:      the lead's agent
build:   a debug build of main at e6a87a6, APK sha256
         1db3685b2b597c9f6f9ea8ba6c74050a45f133bfbd6bae0cb724d5acd3171cc8
device:  emulator-5554
frames:  {keepclone}/screenshots/checks-e6a87a6
```

- **Steps 6 and 3 on the label view `ug`: PASS.** Long-press a card:
  back cleared the selection, back again went to Notes, and the drawer
  marked Notes. Frames: `B095-label-selected.png`,
  `B095-label-back-clears.png`, `B095-label-back-notes.png`,
  `B095-label-back-drawer-marks-notes.png`.
