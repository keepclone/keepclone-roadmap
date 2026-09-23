# Log — F141

## Drift against 76ed6dd (roady: plan older than F139's and F140's results)

The plan holds; only its line references moved.

- `editor_bottom_bar.dart`: `_openMoreSheet` is at :160, not :143. F140
  gave the bar `trashed` (the branch selector) and `onLabels`; F116 gave
  the *add* sheet its two picture rows. The more sheet itself did not
  move, and the heading goes where the plan put it.
- `sync_words.dart`: `relativeTime` still at :262, unchanged.
- F139: `Note.trashedAt` is generated (`PlatformInt64?`, seconds); F140:
  `OpenNoteEditor.trashed` / `acceptsEdits` read it in `_show`, and
  `note` exposes the last note drawn, `updatedAt` included. Nothing to
  merge by hand.
- B076 (the `#` picker) and F132 touch nothing this task edits.
- The plan speaks of *giving* the editor an edge to `sync`. The edge
  already exists (F116 added it, through `sync_presence.dart`); this task
  adds `relative_time.dart` as a second `via` on it.

## The two-way edge with F135

F135 adds `sync -> editor` while `editor -> sync` stands. Checked
before placing the file: `doc/architecture/slices/schema.yml` has no
acyclicity rule, and `cairn arch check` (`cairn_lib/arch/model.py`)
checks only parent nesting for cycles, not `may_depend_on`. And the
cycle does not come from this task: `editor -> sync` predates it. So
`relative_time.dart` stays in `lib/sync/` as planned. Where a reader
might object is prose only — the labels and pictures edges say "runs
one way" of themselves; nothing says every edge must.

## Baseline

`dart format` 0 changed; `analyze` clean; `cairn arch check` 10 notices,
all in `core/doc/slices/`, 0 errors (unchanged after). The baseline
`flutter test` run reported 1261 passed, 1 failed; it ran while the test
file was being edited (its `_pump` already passed `now:`, the screen did
not yet take it), so that file failed to load as one failure. The
final run, 1319 passed and none failed, confirms it: the missing ~57
are that file's tests plus the 12 new ones.

## Red first

The five sheet tests were written before the heading: four red (no
heading at all); "a note never edited has no heading" is green by
construction and was made red by its own mutation below. The word tests
are over the moved function, so each was made red by a mutation.

Mutations, each run and reverted by a script (all RED):

| mutation | failing |
| --- | --- |
| sheet reads `DateTime.now()` | 4 |
| seconds passed as millis | 4 |
| live note reads `trashedAt` | 1 |
| trashed note reads `updatedAt` | 3 |
| both headings on a trashed note | 2 |
| never-edited falls back to "Edited just now" | 1 |
| the note taken once at open | 1 |
| `inMinutes <= 1` | 1 |
| the singular dropped | 3 |

## Not done here

The skill's status edits and `roady task review` were left to the lead,
who said to run no writing roady command; `00-meta.yml` is untouched.
