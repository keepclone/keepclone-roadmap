# Stop the notes list bringing back a cleared selection, or opening a view in the wrong sort

# Abstract

Two rare timings on the notes list end in a state the person did not
ask for. Someone who taps Archive on selected notes and presses back
while the app is still archiving them sees selection mode come back on
its own when the run ends, holding the notes it could not archive.
Someone who picks Archive from the drawer before this device's
settings have been read — or after the read failed and before Try
again — gets the archive in manual order, not the sort they chose.

# Context

Both are on the notes list screen, in `F118`'s code. Read at
`e5cdb09b`; the recent changes to the list (`B209`'s toast for a
refused purge, `B069`'s routes closing with the account) touch neither.

```yaml
a cleared selection comes back:
  example: >
    Select 40 notes, tap Archive. One of them was deleted on another
    device a moment ago, so the core refuses it. While the 40 commands
    are still going, press back: selection mode closes. When the run
    ends, the selection bar comes back by itself with "1 selected",
    and the snackbar says "1 note could not be archived. Try again."
  why: >
    A run that was partly refused makes the selection hold exactly the
    refused notes, whatever the selection is by then
    (notes_list_screen.dart _run, 557: _selection.holdOnly). Back and
    the bar's close control clear it meanwhile (_stepBack 842,
    onClose 905); a tap or a long press during the run changes it, and
    the run's end replaces that too.
  keep: >
    Keep ends selection mode on back and never brings it back; its
    batch actions are local and finish at once, so it has no run to
    outlive the press.

a view opened under the wrong sort:
  example: >
    This device sorts by title. The settings read fails, so the list
    shows "This device's settings could not be read." with Try again.
    The person opens the drawer and taps Archive (the title changes),
    then taps Try again. The archive opens in manual order; the sort
    sheet ticks Title. The same happens when Archive is tapped in the
    first moments after start, while the read is still out, if the
    archive's view opens before the read answers.
  why: >
    _show (758) opens a view under _sort, still the default manual,
    before _start (186) has read the device's sort. _start then calls
    OpenNotesView.open, which returns at once when a view is already
    open (open_notes_view.dart 150), so the device's sort is never
    applied. It stays wrong until another destination or a sort is
    chosen.
  rule broken: >
    mobile/doc/architecture/notes-list.md says no card is drawn before
    the Settings answer lands.
```

The sort sheet and the column toggle have the same window. Before the
read, the sheet ticks `Manual` whatever this device carries, and the
toggle flips from the default layout; a choice made there can be
written over by the read's answer, or skipped as "already in force".

Decided (open to veto, see the plan):

- **Back during a batch.** A run narrows the selection to its refused
  notes only if the person has not changed the selection while the run
  was out. If they did — back, the close control, a tap, a long
  press — their selection stands. The refusal is said either way.
- **An early destination.** Until this device's settings are read, a
  destination chosen from the drawer is shown as chosen (title, drawer
  mark) but no view is opened; the read opens it under this device's
  sort. The sort control and the column toggle ignore a tap until
  then, as the toggle already ignores one while a layout is stored.
- **The colour sheet's slip is gone.** The third slip this task
  carried — a swatch tapped after a partly refused colour acting only
  on the refused notes — was settled by `B096` (`1e3139f4`): a colour
  run that is not clean closes the sheet. It is dropped here.

# Goal

A batch run and a drawer tap that land around the start of the screen
each end in the state the person asked for.

# Acceptance Criteria

- Back pressed, or the close control tapped, while a batch is still
  running leaves selection mode closed when the run ends; the refusal
  is still said.
- A selection the person made or changed while a batch ran is the one
  left when it ends. A partly refused run whose selection nobody
  touched still leaves exactly the refused notes selected, in every
  view.
- A destination chosen from the drawer before this device's settings
  are read — while the read is out, or after it failed and was
  retried — opens under this device's sort. No view is opened under
  any other sort on the way.
- The sort control and the column toggle write nothing and open nothing
  until this device's settings are read.
- `mobile/doc/architecture/notes-list.md` states both rules.

# Evidence

- `F118`'s review — the three edges, noted as minor
- `B096` (`1e3139f4`) — the colour edge settled, with its tests in
  `mobile/test/notes/list/notes_list_selection_test.dart`
- `mobile/lib/notes/list/notes_list_screen.dart` at `e5cdb09b` —
  `_run`, `_stepBack`, `_start`, `_show`, `_chooseSort`,
  `_toggleLayout`
- `mobile/lib/notes/list/open_notes_view.dart` — `open`'s early return
