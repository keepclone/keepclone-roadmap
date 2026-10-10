# End selection mode after a batch in a label's view, where the notes stay

# Abstract

After Archive or Unarchive on selected notes in a label's view,
selection mode stays on with every note still selected: the notes stay
in that view, moving between its sections, and the app ends selection
only when the selected notes leave the view. Where the notes leave, the
same action ends selection mode, as Keep does on its main list; whether
Keep's label view does too is unchecked.

# Context

Found in `B102`'s execution and again in its review, 2026-09-24.

```yaml
mobile, at 0cddf6b:
  lib/notes/list/notes_list_screen.dart:
    160-165 _redraw: `_selection.keepOnly(_view.cards...)` - the doc
      comment: "which is what ends the mode after an archive or a
      trash: nothing clears it explicitly"
    472-498 _run: on a clean run nothing touches the selection; a
      partly refused one holds only the refused (holdRefused)
    584-604 _archiveSelection: reads the ids first because "outside a
      label's view the notes leave it and the selection empties
      itself"; in a label's view it does not
    853-862 _changedBy: a label's view offers Archive and Unarchive
      each for the selected cards it would change
  test/notes/list/notes_list_selection_test.dart:1101-1130
    'Unarchive leaves the notes in the view under Others, and Undo puts
    them back' - asserts the card moved and the undo; says nothing
    about the selection either way
the core:
  core/crates/keepclone-core/src/application/views.rs:141-152 admits:
    ViewFilter::Label admits live notes, archived or not
```

Google Keep ends selection mode after a batch action on the main list
(the notes leave, as here). Whether its label view, which also holds
archived notes, ends it after Archive is unverified.

Pin and colour already keep the selection in every view, because
their notes never leave; `_colourSelection` keeps the sheet open over
the selection on purpose. Whether those should end the mode too is the
same question at a wider scope - Keep's behaviour for them is
unverified as well.

`B057` holds three other selection edges on the same screen (back
during a batch re-opening the selection, a refused colour narrowing
it, an early drawer tap); a fix here that clears the selection on a
clean run must not undo `B057`'s answers. Neither waits on the other.

Decided, each a default open to veto (`30-plan.md`, "Open to veto"):

- Keep's label view after Archive: planned on the likely answer, that
  the mode ends. Only the maintainer can check it, on a phone (below).
- Scope: Archive and Unarchive only. Pin and colour keep the selection,
  as now, and a test pins that.
- A partly refused run keeps holding the refused notes, as now.
- A selection the person changed while the run was out stands, as
  `B057` decided for every run.

## The Keep check (the maintainer, on a phone, one minute)

```yaml
do:
  - in Google Keep, give two notes one label; archive one of them
  - open that label from the drawer
  - long-press the live note, then menu (three dots) -> Archive
look at: the top bar right after the tap
outcomes:
  ends:  the bar shows the label's name again, nothing selected.
         The plan is written for this one.
  stays: the bar still counts a selected note. Then the Goal flips:
         no code change, one test that pins the selection staying,
         and the docs keep their sentence.
also, while there (feeds another task, not this one):
  - select the archived note and tap the pin: does the mode end?
```

# Goal

A clean Archive or Unarchive in a label's view ends selection mode, as
the same action does where the notes leave the view.

# Acceptance Criteria

- In a label's view, a clean `Archive` or `Unarchive` over a selection
  ends selection mode, a mixed selection's included; the undo still
  acts on exactly the notes it changed.
- A partly refused run still leaves the selection holding the refused
  notes and says so.
- A selection the person changed while the run was out is the one left
  when it ends.
- The decision on pin and colour is recorded in the task (they keep
  the selection), and tests pin it.
- A widget test per case, seen red first.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- Source: `B102`'s execution and review, 2026-09-24 (its
  `50-result.md`, Findings to file).
- `mobile/lib/notes/list/notes_list_screen.dart:160-165, 472-498,
  584-604, 853-862` (at 0cddf6b)
- `mobile/test/notes/list/notes_list_selection_test.dart:1101-1130`
- `core/crates/keepclone-core/src/application/views.rs:141-152`
