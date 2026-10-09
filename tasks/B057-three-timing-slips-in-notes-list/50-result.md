# B057 result

## Commit

Committed on `fix/B057-three-timing-slips-in-notes-list` (from
`e5cdb09b`), under the lead's permission, as three commits:
`7441c4b9`, `11df7cdc` and `8d61bb13` (tip, the review's round 2:
"fix(notes): refuse a write into a trashed note in the list's test
core", `Part of B057`).

```text
fix(notes): leave a selection the person changed while a batch ran

A partly refused run made the selection hold its refused notes whatever
the selection was by then, so back pressed while a batch was out brought
selection mode back when it ended. The run now holds the refused notes
only if the person has not selected, toggled or cleared since it began;
the redraw's prune does not count. The refusal is said either way.

Part of B057
```

```text
fix(notes): open no view before this device's sort is read

A destination chosen from the drawer before the settings read answered,
or after it failed and before Try again, opened under the default manual
sort, and the read's own open then found a view open and kept it. Until
the read answers, a destination is only recorded and the read opens it;
the sort control and the column toggle do nothing.

Closes B057
```

## Summary

Two timings on the notes list, both in `notes_list_screen.dart`.

- `_run` narrows the selection to a partly refused run's refused notes
  only if `NotesSelection.changesByPerson` has not moved since the run
  began. `select`, `toggle` and `clear` move it; the redraw's prune and
  the hold do not.
- `_settingsRead` is set by `_start` on a successful read. Before it,
  `_show` records the destination and opens nothing, and `_chooseSort`
  and `_toggleLayout` return at once. `_start` then opens whatever
  destination is showing, under the read sort.

Where to look: `_run`, `_start`, `_show`, `_chooseSort`,
`_toggleLayout`, and `NotesSelection` in `selection.dart`.

## Acceptance Criteria

```yaml
back or the close control during a batch leaves the mode closed:
  evidence: >
    notes_list_selection_test.dart, "a batch": "back pressed while a
    batch is out leaves the mode closed when it ends, and the refusal is
    still said" and "the close control tapped while a batch is out
    leaves the mode closed when it ends". Both red on the base `_run`
    (the selection bar came back), green after; both check the sentence.
a selection made or changed during a batch stands; an untouched one
holds exactly the refused notes, in every view:
  evidence:
    - "a selection made while a batch is out is the one left when it
      ends": red on the base (the refused `b` was selected, not `c`).
    - "a run nobody touched leaves the refused notes in view selected,
      though a note left the view meanwhile": green on the base, red
      under the mutation that counts the prune, green after. The test
      fake refuses a write into a trashed note with `NoteInTrash`, as
      the core does, so the trashed note's pin is refused too.
    - "an archive nobody touched while it ran leaves exactly the refused
      note selected" (Notes, notes leaving the view) and the existing "a
      refused note is said and left selected" (Notes, pin) stay green;
      in the archive and a label's view the hold is the same `_run`
      path, and the label view's archive/unarchive tests stay green.
    - selection_test.dart: the counter counts select, toggle and clear,
      not keepOnly or holdOnly, not a press that changes nothing.
a destination chosen before the read opens under the device's sort,
no view under another sort on the way:
  evidence: >
    notes_list_screen_test.dart, "before this device's settings are
    read": after a failed read and Try again, and while the read is
    held; each checks that every OpenView sent carried the device's
    sort (one OpenView, filter archive). Red on the base: an OpenView
    under Manual.
the sort control and the column toggle write and open nothing before
the read:
  evidence: >
    same group: "the sort control opens no sheet and writes nothing"
    (red on the base: the sheet opened) and "the column toggle writes
    nothing" (red on the base: SetNoteLayout(list) sent).
notes-list.md states both rules:
  evidence: >
    "A selection the person changed while a run was out is theirs"
    under "A batch is one command per note, drained once"; "No view is
    opened before this device's settings are read" under "One screen,
    several destinations", and the layout paragraph says a toggle tap
    before the read does nothing.
```

## Changes

```yaml
mobile/lib/notes/list/selection.dart: changesByPerson, moved only by
  select, toggle and clear when they change the set; holdOnly's comment
  says when the caller holds
mobile/lib/notes/list/notes_list_screen.dart: _run's hold checks the
  counter; _settingsRead, set in _start; _show, _chooseSort and
  _toggleLayout respect it; doc comments on each
mobile/test/notes/list/notes_list_selection_test.dart: five batch tests;
  the fake `_Keep` refuses pin, archive and colour on a trashed note
  with `NoteInTrash`
mobile/test/notes/list/selection_test.dart: three counter tests
mobile/test/notes/list/notes_list_screen_test.dart: _SettingsHeld,
  helpers, four tests
mobile/doc/architecture/notes-list.md: the two rules
```

## Tests

```yaml
fvm dart format .: clean
fvm flutter analyze: No issues found
fvm flutter test: 1948 passed, none failed
cairn arch check: no findings
cairn adr check: no findings
device: none; the plan names no device step
```

## Documentation

`mobile/doc/architecture/notes-list.md` only. The "Selecting notes"
section is left alone: it says what back and the close control do, and
that stays true.

## Follow-up

None filed. Noticed: the plan's Risk that counting the prune would stop
an archive in Notes from keeping its refused note is not observable
there (the prune leaves exactly the refused notes); the guard that can
see it is a note leaving the view from elsewhere during the run.

## Steps the lead's brief took over

The status changes and `roady task review` (not run), and the commit
in this repository (made, with permission). Nothing committed in the
store.
