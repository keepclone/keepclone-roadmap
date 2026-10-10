# Plan — B126: end selection mode after Archive or Unarchive in a label's view

Read at main `7a590648`, and written against the tree T061 leaves.
T061 (executing) replaces the per-note batch: `act_on_selection.dart`
goes, the list's `_run` sends one `ActOnNotes` command and reads one
reply naming the applied and the refused ids, and the view is no longer
paused around a batch. Its plan keeps the selection rules as they are
and does not take B126. This task changes the batch path in
`notes_list_screen.dart`, so it runs after T061 lands (V6).

## Open to veto

| # | Default taken | Rejected alternative, and why |
|---|---|---|
| V1 | **Plan for Keep ending the mode** after Archive in a label view. Keep ends selection mode after Archive on its main list, and its action bar closes after an action generally. The check is written in `10-description.md` ("The Keep check"); the maintainer runs it before execution. | Plan for "stays": against what Keep does everywhere it has been seen. If the check says "stays", the task becomes one test pinning today's behaviour, and this plan is replaced. |
| V2 | **Archive and Unarchive only.** Pin and colour keep the selection, as now; a test pins each. The colour sheet stays open over the selection on purpose. | End the mode after pin and colour too: Keep's behaviour there is unchecked, and it would change the main list as well, a wider scope than the finding. The Keep check's second look feeds a separate task if Keep ends it after pin. |
| V3 | **A mixed selection's clean run ends the whole mode**: the notes the press did not change (archived notes under Archive) are deselected too. | Keep them selected: the person pressed Archive for the selection as a whole, and Keep's action bar closes after an action rather than narrowing. |
| V4 | **One rule in every view, not a label-view branch.** After a clean Archive or Unarchive the selection holds exactly the refused notes, which is none, so the mode ends. In Notes and Archive the notes leave the view and the redraw's prune already empties the selection; the explicit end does the same there first or second. | A branch on `_showing.isLabel`: a view test for a rule that holds everywhere, and the mode's end would still hang on the prune in two views and on a call in the third. |
| V5 | **The end is the list's change, not the person's**: `NotesSelection.holdOnly` over the refused ids, which `changesByPerson` does not count. It applies only when the person has not changed the selection since the run began, as the partly refused hold does today (B057). | `clear()`: counted as the person's, so a run that lands later would read it as a change the person made. A new `end()` method on `NotesSelection`: a second name for `holdOnly(const [])`. |
| V6 | **`depends_on: T061`.** Both change `_run` and `_archiveSelection`; the tests assert the command T061 introduces. | Write it against main: the batch path it names is deleted by T061. |
| V7 | **Trash keeps ending the mode through the prune.** Its notes leave every view, a label's included. | Make trash explicit too: no behaviour changes, and it widens the diff. |

One question carries a signal and is reported to the lead, not decided
here: the Keep check's two outcomes lead to different work (V1).

## Analysis

```yaml
main at 7a590648 (T061 rewrites the run, not these rules):
  mobile/lib/notes/list/notes_list_screen.dart:
    _redraw (~182): selection.keepOnly(view's card ids); the doc
      comment says this is what ends the mode after an archive or a
      trash, "nothing clears it explicitly"
    _run (~554): reads changesByPerson before the run; on a run that is
      not clean, holds only the refused ids if the person did not
      change the selection meanwhile (holdRefused false for an undo);
      a clean run touches nothing
    _archiveSelection (~669): reads the ids first, runs, offers Undo
      over outcome.applied with holdRefused false
    _selectionBar / _changedBy (~926-957): a label view offers Archive
      and Unarchive each for the selected cards it would change
  mobile/lib/notes/list/selection.dart:
    holdOnly: replaces the set, not counted as the person's
    keepOnly: the prune; never adds an id
  mobile/doc/architecture/notes-list.md:
    "Selecting notes": "Every redraw prunes it ... which is what ends
      the mode after an archive or a trash ... Nothing clears it
      explicitly."
    batch section: "The notes stay in that view, moved between Others
      and Archive, so the selection stays too."
  mobile/test/notes/list/notes_list_selection_test.dart:
    group 'a label view': archive and unarchive tests assert the
      command and the undo, never the selection
    group 'a batch': B057's tests (back, close, a new selection while
      a run is out; an untouched run holding its refused notes)
    no test asserts that a clean pin keeps the selection
the core: ViewFilter::Label admits live notes, archived or not, so the
  notes stay in the view after Archive
```

## Implementation Strategy

