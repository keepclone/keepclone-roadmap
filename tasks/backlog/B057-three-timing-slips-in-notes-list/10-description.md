# Fix three rare timing slips in the notes list's selection, colour and sort

# Abstract

Three rare timings on the notes list end in a state the person did not
ask for. Pressing back while an action on selected notes is still
running brings selection mode back afterwards, holding the notes it
could not change; when some notes refuse a colour with the colour sheet
open, the next colour tapped applies only to those; and a place picked
from the drawer before the app has read the device's settings opens in
manual order instead of the chosen sort.

# Context

All three are on the notes list screen, in `F118`'s code
(`notes_list_screen.dart`, `act_on_selection.dart`), and each needs a
timing a person can hit but rarely will:

```yaml
back during a batch run:
  the person selects notes, starts archive (say), and presses system
  back while the commands are still going. Back clears the selection;
  when the run ends, the notes it refused are put back into the
  selection, so selection mode re-opens on its own.
a partly refused colour tap:
  the colour sheet stays open over the selection. A swatch that some
  notes refuse narrows the selection to the refused ones, and the
  next swatch colours only those - not what the person selected.
a drawer tap before the start has read the settings:
  a destination chosen from the drawer before _start has read this
  device's settings opens under the default manual sort, and
  _start's own open then returns early, so the chosen sort is never
  applied.
```

Keep ends a batch with the selection gone and does not bring it back;
a colour picked for a selection applies to that selection.

# Goal

A batch run, the open colour sheet and an early drawer tap each end in
the state the person asked for.

# Acceptance Criteria

- Back pressed during a batch run leaves selection mode closed when the
  run ends; the refusal is still said.
- Every swatch tapped under one open colour sheet acts on the selection
  the sheet was opened over, or the sheet closes when the selection
  narrows.
- A destination chosen before the settings are read opens under this
  device's sort.
- A widget test per edge, each seen red first.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F118`'s review — the three edges, noted as minor
- `mobile/lib/notes/list/notes_list_screen.dart` — `_start`, `_show`,
  `_colourSelection`, the `PopScope`
