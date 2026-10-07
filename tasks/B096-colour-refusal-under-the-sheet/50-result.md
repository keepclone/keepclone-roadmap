# B096 result

## Commit

On `fix/B096-colour-refusal-under-the-sheet`, rebased onto main
6efa77af: `1e3139f4` below, then the tip `10a5fd34`, `test(editor):
make the trash-under-the-question test able to fail` (review round 1;
it names B096 without a closing keyword).

```text
fix(notes): say a refused colour where it can be seen

The colour sheet stays open and the list says a refused or unanswered
colour run on its own Scaffold, so the sentence was drawn under the
sheet. In the editor a trash pulled from another device said so under
an open sheet too, and every later swatch was refused in silence.

The sheet now closes itself when its opener answers that the colour
did not take; the list answers so for a run that was not clean. The
editor's trash flip closes the popups over it, as the lock does.

Closes B096
```

## Summary

- The colour sheet's `onChosen` answers `Future<bool>`: whether the
  colour took. On false the sheet pops itself, only while it is the top
  route.
- The list answers `outcome?.isClean ?? false` from its existing `_run`.
  `_run`'s sentence and `holdOnly` are unchanged.
- The editor answers true; its `_followTheTrash` now calls the lock's
  popup routine, renamed `_closePopupsOverTheEditor`.

Steps the lead's brief took over: the branch was cut from ae5d984f
(main's tip); no `roady task start` / `roady task review`; the commit is
made by this session under the permission the lead passed on.

## Acceptance Criteria

- **List, refused or unanswered run closes the sheet; sentence on screen;
  refused notes stay selected.** Tests `a colour refused for one note
  closes the sheet, says so where it can be seen, and leaves that note
  selected` and `a colour the core does not answer closes the sheet and
  says so where it can be seen` (`notes_list_selection_test.dart`):
  swatch absent with `skipOffstage: false`, the sentence `hitTestable`,
  the refused note selected. Both failed on ae5d984f (the swatch still
  found).
- **List, a clean colour leaves the sheet open.** The existing `each tap
  writes to every selected note and it stays open` passes unchanged; the
  sheet's own `each tap reports, moves the tick and leaves it open`
  passes.
- **Editor, trash from another device closes the sheet, sentence on
  screen, no `SetColour` after.** Test `the colour sheet open when the
  trash lands closes, the sentence is said where it can be seen, and no
  colour is sent` (`note_editor_screen_test.dart`). Failed on ae5d984f
  (the swatch still found). Its fake now refuses `SetColour` on a
  trashed note with `NoteInTrash`, as the core does.
- **Docs say when the sheet closes.** `notes-list.md` (the bold
  paragraph under "A batch is one command per note"), `editor.md` (the
  trash flip, the lock's popup paragraph, "The note's colour"), the
  sheet's doc comment, and `doc/slices/colour/colour.md`.
- **Red first; checks clean.** Red run: 4 failures, the three above plus
  `two refused colours close the sheet once, not the list`. `fvm dart
  format .` (one test file reformatted), `fvm flutter analyze` (No issues
  found), `fvm flutter test` (see Tests), `cairn arch check` (no
  findings).

Risk guards (pass on the base too, as expected):
`a refusal that lands after the sheet was put away leaves open what was
opened since` (the overflow menu stays), `a trash with nothing open over
the editor closes nothing`. The sheet's own `a colour that did not take
closes it, and nothing under it` covers the contract in the colour
slice.

## Changes

```yaml
mobile/lib/notes/colour/note_colour_sheet.dart:
  NoteColourChosen answers whether the colour took; false pops the
  sheet while it is the top route
mobile/lib/notes/list/notes_list_screen.dart:
  the colour run answers isClean to the sheet
mobile/lib/notes/editor/note_editor_screen.dart:
  the trash flip closes the popups over the editor; the routine is
  renamed _closePopupsOverTheEditor; _openColours answers true
mobile/test/notes/list/notes_list_selection_test.dart: four tests
mobile/test/notes/editor/note_editor_screen_test.dart:
  two tests; the fake refuses SetColour on a trashed note; the more
  sheet's Delete test now checks, before any tap, that the flip closed
  the question and the trash sentence can be tapped (red with the
  close removed from _followTheTrash)
mobile/test/notes/colour/note_colour_sheet_test.dart:
  the opener answers; one test for a colour that did not take
mobile/test/auth/no_secret_is_rendered_test.dart:
  the refused walk closes the colour sheet only if it is still up
mobile/doc/architecture/notes-list.md, editor.md,
mobile/doc/slices/colour/colour.md: as above
```

## Tests

```yaml
fvm dart format .:   0 changed on the final tree
fvm flutter analyze: No issues found
fvm flutter test:    All tests passed, +1864, on the rebased tip
cairn arch check:    no findings
device:              none; the plan names no device step (the refusal
                     needs a second device and a race)
```

The first full run had one failure, `no_secret_is_rendered_test.dart:
and a list whose writes were refused renders nothing either`: its walk
tapped at (10, 10) to close the colour sheet that the refused colour had
already closed, and so hit the selection bar. The walk now closes the
sheet only if it is still up.

## Documentation

Updated as listed. `B057`'s task text was left alone: its colour edge
(the next swatch colouring only the refused notes) cannot happen now,
which its preparer re-checks, as the plan says.

## Follow-up

None filed.
