# Log: F135

## Cut and drift

Cut from `76ed6dd` (main, carrying F125 `e9f2ba1`, F139 `09c7c8f` and
F116 `76ed6dd`). F139's entry shape is `NoteWithPicturesTooLarge
{noteId, pictureCount}`, as V2 assumed; the plan's names hold.

Line drift against the plan and the 2026-09-23 re-check at `f7d96e7`:
none in the sync files. `sync_screen.dart`'s summary sliver and
`SetAsideSection` are at :72-83; `set_aside_card.dart`'s `heldRows` at
:52, `nothingIsSetAside` at :84, `_RowCard` at :182.

What F116 changed under the plan: `NoteEditorScreen` now takes an
optional `presence` (the list hands it across the push so a picture can
say "waiting for space"), and with it `editor -> sync` via
`sync_presence.dart` is a declared edge. Consequences, both inside the
plan's boundaries:

- The card hands this screen's presence to the editor as the list does,
  so `SetAsideSection` takes the presence instead of the bare core
  (`core` read off it).
- The new `sync -> editor` edge makes the two slices reach each other.
  `cairn arch check` has no cycle rule and is clean with it; recorded
  for the lead rather than decided here.

## Baseline

At the cut: `dart format` 0 changed, `flutter analyze` no issues,
`flutter test` 1307 passed; `cairn arch check` 10 findings, all
"unused" notices in core's registry. The first test run overlapped the
first edits to `lib/sync` (started before them, collected after); it was
green, so no failure predates the branch.

## Red runs

All six new tests fail on the cut (no card is drawn). Each load-bearing
test was also seen red against a deliberate break of the finished code,
run on `test/sync/sync_screen_test.dart`:

| Test | Mutation | Red |
|---|---|---|
| T1 each is named by its id head and says how many | itemCount draws at most one entry | T1, T3 |
| T2 one of them alone means something is set aside | empty rule tests held and quarantined only | T2 |
| T3 Open note opens the editor on that card's note | every card carries the first entry's id | T1, T3 |
| T4 a status that no longer names them takes their cards away | entries copied once into a `late final` in the state | T4 |

## Store

The status edit to `in-progress` in `00-meta.yml` was refused by the
session's permission guard (a shared resource), and the lead's
instruction was not to run a writing roady command, so `roady task
review F135` was not run either: the status still reads `ready`.

## Review

Fresh reviewer, on `review/F135` cut from `d1d48d2`.

### Gate

- `fvm dart format .` 0 changed; `fvm flutter analyze` no issues;
  `fvm flutter test` 1313 passed — at `d1d48d2`, and again after the
  change below.
- `cairn arch check`: the same 10 core-registry "unused" notices;
  `sync -> editor` declared and used.
- `grep -rln note_editor_screen.dart mobile/lib/sync`:
  `set_aside_card.dart` only. No line over 80 characters.

### Mutations

Each on `set_aside_card.dart`, run on `test/sync/sync_screen_test.dart`,
restored after.

| # | Mutation | Red |
|---|---|---|
| T1 | itemCount draws at most one entry | T1, T3 |
| T2 | empty rule tests held and quarantined only | T2 |
| T3 | every card carries the first entry | T1, T3 |
| T4 | entries copied once into a `late final` in the state | T4 |
| order | cards drawn before the held and quarantined rows | "they follow the held and quarantined rows" |
| refused | a refused rows read draws its sentence alone | "a list of rows the core will not give leaves them drawn" |
| presence | `_open` hands the editor no presence | green at `d1d48d2`; T3 after the change |

### Change

- T3 now also checks that the pushed editor holds this screen's
  presence (`identicalTo(world.presence)`), and is named for it.
  Before, dropping `presence:` from `_open` left every test green, and
  a picture "waiting for space" would have said nothing in an editor
  opened from here.

### Re-derived on paper, no defect

- The cards come from `widget.notesWithPicturesTooLarge` on every
  build; `SyncScreen` redraws on the presence, so a status without the
  note drops the card, also while the editor is on top of it.
- `nothingIsSetAside` needs a finished read, no trouble, and all three
  lists empty; a refusal sentence heads the list and the cards still
  draw under it (`_say` clears the rows, so none from an older read
  survive under the sentence).
- Title through `recordTitleFor(RecordKind.note, id)`; the sentence's
  singular and plural are `frontend/`'s `tooLargeSentenceFor` verbatim.
- The action is a text button; no icon-only control was added.
