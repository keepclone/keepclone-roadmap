# Result

## Commit

```text
feat(notes): give the trash a screen, and the labels one of their own

The drawer said Trash, Labels and Create new label were not built, so a
trashed note could not be restored or deleted for good and a label
could not be made, renamed or removed.

The trash is the list's own view under the Trash filter, with each
card's restore and delete forever in a row packed beneath it; it states
the account's window once and opens a note read-only. Empty trash is
one DeleteForever per note, since the core has no command over the
whole trash. The labels screen sends every write to the core and reads
Labels again after it: no name is folded, trimmed or compared here.

Closes F120
```

## Summary

Every acceptance criterion is met and every claim in the plan's list is
carried by a test seen red against a mutation (`40-log.md` has the
table). The twelve defaults (V1–V12) were taken as written, except V11,
which F118 had already decided the other way by landing first — the
plan's own rule for that case. No core message was missing.

Where to look:

- `trash_screen.dart` — the view under `ViewFilter.trash()`, the window
  line, `_TrashMasonry` (the packed height), `_emptyTrash` (through
  F118's `actOnEach`, paused and drained once).
- `labels_screen.dart` — `_write` is the whole of "a write": send, say a
  refusal, re-read `Labels` on success.
- `trash_screen_test.dart` "a trashed cell is exactly as tall" — the
  height claim over four arrangements.

`main` moved during execution (F114 landed). The branch is cut from
`aee658b` and merges onto the new `main` with one conflict in
`mobile/doc/architecture.md`'s index table; keep both rows.

## Changes

```yaml
new, mobile/lib/notes/list/:
  trash_screen.dart            the trash: its own OpenNotesView under the
                               Trash filter and the list's sort, the
                               window line, one masonry, Nothing in
                               Trash, Empty trash, the read-only editor
  widgets/trash_card_actions.dart  Restore and Delete forever, a row of
                               exactly TrashCardActions.height
  widgets/confirm_delete_forever.dart  the two questions, with no
                               history-cost sentence (V4)
new, mobile/lib/notes/labels/ (a new slice, V1):
  labels_screen.dart           the screen, .edit and .create, the one
                               open row, write-then-re-read, the
                               sentences
  widgets/label_rows.dart      create row, label at rest, rename row,
                               deleted-label row and heading
  widgets/confirm_label_delete.dart  trash, and delete forever
changed:
  notes_list_screen.dart       three drawer callbacks, each pushed under
                               the existing pause
  widgets/notes_drawer.dart    Labels, Create new label and Trash are
                               live; Settings and Help stay not built
docs:
  mobile/doc/architecture/labels.md       new: what the screen may
                               decide, the re-read, the refusals
  mobile/doc/architecture/notes-list.md   the trash as the same view;
                               a trap on the packed action row
  mobile/doc/slices/labels/{meta.yml,labels.md}  new slice
  mobile/doc/slices/list/{meta.yml,list.md}      the edge to labels;
                               the file map
  mobile/doc/slices/README.md, mobile/doc/architecture.md  index rows
tests, new: trash_screen_test (25), labels_screen_test (26)
tests, changed: notes_drawer_test (three tiles), notes_list_screen_test
  (the three pushes, the pause behind the trash),
  no_secret_is_rendered_test (the walk grows both screens; a labels
  screen refused)
```

Nothing under `core/`, `frontend/`, `mobile/lib/core/`,
`mobile/test/support/`, `mobile/packages/`, `mobile/lib/notes/editor/`,
`layout/`, `preview/` or `note_card.dart` is touched;
`open_notes_view.dart` is unchanged; `pubspec.yaml` gains nothing.

## Tests

`cd mobile && fvm flutter test` — **All tests passed! (846)**, from 788,
with no core library. `fvm flutter analyze`: No issues found. `fvm dart
format --set-exit-if-changed`: 0 changed. `cairn arch check`: nothing
under `mobile/`. Every grep line answers what the plan says, the two
`git diff main` lines measured against the branch point because `main`
moved (`40-log.md`).

### By hand, by the maintainer, on a physical Android phone

The plan's seven checks stand. Check 1 also answers whether a row under
each card's coloured surface reads as the buttons being "on the card".

## Documentation

`mobile/doc/architecture/labels.md` is new; `notes-list.md` gains the
trash section and one `trap:` binding `trash_screen.dart` and
`trash_card_actions.dart`. `frontend/doc/` is untouched.

## Follow-up

- A label renamed on the labels screen while the list shows that label
  keeps the old name in the list's title: `NotesDestination` holds the
  name it was chosen under, and nothing refreshes `_showing`.
- `_pushAndDrainOnReturn` resumes without a `finally`, unlike the
  account route; a push that threw would leave the list paused.
- Three copies of the same yes/no dialog (`confirm_trash.dart`,
  `confirm_delete_forever.dart`, `confirm_label_delete.dart`), two of
  `_Trouble`, and three of the tests' `_Withholding` core.
- The trash has no column toggle of its own; it takes the list's.
