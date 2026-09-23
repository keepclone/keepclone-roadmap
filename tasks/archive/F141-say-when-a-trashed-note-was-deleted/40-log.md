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

## Review

On `review/F141`, from 1e52721; squashed to one commit on 76ed6dd.

### Gate (at 1e52721, then again after the fix)

- `fvm dart format .` 0 changed; `fvm flutter analyze` no issues;
  `fvm flutter test` 1319 passed, then 1320 with the test below.
- `cairn arch check`: the 10 standing core notices, no errors.
- `grep -rn "String relativeTime" mobile/lib`: one line,
  `lib/sync/relative_time.dart`.

### Defect: the heading dated a note just typed into by its previous edit

The heading read `updatedAt` off `OpenNoteEditor.note`, the last note
drawn. A keystroke the core takes as asked re-reads nothing (only
`automatic`, `refused`, `remote` and `notOpen` reconcile), so a note
last edited three hours ago and typed into now said "Edited 3 hours
ago", and a new note typed into said nothing. Keep, and the old client,
date the edit just made.

Fix: `OpenNoteEditor.readAgain()` reads the note from the core without
drawing it (a refusal falls back on the drawn note); the bar takes
`readStamps` in place of the two stamps and awaits it when More is
tapped. The branch stays the drawn note's `trashed`, as F140's lock is.
Test "a note typed into since it opened was edited just now", red
before the fix ("Edited just now" not found). `editor.md` says so.

### Mutations (after the fix; each run and restored by script, all RED)

| mutation | failing |
| --- | --- |
| sheet reads `DateTime.now()` | 4 |
| seconds passed as millis | 5 |
| live note reads `trashedAt` | 2 |
| trashed note reads `updatedAt` | 3 |
| both headings on a trashed note | 2 |
| never-edited falls back to "Edited just now" | 1 |
| the note taken once at open (`_note ??= note`) | 1, a label-chip test |
| `inMinutes <= 1` | 1 |
| the singular dropped | 4 (3 here, 1 in `sync_words_test`) |
| the sheet reads the drawn note, not a fresh read | 1, the new test |

The same nine at 1e52721 were all red with the executor's counts. After
the fix "the note taken once" no longer reaches the heading (the stamps
come from the fresh read); the last row is what now guards it.

### Checked, no change

- Units: `Timestamp` is Unix seconds (`keepclone-document` model.rs);
  `trash` stamps `account.seconds()`; `Note.updated_at` and `trashed_at`
  are documented as seconds in messages.rs and the generated Dart, so
  `* 1000` is right.
- `relativeTime` moved with its code unchanged (its doc comment widened
  to both callers); it matches `frontend/lib/core/util/relative_time.dart`
  word for word, and the heading's padding and style match the old
  sheets.
- A note trashed elsewhere while the sheet is up: the sheet stays, on
  the live branch it opened with ("Edited …", Delete, Labels); nothing
  pops it. The heading was true when it opened; the stale entries are
  F140's, left to the lead as a finding.

### Rebase onto eeb7e5d (F135, F142)

fb439ec rebased to 340f469. One conflict, in
`mobile/doc/slices/sync/sync.md`'s layout: F135's `sync_words.dart` line
("the status sentences, the set-aside reasons and the too-large
sentence") is kept, with F141's `relative_time.dart` line under it.
`sync_words.dart` merged cleanly: it imports `relative_time.dart`, and
F135's `picturesTooLargeFor` needs no `relativeTime`. The only
`String relativeTime` in `mobile/lib` is still `relative_time.dart`.
The slice files merged cleanly: sync's `meta.yml` has F135's
`sync -> editor` edge through `note_editor_screen.dart`, and editor's
has `relative_time.dart` on its `sync` edge. Gate after the rebase:
format 0 changed, analyze no issues, `flutter test` 1331 passed,
`cairn arch check` the 10 standing core notices. Re-run mutations: the
seconds passed as millis is red (5), and the drawn note read instead of
a fresh read is red (1, the "typed into since it opened" test).
