# Show storage figures in the label maintenance list

# Abstract

The one surface ADR-0016 names for storage figures has none

# Context

`F027` builds the blind metrics endpoint and names two surfaces it unblocks:
a retention decision, which is `F028`, and storage figures in the label
maintenance list, which no task builds. The record model closed everything
else the labels work deferred; this is what it left open.

`LabelsScreen` — the "Edit labels" list reached from the drawer — renders a
create row, one `ListTile` per active label, and a deleted-labels section.
No figure appears anywhere on it, and none can, because the endpoint that
would supply one is unbuilt.

Two readings of "storage figures" are both plausible and they are not the
same task:

- **The labels record's own history.** ADR-0018 has labels sync as one
  merged record that purges its predecessor in the flush replacing it, so it
  should settle at one row. A count and a size on this screen is where a
  reader would notice that it has not.
- **Per-label totals over the notes carrying each label.** The metrics are
  per record, and the client already knows locally which notes carry which
  label, so it can join the two without the server learning anything. This
  is the figure a user maintaining labels would act on, and the larger job.

# Goal

Put the figures `F027` returns onto the label maintenance list, so the cost
of what is kept is visible at the screen where labels are maintained rather
than only inferable.

# Acceptance Criteria

- The label maintenance list shows a storage figure sourced from the `F027`
  endpoint.
- No plaintext leaves the device to produce it, and the server learns
  nothing it did not already know.
- The screen behaves when the figures are unavailable — a device that has
  not reached the server does not show a wrong number or an error.
- ADR-0016's "planned surfaces, not yet built" names this one as built, and
  `frontend/doc/architecture.md` describes it.

# Open Questions

- **Which figure the list shows** — the labels record's own snapshot count
  and size, or per-label totals joined against the local label index. The
  second is the more useful number and the larger job; the first is what the
  record model's purge behaviour makes worth watching. This decides the
  task's scope and must be settled before it is prepared.
- **Whether ADR-0016's other planned surfaces belong here.** It names a
  storage metric on the profile screen and a per-note figure in note
  details. Neither has a task, and both are the same endpoint rendered
  somewhere else.

# Evidence

- `doc/adr/0016-snapshot-cadence-and-retention.md:38-46` — the metrics and
  the surfaces they were sketched for
- `doc/adr/0018-records-on-the-wire.md` — labels as one merged record
- `frontend/lib/notes/presentation/labels/labels_screen.dart:190-286` — the
  list as it stands, with no figure on it
- `F027` — names this surface as blocked, and covers only the endpoint
