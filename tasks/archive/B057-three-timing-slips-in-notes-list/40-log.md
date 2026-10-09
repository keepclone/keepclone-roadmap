- 2026-10-09 lead: prepared with no signal; the colour slip is B096's and dropped; the sort and layout taps before the settings read are folded in as a default (veto table). Ready and started the same day.

## Execution

Branch `fix/B057-three-timing-slips-in-notes-list`, cut from `e5cdb09b`.

Assumptions, checked against the tree before the first edit:

- `holdOnly` is called only from `_run`: held (one call, `_run`).
- `_view.open` only from `_start`; `showAnother` from `_show` and
  `_chooseSort`: held.
- `_Withholding` in `notes_list_selection_test.dart`; `refusingSettings`
  and a device `sort` on `notes_list_screen_test.dart`'s fake: held.
- No test expects a view opened before the settings are read: held (the
  whole suite is green after the change).

The "changed since" tracking lives on `NotesSelection`: a counter,
`changesByPerson`, moved by `select`, `toggle` and `clear` when they
change the set. `_run` reads it before the pause and compares after.
`selection_test.dart` changes with it, which the plan allowed.

The plan's guard (an Archive in Notes nobody touched) cannot catch a
tracking that counts the prune. In Notes the prune always leaves exactly
the refused notes: every selected note is in the run, the applied ones
leave the view, the refused ones stay. Counting the prune (mutation:
`keepOnly` through the person's path) left that test green; only the
unit test went red. Added a widget guard that can tell: a pin run with
one note refused, and another device trashing a third selected note
while the run is out. Under the mutation it ends with 2 selected; under
the fix with the refused note alone. The Archive test stays, as the
"in Notes, an archive" case of the second criterion.

The held-settings tests need a wrapper core holding `Settings`;
`notes_list_screen_test.dart` had none, so `_SettingsHeld` is written
there. A drawer opened without settling needs two pumps (the first
frame starts the animation): the first red run tapped `Archive` off
screen and failed for that reason, not the claim.

Mutations and what went red (outputs in the scratchpad, `B057-*`):

- base `_run` (no check): back, close control and new-selection tests
  red; Archive guard green.
- prune counted: unit test "a prune and a hold are not the person's
  change" and the widget guard "though a note left the view meanwhile"
  red.
- base `_show`, `_chooseSort`, `_toggleLayout`: all four
  "before this device's settings are read" tests red (OpenView sent
  under `Manual`; sort sheet opened; `SetNoteLayout(list)` sent).

The lead's brief took over the status changes, `roady task review` and
the commit (permission given for this repository); nothing committed in
the store.
- 2026-10-09 lead: executor hand-back at 11df7cdc (1948 passed; mutations red; a guard test the plan wrote could not fail and was replaced by one that can). Review round 1 at 11df7cdc.
- 2026-10-09 lead, round 1: exit back at 11df7cdc, 2 findings (notes-list.md:657 "nothing is sent" is false for Trash and Labels; the test fake _Keep._write pins a trashed note the real core refuses) and 1 nit (notes-list.md:719-720 reflow); no signal; probes ran (four mutations red), 1948 passed. Executor resumed.

## Review round 2

- Finding 1 (notes-list.md "nothing is sent"): changed to "no view is
  opened". Choosing Trash still reads `TrashWindow`, and the drawer
  reads `Labels`; only the `OpenView` waits for the settings read.
- Finding 2 (`_Keep._write` pins a trashed note): `SetPinned`,
  `SetArchived` and `SetColour` now go through `_writeLive`, which
  answers `NoteInTrash` for a trashed note, as the core does. `Trash`
  and `Restore` keep `_write`. The guard is now true to the core: `c`'s
  pin is refused too, so the test also checks "2 notes could not be
  pinned", and its title says "the refused notes in view". The
  selection still ends as `b` alone: the hold puts `b` and `c` in, and
  the redraw it triggers prunes `c`, which is not in the view.
  Mutation re-run (`keepOnly` counted as the person's): the guard is
  red (no "1"; two notes stay selected), and so is the unit test "a
  prune and a hold are not the person's change"; green after revert.
- Nit: the layout paragraph reflowed; no line over 80.
- 2026-10-09 lead, round 2: executor fixed both findings and the nit at 8d61bb13 (the fake refuses a trashed note; the mutation still red); 1948 passed. Same reviewer re-checks at 8d61bb13.
- 2026-10-09 lead, round 2: exit accept at 8d61bb13, 0 findings; the prune mutation red; 1948 passed. Accept at 8d61bb13; the maintainer reads the veto table (the colour slip dropped, the sort and layout taps folded in) at the accept.
