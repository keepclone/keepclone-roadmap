# Make the trash a drawer destination like the archive

# Abstract

Choosing Trash in the drawer pushes a new screen on top of the one
showing, with a back arrow; Archive and a label instead become what the
list shows, and the drawer marks them as current. Keep treats Trash the
same way as Archive: a destination, marked current in the drawer.

# Context

Seen by the maintainer on 2026-09-23 (F118's by-hand check 5, partly):
the titles follow the destination, but Trash is pushed over the current
screen instead of being a destination like Archive.

How it got here:

```yaml
F118 V9:  one screen, several destinations — the drawer sets a
          NotesDestination on NotesListScreen; "a pushed screen per
          destination" was the rejected alternative, and F120's trash
          was named as one
F120:     TrashScreen is its own OpenNotesView under ViewFilter.trash(),
          pushed from notes_list_screen.dart under pausedDuring
frontend/: the old client pushed TrashScreen too
          (frontend/lib/notes/presentation/notes_list/widgets/
          app_drawer.dart, the Trash tile, selected: false)
Keep:     the drawer's Trash is a destination; it is highlighted while
          the trash is showing and the menu button stays
```

So this is not a regression against `frontend/`; it is the reference's
behaviour, and the maintainer takes it before F117.

Open questions:

- Where the trash's own parts live when it is a destination: the
  window line, `Empty trash`, the card action rows
  (`trash_card_actions.dart`), no FAB, no selection bar, read-only open.
- What back does from the trash — go to Notes, as from Archive, or leave
  the app, as from Notes.
- Whether `TrashScreen` becomes a body inside `NotesListScreen` or the
  destination switch learns to swap bodies.

# Goal

The drawer's Trash is a destination: choosing it replaces what the list
shows, the drawer marks Trash current, the menu button stays, and every
trash action F120 built still works.

# Acceptance Criteria

- Choosing Trash shows the trash in place of the current view, with the
  drawer's menu button, not a back arrow.
- The drawer marks Trash while it is showing, and Notes, Archive or a
  label when those are.
- Restore, Delete forever, Empty trash, the window line and the
  read-only editor behave as F120's tests say.
- Widget tests drive the drawer to Trash and back to Notes.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F118`'s `50-result.md`, by-hand check 5, the maintainer's verdict of
  2026-09-23 on a Galaxy S23
- `F118`'s `30-plan.md` V9, and `mobile/lib/notes/list/
  notes_list_screen.dart`, where `TrashScreen` is pushed
- Google Keep's drawer: Trash is marked as the current destination
