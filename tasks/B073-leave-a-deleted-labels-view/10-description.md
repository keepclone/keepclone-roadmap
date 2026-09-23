# Go back to the notes when the label on view is deleted

# Abstract

With a label's view open, deleting that label — to the trash or for
good — on the labels screen and closing it leaves the list showing the
deleted label's view. It should go back to the notes, as the old client
did.

# Context

Seen by the maintainer on 2026-09-23 (F120's by-hand check 6, "pass,
with one bug").

```yaml
F118 V12: a label that stops existing while its view is open is not
          special-cased; the view goes empty and says Nothing in <name>
F120 V10: deleting a label does not send the list back to Notes, to
          keep one behaviour with V12
frontend/lib/notes/presentation/notes_list/notes_list_cubit.dart:
  :116-126 _onLabels: drops back to all notes when the label being
  shown is trashed, purged or merged away, on this or another device —
  "staying put would leave the user on an empty list with a stale title"
mobile/lib/notes/list/notes_list_screen.dart:
  Labels is re-read at start, each time the drawer opens and on return
  from the labels screen, and a label destination is retitled by id
  there (_readLabels, _renamed)
```

The maintainer overrides both defaults: the view goes home. A regression
against `frontend/`, so it is taken before F117.

The other-device case, settled in preparation (open to veto): the core
raises no labels event (`CoreEvent` has viewChanged, noteChanged,
statusChanged, phaseChanged, noticeRaised), so a label trashed elsewhere
sends the view home at the list's next `Labels` read — the drawer
opening, or a return from the labels screen — and not the moment it is
pulled. That moment needs a core event, named as a core task candidate
in the plan.

Gone is decided by id, never by name (ADR-0018: labels are records by
id, a delete leaves an entry behind): the shown label's id is absent
from the answer, or carries `trashed`.

# Goal

When the label the list is showing stops existing, the list shows the
notes view at its next `Labels` read, with its title and the drawer
marking Notes.

# Acceptance Criteria

- Deleting the shown label to the trash, then closing the labels
  screen, shows the notes view.
- The same for a label deleted for good.
- Deleting a different label leaves the view where it is.
- A label trashed on another device sends its view home when the
  drawer is next opened.
- Nothing is said when the view goes home.
- Widget tests over `notes_list_screen.dart` drive all four.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F120`'s `50-result.md`, by-hand check 6, the maintainer's verdict of
  2026-09-23 on a Galaxy S23
- `frontend/lib/notes/presentation/notes_list/notes_list_cubit.dart`,
  `_onLabels`
- `F118`'s V12 and `F120`'s V10 in their `30-plan.md`
