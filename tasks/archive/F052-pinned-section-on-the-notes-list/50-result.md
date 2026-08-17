# Result — F052

## Commit

```text
feat(notes): give the pinned notes a section of their own

The list ordered pinned notes first and said nothing about why they had
moved, and F050 took the per-card pin control away, so neither the state
nor the control was visible anywhere on the list. Pinned notes now sit
under a Pinned header with the rest under Others, in every view a note
keeps its pin in.

The masonry became a sliver to do it: two sections need two layouts over
two index spaces, which is one CustomScrollView holding a header and a
grid per section. With nothing pinned there are no headers and the
geometry is what it was.

Closes F052
```

## Summary

The notes list is now a `CustomScrollView` of section slivers instead of one
`GridView`. Which notes are in which section is derived on the state; how a
section is drawn is unchanged from `F054`, one instance of it per section.

The rule is one line: **headers appear if and only if at least one note is
pinned.** Nothing pinned is the flat list it always was, everything pinned is
the `Pinned` header and nothing after it.

Where to look first: `_NotesBody._sections` decides the shape, and
`_NotesMasonry.build` is the sliver swap that made it possible.

## Changes

| File | What it does now |
|---|---|
| `frontend/lib/notes/presentation/notes_list/notes_list_state.dart` | `pinnedNotes` / `otherNotes` — derived getters that partition `notes`, which the query already returns pinned-first. No stored list to disagree with `notes`, and no partitioning in a widget |
| `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart` | `_NotesBody` builds a `CustomScrollView` over `_Section`s; `_NotesMasonry` takes its padding and returns `SliverPadding` over `SliverGrid`, so two of them ride in one scroll view; `_SectionHeader` names a section from the theme |
| `frontend/test/notes/notes_list_state_test.dart` | new — the partition in order, all pinned, none pinned, empty |
| `frontend/test/notes/notes_list_screen_test.dart` | four section tests, and the two helpers that reached the scroll view through `GridView` now reach it through `CustomScrollView` |
| `frontend/doc/architecture/notes-list.md` | describes the sections as built rather than as future work |

Unchanged, on purpose: `layout/`, `notes_list_cubit.dart`, `note_card.dart`,
`note_service.dart`, `note_repository.dart`, `pubspec.yaml`, and the trash,
which keeps its own flat grid.

`_NotesMasonry`'s state machine is untouched — `_recompute`, `_metricsFor`
and `_readsTheSameAs` still run off `didChangeDependencies` /
`didUpdateWidget`, and the geometry is still never worked out in `build`. The
padding is now an input to it, because that is what the packed width is
measured against.

## Tests

```text
cd frontend && fvm dart format .       251 files, 0 changed
cd frontend && fvm flutter analyze     No issues found!
cd frontend && fvm flutter test        +1041: All tests passed!
grep -n GridView …/notes_list_screen.dart   nothing
```

New, in `notes_list_screen_test.dart`:

- `pinning a note puts it under the pinned header` — both headers appear, the
  pinned card is above the `Others` header and the unpinned one below it.
  This is the assertion `F050` gave up when it removed the pin icon, and it
  is also what catches a section that indexes the whole list rather than its
  own slice.
- `a list with nothing pinned shows no headers` — no headers, and the first
  card starts exactly 12 below the top of the viewport. The plan asked for
  that padding to be checked by eye; asserting it costs nothing and does not
  need a device.
- `a list with everything pinned shows no others header`.
- `the archive view sections its pinned notes too` — through the drawer, the
  way a user gets there.

New, in `notes_list_state_test.dart`: the partition keeps the query's order
in both halves, and the three degenerate lists.

Nothing was checked by hand or on a device.

## Documentation

- `frontend/doc/architecture/notes-list.md` — sections moved out of "What
  this leaves for later" into their own section: the sliver shape, the
  if-and-only-if rule, the two index spaces and what goes wrong quietly
  between them, and why the archive sections too.
- No ADR. Every decision here was settled in the plan; none was reopened.
- `doc/adr/0031-the-notes-list-computes-its-own-layout.md` is untouched and
  still true — the layout model, the delegate and the prediction are exactly
  what they were.

## Follow-up

- **Pinning an archived note.** A note keeps its pin through archiving, so
  the archive shows a `Pinned` section; Keep unarchives a note when it is
  pinned instead. The divergence is deliberate here and was confirmed with
  the user, but it is a product question about `NoteService.toggleArchived`,
  not about this screen. Worth a task if it reads as a bug.
- **Sticky headers.** The headers scroll away with the content, which is what
  the criteria asked for. If they should stick, that is a
  `SliverPersistentHeader` and a separate decision.

## Friction

- The plan states no `build_runner` run is needed, which is true of the
  change and false of the checkout: this worktree's gitignored `lib/_gen`
  predated `F054` and nothing compiled until it was regenerated. A first
  failure that looks like the work is not always the work.
- The plan's boundary names four files to touch and no documentation, while
  the architecture doc listed this task's own shape as future work. Nothing
  says which rule wins; the doc was fixed, and the log says so.
