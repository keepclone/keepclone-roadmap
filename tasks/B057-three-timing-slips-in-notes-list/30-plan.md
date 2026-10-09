# B057 plan

## Open to veto

| Question | Default | Why | Alternative |
| --- | --- | --- | --- |
| The colour slip | Dropped: settled by `B096` | A colour run that is not clean closes the sheet, so no later swatch acts on the narrowed selection; `B096`'s plan names this edge and its tests pin it | Keep it and add a test: duplicates `B096`'s |
| What a run does to a selection the person changed while it ran | Leaves it as the person left it; the refusal is still said | Back means "I am done with this selection", and a new selection is the person's latest intent; neither should be replaced by a run they no longer watch | Narrow to the refused notes still selected: a new selection of other notes made during the run would be emptied. Skip only when the selection is empty: a new selection would be replaced by the refused notes |
| A destination chosen before the settings are read | Recorded (title, drawer mark), no view opened; the read opens it | No card is drawn in an order the device did not choose, which is the documented rule; one `OpenView`, not two | Open at once and re-open when the read lands: a moment of cards in manual order, then a reorder, and a second `OpenView`/`CloseView`. Disable the drawer until then: traps the person on the "could not be read" screen |
| The sort control and column toggle before the read (folded in) | A tap is ignored until the read lands | Same window and same function; the toggle already ignores a tap while a write is out | Disabled (greyed) buttons: a grey flash on every start for the few milliseconds the read takes. Leave them: the sheet ticks `Manual` whatever the device carries |

## Analysis

```yaml
at e5cdb09b, mobile/lib/notes/list/:
  notes_list_screen.dart:
    537-561 _run: pause, actOnEach, resume (whose redraw prunes the
            selection to the view, 171-174 _redraw/keepOnly); then, if
            mounted and the run was not clean,
            `if (holdRefused) _selection.holdOnly(refused)` and _say.
            Nothing checks what the selection became meanwhile.
    837-846 _stepBack: drawer, then `_selection.clear()`, then home
    905     SelectionAppBar onClose: _selection.clear
    428-432 _tapped while selecting: toggle; 449 _pressed: select
    468-471 _lifted: clear (a drag; the view is paused during a run,
            but the masonry is still drawn and a press still lands)
    186-199 _start: settings() -> _sort, _layout; on failure
            _couldNotStart; then `_view.open(_sort, _showing.filter)`
    758-766 _show: sets _showing (and the trash's actions), then
            `_view.showAnother(sort: _sort, ...)` - _sort is the
            default manual until _start has read it
    855     drawer onDestination -> _show
    716-729 _chooseSort: sheet with `inForce: _sort`
    733-751 _toggleLayout: flips _layout; ignores a tap while
            _storingLayout
    932-944 _body: _couldNotStart -> _Trouble(onRetry: _start); not
            open -> spinner
  selection.dart:
    41      holdOnly: replaces the set
    49-55   keepOnly: the prune
  open_notes_view.dart:
    149-170 open: returns at once when a view is open (150); while one
            is in flight it records the newer pair and the open in
            flight re-asks (153)
```

Slip 2 (the colour sheet): `_colourSelection` (594-605) answers the
sheet `false` on a run that is not clean, and the sheet pops itself
(`note_colour_sheet.dart` 61-72). Settled by `B096`; nothing to do.

## Implementation Strategy

**A run leaves a selection the person changed.** `_run` narrows to
the refused notes only when the selection has not been changed by the
person since the run started. The person's changes are `select`,
`toggle` and `clear` (back, the close control, a tap, a long press, a
lift). Not the person's: the prune `_redraw` does (including the one
`resume` triggers before the hold, which is what empties an archived
note out of the selection in Notes), and another run's own narrowing.
How "changed since" is tracked is the executor's choice; it must not
count those two. `holdRefused: false` (an undo) keeps leaving the
selection alone. `holdOnly`'s doc comment and `_run`'s say the rule.

**No view before the settings are read.** The screen knows whether
this device's settings have been read. Until they have:

- `_show` sets `_showing` (and enters or leaves the trash) as now, and
  opens no view.
- `_chooseSort` and `_toggleLayout` return at once.

