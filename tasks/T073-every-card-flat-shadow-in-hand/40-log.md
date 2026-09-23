# Log — T073

## Start

- Branch `feat/T073-every-card-flat-shadow-in-hand` cut from `340f469`
  (main). The plan was written against `eeb7e5d`; `git diff --stat
  eeb7e5d 340f469` touches only editor and sync files (F141), none the
  plan names. No line drift: `_side` is at `note_card.dart:252`,
  `_elevation` at :263, `_float` at `masonry_section.dart:283-300`,
  the docs at settings.md:142-150 and notes-list.md:339-341. The plan
  holds.

## Baseline (340f469, before any edit)

```text
fvm dart format .      203 files, 0 changed
fvm flutter analyze    No issues found
fvm flutter test       +1331: All tests passed!
grep "? 0 : null"      note_card.dart:263 (expected: the rule this
                       task removes)
grep shadow phrases    notes-list.md:340 "no shadow of its own"
                       settings.md: no hit, although the sentence is
                       there: "keeps the / card's shadow" is broken
                       across lines 147-148, so that half of the gate
                       line cannot fail. Checked by eye at the end
                       instead (and by `grep -z`).
```

## Frames (rendered right after the NoteCard change)

In the scratchpad, `T073-frames/` (412 dp wide at 2x, Roboto loaded,
the app's themes, shadows switched on inside the frame test):

```text
/tmp/claude-1000/{keepclone}-agent1/bcec0291-e24b-463a-b16d-dedde0501bfa/scratchpad/T073-frames/
  light-rest.png             Default, Chalk, Coral, a selected Default
  dark-rest.png
  light-in-hand-default.png  the real NotesListScreen mid-drag, a
  dark-in-hand-default.png   Default card in the hand
  light-in-hand-coral.png    the same, a Coral card in the hand
  dark-in-hand-coral.png
  T073_frames_test.dart      the scratch test that drew them; copied
                             into mobile/test/ to run and removed
```

Icons draw as boxes (no MaterialIcons font in a widget test); nothing
the frames judge is an icon. The dark halo reads, faintly, under the
Coral card; V3 is the answer if it is too faint.

## Tests first

- The new hairline tests went red against `NoteCard` with `inHand`
  added and ignored, and today's `fill == null ? 0 : null`. The drag
  file's drop, cancel and held-card checks pass on today's code (the
  fake's cards are uncoloured, so flat already); they are carried by
  the mutations instead.
- The plan's mutation "set the flag from `selected` rather than from
  `_float`" cannot turn a mid-drag check red: the lift clears the
  selection, so no list card is selected while one is in the hand. A
  test of a held card that has not yet moved (selected, not lifted)
  was added to the drag file to catch it there; the hairline file's
  selected test catches it too.
- All eight mutations went red (table in `50-result.md`).

## Gate

```text
fvm dart format .     203 files, 0 changed
fvm flutter analyze   No issues found
fvm flutter test      +1341: All tests passed! (baseline 1331, +10)
greps                 none; settings.md also checked with lines joined
boundary diff --stat  empty
```

Committed on the branch as `0ef8704` (the brief asked for one squashed
commit); the pre-commit hook's `cairn arch check` reported no findings.
The status is left at `in-progress`: this run was told to run no
writing roady command, so `roady task review` is the lead's.
