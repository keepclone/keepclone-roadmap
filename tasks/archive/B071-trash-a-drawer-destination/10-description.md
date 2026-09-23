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
          app_drawer.dart:93-103, the Trash tile, selected: false)
Keep:     the drawer's Trash is a destination; it is highlighted while
          the trash is showing and the menu button stays
```

So this is not a regression against `frontend/`; it is the reference's
behaviour, and the maintainer takes it before F117.

Settled in preparation, open to the maintainer's veto (the plan's
table): the trash is `NotesDestination.trash` on the list's one screen
and its one `OpenNotesView`; the window line, the action rows,
`Empty trash` and the read-only open move with it; under it there is
no plus and no selection; back from the trash does what back from
Archive does.

# Goal

The drawer's Trash is a destination: choosing it replaces what the list
shows, the drawer marks Trash current, the menu button stays, and every
trash action F120 built still works.

# Acceptance Criteria

- Choosing Trash shows the trash in place of the current view, with the
  drawer's menu button, not a back arrow, and the title `Trash`.
- The drawer marks Trash while it is showing, and Notes, Archive or a
  label when those are.
- Under Trash there is no plus and a long press selects nothing; a tap
  opens the note read-only.
- Restore, Delete forever, Empty trash (in the bar's overflow) and the
  window line behave as F120's tests say; each of those claims still
  has a test, now driven through the destination.
- Back from the trash does what back from Archive does.
- Widget tests drive the drawer to Trash and back to Notes.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F118`'s `50-result.md`, by-hand check 5, the maintainer's verdict of
  2026-09-23 on a Galaxy S23
- `F118`'s `30-plan.md` V9, and `mobile/lib/notes/list/
  notes_list_screen.dart`, where `TrashScreen` is pushed
- Google Keep's drawer: Trash is marked as the current destination
