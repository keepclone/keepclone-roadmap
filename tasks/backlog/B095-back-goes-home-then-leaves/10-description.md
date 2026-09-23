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
the same. `B071`'s plan recorded the alternative ("Keep, as Gmail does,
returns to Notes on back from any other destination"), and the
maintainer chose it on 2026-09-23 for every destination.

How it works today (main at `cfd1ad4`):

```yaml
mobile/lib/notes/list/notes_list_screen.dart:623-630:
  PopScope(canPop: !selecting): back clears a selection first,
  otherwise the pop goes through and the app closes
mobile/lib/notes/list/notes_destination.dart:
  NotesDestination (notes, a label, archive, trash)
mobile/test/notes/list/trash_view_test.dart:366-378:
  "back from Archive/Trash leaves the screen" (it changes)
mobile/doc/architecture/notes-list.md:~534, "One screen, several
  destinations": "back does the same from every destination: it leaves
  the app, as the old client's did" (it changes)
```

The change is small: `canPop` is also false while the destination is
not Notes, and a back press then shows Notes the way the drawer's Notes
tile does (`OpenNotesView.showAnother`, with the drawer mark moving to
Notes).

Order of back presses, kept from today: an open drawer closes first;
an open selection clears first; then the destination rule applies.

# Goal

Back behaves as in Keep: one step back to Notes, then out of the app.

# Acceptance Criteria

- Back from Archive, Trash or a label view shows Notes, with the drawer
  marking Notes and the plus button back.
- Back from Notes leaves the app.
- With a selection open, back first clears the selection and stays on
  the destination; the next back goes to Notes.
- Widget tests for Archive, Trash, a label and Notes replace the two
  "leaves the screen" tests; each is seen red first.
- `notes-list.md` states the rule.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- The maintainer's answer, 2026-09-23 evening (B071-B073)
- `B071`'s `30-plan.md` (the back row) and `50-result.md`
- `mobile/lib/notes/list/notes_list_screen.dart:623-630`
