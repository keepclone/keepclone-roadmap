# Result — B126

## Commit

Branch `fix/B126-a-batch-in-a-label-view-ends-selection`, cut from
`106ba3cb`, tip `a2fa11cf`. Committed by the executor under the lead's
permission (the lead's brief took over the commit, the status changes
and `roady task review`).

```text
fix(notes): end selection mode after an archive in a label's view

In a label's view archived notes stay on screen, moved to its Archive
section, so the redraw's prune never emptied the selection: after a
clean Archive or Unarchive every note stayed selected. Keep ends the
mode there as on its main list (RFC019). A clean run now holds its
refused notes, none, unless the person changed the selection while it
ran; pin, colour and the undo keep the selection as before.

Closes B126
```

## Summary

`_run` in `notes_list_screen.dart` takes `endsSelection`. With it, a
clean run does what a partly refused one already did: `holdOnly` over
the refused notes, which on a clean run is none, so the mode ends. The
same `changesByPerson` check applies, so a selection the person changed
while the run was out stands (B057). Only `_archiveSelection` asks for
it, so Archive and Unarchive end the mode in every view; pin, colour
and the undo do not. In Notes and Archive the prune still empties the
selection first; the explicit end is then a no-op.

## Acceptance Criteria

| Criterion | Evidence | What it showed |
|---|---|---|
| Clean Archive / Unarchive in a label view ends the mode, a mixed selection's included; undo acts on exactly what it changed | tests "a clean Archive ends selection mode, the notes under Archive", "a clean Unarchive ends selection mode", "a mixed selection's clean Archive ends selection mode, its archived note deselected too", "Undo after a clean Archive takes back exactly those, and leaves a selection made since as it is"; existing "a mixed selection archives/unarchives only its … and Undo takes back only those" | all four new tests red at `106ba3cb` (`Cancel selection` still found; count `2` instead of `1`), green after. Mutation "the undo's run also ends the selection" turns the Undo test red |
| A partly refused run still holds the refused notes and says so | test "a partly refused Archive leaves exactly the refused note selected, and says so"; B057's "an archive nobody touched while it ran leaves exactly the refused note selected" | green at base and after; mutation "the hold drops the refused notes" (`holdOnly(const [])`) turns it red, with five existing refusal tests |
| A selection the person changed while the run was out is the one left | tests "a selection made while a clean Archive is out is the one left when it ends", "back pressed while a clean Archive is out leaves the mode closed when it ends" | the first goes red under mutation "the end is `clear()` regardless of the person" (V5's rejected alternative). The second cannot be made red by any mutation of the new rule found, because nothing in the end re-selects; it stays as a guard on B057's rule in a label's view |
| Pin and colour keep the selection, recorded and pinned by tests | V2 in `30-plan.md`; tests "a clean pin keeps the whole selection", "a clean colour keeps the whole selection, the sheet open" | mutation "pin and colour pass `endsSelection: true`" turns both red, and the existing "each tap writes to every selected note and it stays open" too |
| A widget test per case, seen red first | the nine new tests in group 'a label view' | claims 1-4 red at base (`B126-red`); claims 5-8 already true at base, each made red by the mutation named above |
| `flutter analyze` and `flutter test` clean | product checks below | see Tests |

## Changes

```yaml
mobile/lib/notes/list/notes_list_screen.dart:
  _run: endsSelection; the hold reads isClean ? endsSelection :
    holdRefused, under the unchanged changesByPerson check; the refusal
    sentence only when not clean, as before
  _archiveSelection: passes endsSelection; doc comment says why the
    undo's ids are the applied ones
  _redraw: doc comment (the prune ends the mode after a trash and an
    archive outside a label's view)
mobile/lib/notes/list/selection.dart:
  holdOnly, keepOnly: doc comments ("nothing clears it explicitly" was
    no longer true)
mobile/test/notes/list/notes_list_selection_test.dart:
  nine tests in group 'a label view', claims 1-8
mobile/doc/architecture/notes-list.md:
  "Selecting notes" paragraph; the batch section's label-view sentence
  and the Undo sentence
```

## Tests

```yaml
cd mobile && fvm dart format .:   1 file reformatted (the new tests), then clean
cd mobile && fvm flutter analyze: No issues found
cd mobile && fvm flutter test:    2305 passed, All tests passed
cairn arch check:                 no findings
selection test file:              67 passed (58 before, 9 new)
mutations (selection test file, each reverted):
  undo passes endsSelection: 1 red  (Undo after a clean Archive …)
  end via clear() before the check: 1 red  (a selection made while a
    clean Archive is out …)
  pin and colour pass endsSelection: 3 red  (clean pin, clean colour,
    the colour sheet's "stays open")
  holdOnly(const []) for the refused: 6 red  (the label view's partly
    refused Archive and five existing refusal tests)
device: none, as the brief says
```

## Documentation

`mobile/doc/architecture/notes-list.md` now says a clean Archive or
Unarchive ends the mode in a label's view, how (`holdOnly` over none,
not counted as the person's), and that pin and colour keep it. No ADR:
the decision is local to the list and was settled by RFC019.

## Follow-up

None. U014 (pin and the archive) and B127 (the Others heading) stay out
of scope, as the plan says. Whether Keep ends the mode after pin is
still unchecked; the description already routes that to another task.
