# Retitle a label's view when the label is renamed

# Abstract

A label renamed on the labels screen while the notes list shows that
label's view keeps the old name in the list's title, because the
destination holds the name it was chosen under.

**Deprecated on 2026-09-22; absorbed by `F120`.** Review found that
this task is what makes a rename reachable from the list at all, so
`F120` retitles the view in its own review round rather than shipping
a screen whose rename leaves a stale title behind.

# Context

```yaml
the person:
  opens label "Work" from the drawer, the app bar says "Work"; opens
  the labels screen, renames it to "Job", comes back. The notes are
  right - the view filters by label id - but the title still says
  "Work" until another destination is chosen.
why:
  NotesDestination.label(label) copies label.name into its title when
  the drawer row is tapped; nothing refreshes _showing afterwards.
```

Keep's title follows the label: the drawer and the app bar name it by
its current name. A label deleted while its view is open is the same
question one step further — the view has nothing to be titled after —
and is worth answering in the same pass.

Open: re-read `Labels` when the labels route returns, or let the title
be looked up by id on every redraw. The first is one read at one push
site; the second also covers a rename synced in from another device.

# Goal

The list's title names the label as it is now, not as it was chosen.

# Acceptance Criteria

- Renaming the open view's label on the labels screen and returning
  shows the new name in the app bar.
- Deleting the open view's label lands somewhere sensible (Notes) and
  says nothing false.
- A widget test for each, seen red first.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F120`'s `50-result.md`, Follow-up — the finding
- `mobile/lib/notes/list/notes_destination.dart` — the title taken from
  `label.name` at construction