`_start`, on a successful read, marks the settings read, then opens
the view for whatever `_showing` is by then, under the read sort. A
failed read leaves it unread; the retry is `_start` again. `_stepBack`
and `_readLabels` reach `_show` and need nothing of their own.

Rejected on the way: re-opening through `showAnother` from `_start`
(cards drawn in manual order, then reordered; two opens), and changing
`OpenNotesView.open`'s early return (its contract is tested and right:
the screen asked twice).

## Files to Modify

```yaml
mobile/lib/notes/list/notes_list_screen.dart: _run's hold; the
  settings-read state; _start, _show, _chooseSort, _toggleLayout; doc
  comments on each
mobile/lib/notes/list/selection.dart: only if the "changed since"
  tracking lives on NotesSelection; holdOnly's comment either way
mobile/test/notes/list/notes_list_selection_test.dart: slip 1's tests
mobile/test/notes/list/notes_list_screen_test.dart: slip 3's tests
mobile/test/notes/list/selection_test.dart: only if NotesSelection
  changes
mobile/doc/architecture/notes-list.md: the two rules, in "A batch is
  one command per note, drained once" (the partly refused paragraph)
  and "One screen, several destinations" (beside "A destination chosen
  while the first open is still in flight", and the layout paragraph's
  "until then the toggle's icon is the default's")
```

## Task Checklist

1. Check the assumptions under Definition of done.
2. Write slip 1's widget tests and see each red where the claim is new:
   - back pressed while a batch is out, one note refused: when the run
     ends, selection mode is closed (the list's own bar, no card
     marked) and the refusal sentence shows;
   - a new selection made while a batch is out is exactly the selection
     when the run ends;
   - an Archive in Notes nobody touched, one note refused, still
     leaves exactly that note selected (a guard: green before and
     after, against a tracking that counts the prune).
3. Make `_run` follow the rule; tests green.
4. Write slip 3's widget tests and see each red:
   - a destination chosen after the settings read failed, then Try
     again: its view opens under this device's sort, and every
     `OpenView` sent carries that sort;
   - a destination chosen while the settings read is out: the same;
   - a tap on the sort control and on the column toggle before the
     read lands sends no `SetNoteSort` / `SetNoteLayout` and opens no
     sheet.
5. Add the settings-read state; tests green.
6. Update `notes-list.md` and the doc comments.
7. Run the Definition of done.

## Boundaries

- `act_on_selection.dart` stays as it is: every note attempted,
  `BatchOutcome` composed from the replies.
- The colour sheet (`note_colour_sheet.dart`) and `_colourSelection`'s
  close-on-refusal are `B096`'s and stay.
- `_runForTheSheet` (the label sheet) neither narrows nor says, as now.
- A clean run touches the selection no more than today: whether a
  clean batch in a label's view ends the mode is `B126`'s question.
- `OpenNotesView` does not change; the fix is the screen's.
- What back does and in which order (`_stepBack`, the `PopScope`'s
  `canPop`) does not change.
- `_deletedNotesReturned` (`B209`) and `main.dart` (`B069`) are not
  touched.
- No core change, no new command, no new dependency, no new slice edge.

## Definition of done

Product checks, from `mobile/`:

```bash
fvm dart format .
fvm flutter analyze
fvm flutter test
```

and `cairn arch check` from the root. No device step: both slips are
driven by a widget test over the fake core.

Assumptions about the tree, to check before the first edit:

- `holdOnly` is called only from `_run`.
- `_view.open` is called only from `_start`; `showAnother` from `_show`
  and `_chooseSort`.
- `notes_list_selection_test.dart` has `_Withholding` (a reply held
  until released) and `notes_list_screen_test.dart` has
  `refusingSettings` and a device `sort` on its fake.
- No test today expects a view opened before the settings are read.

## Shared with tasks in flight

None: no mobile task is ready, in progress or in review today. `B126`
(backlog) changes what a clean batch does to the selection in a label's
view; this task changes only a partly refused run's hold, and
`B126`'s criterion "a partly refused run still leaves the selection
holding the refused notes" stays true for an untouched selection.

## Risks

- A test that holds the settings read cannot settle: the spinner
  animates for ever, so `pumpAndSettle` times out there. What would
  show it: a test that hangs until its timeout.
- A "changed since" that counts `resume`'s prune stops an archive in
  Notes from keeping its refused note selected. The guard test in step
  2 shows it.
