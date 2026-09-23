# Back from Trash, Archive or a label goes to the notes home, and back from home leaves the app

# Abstract

The drawer's destinations (Notes, each label, Archive, Trash) all show
on one notes list screen. Back from any of them leaves the app. The
maintainer wants one rule, as in Google Keep: back from Trash, Archive
or a label goes to the Notes home screen, and back from the Notes home
screen leaves the app.

# Context

`B071` made the trash a drawer destination like the archive, and back
from it leaves the app as back from the archive did. The old client did
the same (`frontend/lib/notes/presentation/notes_list/notes_list_screen.dart`:
`PopScope(canPop: !state.selecting)`). `B071`'s plan recorded the
alternative ("Keep, as Gmail does, returns to Notes on back from any
other destination"), and the maintainer chose it on 2026-09-23 for
every destination.

How it works today (main at `340f469`):

```yaml
mobile/lib/notes/list/notes_list_screen.dart:
  build, :688-704: PopScope(canPop: !selecting); back clears a
    selection first, otherwise the pop goes through and the app closes
  _show, :639-647: a destination from the drawer; the view re-opens
    under its filter through OpenNotesView.showAnother
  _readLabels: a deleted label's view already goes home through _show
mobile/lib/notes/list/notes_destination.dart:
  NotesDestination (notes, a label, archive, trash); a field on the
  screen's State, not a view or a route
mobile/test/notes/list/trash_view_test.dart:366-379:
  "back from Archive/Trash leaves the screen" (it changes)
mobile/doc/architecture/notes-list.md, "One screen, several
  destinations": "back does the same from every destination: it leaves
  the app, as the old client's did" (it changes)
```

The order of back presses follows Android and Keep: an open drawer
closes first; an open selection clears next; then the destination
rule applies.

One framework fact shapes the change. A `PopScope` whose `canPop` is
false blocks the drawer's own back handling: `ModalRoute.popDisposition`
checks the pop entries before the local history entry the open drawer
adds (Flutter 3.41.9, `widgets/routes.dart:2037-2045` against
`:942-947`). Today this never shows, because `canPop` is false only
while selecting, and the drawer cannot open then. Once `canPop` is
false on every destination but Notes, back with the drawer open would
go home under an open drawer unless the screen closes the drawer
itself.

Decided in preparation (open to veto; see `30-plan.md`):

- Back from a destination does exactly what the drawer's Notes tile
  does. Notes opens at the top of its list, as it does from the drawer
  today; no scroll position is remembered.
- Back with the drawer open closes the drawer and stays on the
  destination, on every destination including Notes.
- Back with a selection open clears it and stays on the destination.

# Goal

Back behaves as in Keep: one step back to Notes, then out of the app.

# Acceptance Criteria

- Back from Archive, Trash or a label view shows Notes: the title
  says Notes, the plus button is back, the notes filter's view is open,
  and the drawer marks Notes.
- Back from Notes leaves the app.
- With the drawer open on Archive, back closes the drawer and Archive
  stays; the next back goes to Notes.
- With a selection open on Archive or a label, back clears the
  selection and the destination stays; the next back goes to Notes.
- Widget tests for Archive, Trash, a label and Notes replace the two
  "leaves the screen" tests; each new test is seen red first, except
  the Notes one, which holds today and must keep holding.
- `notes-list.md` states the rule, and carries the `PopScope` and
  drawer fact as a trap bound to `notes_list_screen.dart`.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- The maintainer's answer, 2026-09-23 evening (B071-B073)
- `B071`'s `30-plan.md` (the back row) and `50-result.md`
- `mobile/lib/notes/list/notes_list_screen.dart:688-704`
- Flutter 3.41.9 `widgets/routes.dart:942-947`, `:2037-2045`;
  `material/drawer.dart:526-551` (the drawer's local history entry)