```text
SD  Archive in a label view, the selection untouched while it ran
person      list screen                     core
 Archive ─▶ ids = selected live notes
            before = changesByPerson
            ── ActOnNotes(ids, archived) ─▶
            ◀─ applied, refused ──────────
            if changesByPerson == before:
              holdOnly(refused)    (empty on a clean run: mode ends)
            Undo snackbar over applied
```

- `_run` learns one more rule, asked for by the caller: after the run,
  hold the refused notes whether or not the run was clean. Archive and
  Unarchive ask for it; pin, colour and the undo do not. The parameter's
  name says what it does for the selection; the executor names it.
- The refusal sentence and the Undo stay as they are.
- Nothing else in the screen changes.

## Files to Modify

```yaml
mobile/lib/notes/list/notes_list_screen.dart:
  _run: the rule above; its doc comment
  _archiveSelection: asks for it; its doc comment (the ids are read
    first because the selection ends in every view now)
  _redraw: doc comment (the prune ends the mode after a trash; an
    archive ends it itself)
mobile/lib/notes/list/selection.dart:
  doc comments of holdOnly (also a clean archive's empty hold) and
  keepOnly ("nothing clears it explicitly" is no longer true)
mobile/test/notes/list/notes_list_selection_test.dart: the claims below
mobile/doc/architecture/notes-list.md:
  "Selecting notes" paragraph and the batch section's label-view
  sentence, as above; nothing else
```

## Task Checklist

0. The maintainer's Keep check (`10-description.md`) has an answer. If
   it is "stays", stop: this plan does not apply.
1. Check the assumptions below against the tree T061 left.
2. Write the tests for claims 1-3 and see them fail.
3. Change `_run` and `_archiveSelection`; claims 1-3 pass.
4. Write the remaining tests; each must fail under a change that breaks
   the claim it names.
5. Doc comments and `notes-list.md`.
6. Product checks.

Claims the tests must prove (the executor picks how):

```yaml
label view:
  1: a clean Archive over live notes ends selection mode; the notes are
     under Archive
  2: a clean Unarchive over archived notes ends selection mode
  3: a mixed selection's clean Archive ends the mode; its archived note
     is not left selected
  4: Undo after a clean Archive sends the reverse over exactly the
     applied ids, and leaves a selection made since then as it is
  5: a partly refused Archive leaves exactly the refused notes selected
     and says how many
  6: a selection the person changed while a clean Archive was out is
     the one left when it ends; back pressed meanwhile leaves the mode
     closed
  7: a clean pin keeps the whole selection
  8: a clean colour keeps the whole selection, the sheet open
every view:
  9: B057's tests and the Notes and Archive views' archive tests pass
     unchanged
```

## Boundaries

```yaml
- pin, colour and the label sheet keep the selection behaviour they
  have; the colour sheet stays open over the selection (V2)
- trash, its question and its undo are unchanged (V7)
- the undo's run never ends or narrows a selection (holdRefused false
  stays)
- NotesSelection.changesByPerson counts what it counts now; the end is
  not counted (V5)
- keepOnly stays the prune on every redraw and never adds an id
- which ids Archive and Unarchive act on is unchanged: _changedBy,
  selectedChangedBy, the bar's offers
- B057's rules stand: back, the close control, a tap or a long press
  during a run is a later choice and wins
- no core change, no message or binding change; T061's ActOnNotes shape
  is used as it lands
- not taken here: U014 (pin and the archive), B127 (the Others heading)
- frontend/ untouched
```

## Definition of done

```yaml
product checks (doc/toolbox.md):
  - cd mobile && fvm dart format .
  - cd mobile && fvm flutter analyze
  - cd mobile && fvm flutter test
assumptions about the tree after T061:
  - _run exists in notes_list_screen.dart, reads changesByPerson around
    one actOnNotes call, keeps holdRefused, and its outcome names the
    applied and the refused ids
  - _archiveSelection reads the ids before the run and offers Undo over
    the applied ids
  - NotesSelection.holdOnly and changesByPerson are as on main
  - the test file's fake answers ActOnNotes, and WithholdingCore can
    hold that command
  - group 'a label view' exists, asserting ActOnNotes instead of
    per-note SetArchived
```

## Risks

```yaml
- without T061's pause the view's change can land after the reply; the
  end must not be undone by it. keepOnly only removes, so a later
  redraw cannot reopen the mode; a test whose view change lands after
  the reply would show it
- T061 reshapes _run more than its plan says (for example the hold
  moves out of it); then the rule goes where the outcome and
  changesByPerson are read, and the log says so
- the Keep check answers "stays" (V1): the plan is replaced, not bent
```
