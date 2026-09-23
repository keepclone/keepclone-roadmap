# Head the drawer's labels with a title and an Edit button

# Abstract

In the phone's drawer "Labels" is a tappable entry like Archive. It
should be a section title over the label list, with an "Edit" text
button on the same line that opens the labels screen — as the old
client drew it, and as Keep does.

# Context

Seen by the maintainer on 2026-09-23 (F118's by-hand check 5, partly).
F120 made the drawer's "Labels" entry live but left it an entry.

```yaml
frontend/lib/notes/presentation/notes_list/widgets/app_drawer.dart:
  :59      _LabelsHeader() sits between the divider and the label rows,
           drawn whether or not there are labels
  :130-159 _LabelsHeader: "Labels" in titleSmall and a TextButton "Edit"
           on one row; Edit closes the drawer and pushes
           LabelsScreen.edit()
mobile/lib/notes/list/widgets/notes_drawer.dart:
  :140-144 "Labels" is a _ScreenTile below the label rows
```

A regression against `frontend/`, so it is taken before F117.

# Goal

The drawer's label list is headed by a "Labels" title and an "Edit"
button that opens the labels screen; nothing else about the drawer
changes.

# Acceptance Criteria

- The drawer shows "Labels" as a heading above the label rows, not a
  selectable tile, with an "Edit" text button on its line.
- The heading shows with no labels, and when the labels could not be
  read, as the old client's did.
- "Edit" closes the drawer and opens the labels screen at rest; on
  return the labels are read again, as today.
- `notes_drawer_test.dart` drives the heading and its button.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F118`'s `50-result.md`, by-hand check 5, the maintainer's verdict of
  2026-09-23
- `frontend/lib/notes/presentation/notes_list/widgets/app_drawer.dart`,
  `_LabelsHeader` — the reference
