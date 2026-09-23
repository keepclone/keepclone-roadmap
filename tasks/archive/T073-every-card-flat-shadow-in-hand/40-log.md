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

## Review

Fresh reviewer, branch `review/T073`: `0ef8704` rebased onto
`46b3ce5` (only D017's doc line between), one commit `01449a9`, the
executor's message unchanged. No defect fixed, so no code changed.

Gate (on `01449a9`):

```text
fvm dart format .     Formatted 203 files (0 changed)
fvm flutter analyze   No issues found!
fvm flutter test      +1341: All tests passed!
greps                 "? 0 : null": none; the shadow phrases: none,
                      also with each doc's lines joined
boundary diff --stat  46b3ce5..HEAD over editor, app_theme, list/drag,
                      trash_view: empty
```

Mutations, each applied alone to `lib/`, the two test files run, then
restored (script `T073r-mutations.sh` in the scratchpad):

| mutation | red |
| --- | --- |
| coloured card back to `fill == null ? 0 : null` | coloured flat, light and dark |
| uncoloured card at the in-hand elevation | uncoloured flat, selected flat; mid-drag, drop, cancel, held-card |
| hairline dropped | uncoloured outlined, light and dark |
| selected card at the in-hand elevation | selected flat, light and dark; held-card |
| `_float` without `inHand` | the copy in the hand casts a shadow |
| `colours.shadow` in both modes | dark halo |
| elevation from `selected`, not `inHand` | selected flat, light and dark; held-card |
| `release()` leaves the overlay entry | after the drop; cancel shadow; the existing cancel test |

All eight red, the held-card test among them (M2, M4, M7).

On paper: every `NoteCard` site (masonry :204 for notes, archive and
labels; trash_view :216; `_float`) passes no `inHand` but `_float`, so
elevation is 0 everywhere else whatever the fill or brightness;
`selected` never reaches `_elevation`. The in-hand values equal
`RowInHand`'s (6, `shadow` in light, `onSurface` at 0.35 in dark).
They are stated twice on purpose: `list` and `editor` both reach only
`core`, `pictures` and `sync` in common, none of which owns theme, and
neither reaches `app` (`app_theme.dart`); a shared home is a new edge.
`_side` is unchanged.

Frames (`T073-frames/`): at rest every card is flat in both modes,
Default set off by its hairline, colours by their fill, the selected
card by its border. In hand, light: a clear soft shadow under the card,
reads as lifted. In hand, dark: the halo is there as a faint lighter
band along the lower edge, most visible where the card overlaps
another; on the bare ground it is barely seen at phone size, and the
gold selected border does most of the lifting. Readable, but faint;
V3 stays the maintainer's call.
