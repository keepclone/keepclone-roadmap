# Log

## Baseline, at `d14fa4f` (before the first edit)

Branch `feat/F118-acting-on-notes-from-the-list` cut from local `main`
at `d14fa4f` (the worktree's `origin/main` is stale and was not used).

```text
cd mobile && fvm flutter analyze                     No issues found! (6.9s)
cd mobile && fvm flutter test                        All tests passed! (704)
cd mobile && fvm dart format --output=none
            --set-exit-if-changed .                  118 files, 0 changed
cairn arch check | grep "mobile/" | wc -l            0
git diff main -- core frontend mobile/lib/core
  mobile/test/support mobile/packages pubspec        0
git diff main -- list/layout list/preview            0
grep -rln "\.pinned\b" mobile/lib/notes/list         0   (1 expected
                                                     once selection.dart
                                                     exists)
grep selected|selection  list/layout                 0
grep "ViewFilter\." open_notes_view.dart             2   (the two
                                                     hard-coded notes()
                                                     this task removes)
grep sort/compareTo/case  the three new files        3   (grep's "No such
                                                     file" lines: the
                                                     files do not exist)
grep _NotBuiltYet drawer | grep -c Archive           1   (the tile this
                                                     task fills)
```

Every line answered what the plan implies it answers before the change.
No pre-existing hit is carried.

## Plan corrections

- **F115 has landed.** `notes_list_screen.dart` at `d14fa4f` carries
  `SyncStatusAction` in the app bar and `SyncBanners` as the first sliver;
  the two "the slot F115 fills" comments the plan names are gone. Per the
  plan's own rule, those widgets are left alone, and the selection bar
  swaps the whole `AppBar`, so the sync indicator is not on the batch bar
  (Keep's batch bar carries no sync control either).
- **The slice registry already allows `sync` and `editor`.** No edge is
  added; `mobile/doc/slices/list/meta.yml` is not edited (V14).

## Escalated: the label sheet has no answer to seed it from

Acceptance criterion 5 asks the label sheet to say which labels the
selection has all of, some of or none of, **with no label name compared
in Dart**. Read out of the generated bindings at `d14fa4f`:

- `Card.labels` and `Note.labels` are `List<String>` — label *names*,
  resolved through the alias chain. Neither carries a label id.
- `Labels` answers `Label { id, name, trashed }`.
- No command answers a note's label ids (`Command` has no such
  variant); the editor only ever adds a label and never removes one, so
  it has not met this.

So the tri-state needs either a name match (`Card.labels` against
`Label.name` — the comparison the criterion and the plan's Boundaries
forbid) or a scan of `ViewFilter.label` views per label (the scan the
Boundaries also forbid). The plan's premise — "every command this unit
sends is already typed" — holds for the writes (`addLabel`,
`removeLabel`); what is missing is a *read*: label ids per card. That is
the core's (`api.rs`, the generated halves, the fixture), outside this
task's Boundaries, so per the lead's instruction nothing works around it.

What was built: `widgets/label_sheet.dart`, a tri-state sheet whose
coverage comes in **by label id**, with its own test
(`label_sheet_test.dart`), and a batch bar whose `onLabel` is nullable —
the screen passes null, so no label control is drawn rather than one
that does nothing. Wiring it once the core answers is one function
computing `Map<labelId, LabelCoverage>` from the selected cards and one
callback pair calling `addLabel`/`removeLabel` through `_run`.

The task is left `in-progress` for this reason; everything else in the
acceptance criteria is built and tested.

## Plan corrections, continued

- **`OpenNotesView.pause()` nests.** The plan changes `open`, adds
  `showAnother` and makes `retry()` argument-free; it does not mention
  the pause. A flag would let the colour sheet's first run drain in the
  middle of its second (taps can overlap), so `pause()` counts and the
  view drains when the last one is lifted. Test: `two pauses stay quiet
  until both have resumed`.
- **An open in flight follows the newest destination.** `open` was
  guarded by `_opening`, so a destination chosen before the first open
  landed would have been dropped. It now records the newer sort and
  filter and the in-flight open asks again when its answer lands,
  closing the stale id. Test: `a destination chosen while the first
  open is in flight wins`.
- **`phase_route_test.dart` and the walk scroll the drawer to
  `Account`.** The drawer is taller by the label rows (or the "could not
  be read" row when `Labels` is not answered, as in both fakes), and a
  lazy `ListView` does not build a tile below the fold. One
  `scrollUntilVisible` each; nothing else in either test moved.
- **Test file.** The screen's selection, batch, sheet and destination
  claims are in a new `notes_list_selection_test.dart` rather than grown
  into `notes_list_screen_test.dart`: they need a fake core that a write
  changes and a filter selects from, which the existing file's `_Account`
  is not, and the two would otherwise share nothing.

## Every load-bearing claim, and the mutation that reddened it

Each line is a production edit, the test run under it, and what it
failed on. Restored after each.

- **One command per note, one count + window per run** — `_view.pause()`
  deleted from `_run`. `a batch sends one command per note and redraws
  the view once`:
  `Expected: a List<Command_ViewCount> that has length: <1>`
  `Actual: ... length: <3>`
- **The view is never left paused when a run throws** — the `finally`
  replaced by a resume after the `try`. `a run that throws leaves the
  view live`: `Expected: exactly 2 matching candidates` /
  `Found 1 widget with type "NoteCard"`.
- **A refused note is left selected** — `holdOnly` line deleted.
  `a refused note is said and left selected, the rest applied`:
  `Found 0 widgets with text "1"`.
- **Every note is attempted** — `break;` after a refusal in `actOnEach`.
  `act_on_selection_test`: `Expected: ['a', 'b', 'c'] Actual: ['a', 'b']`;
  and the screen's refused test: `SetPinned ... length: <3>` / `<2>`.
- **A window answer for the view just closed is dropped** — `_stillHolds`
  answering `true`. `a window answer for the view just closed is dropped`:
  `Iterable<Command_ViewWindow> that has length: <1>` / `<2>`.
- **A mixed selection pins** — `every` → `any` in
  `everySelectedIsPinned`. `a mixed selection pins rather than
  inverting`: the finder for tooltip `Pin` found nothing (the bar
  offered `Unpin`).
- **`Undo` acts on the ids the write applied** — the archive's undo fed
  `_selection.ids` instead of `outcome.applied`. `archiving says so, and
  Undo un-archives exactly those`: `unordered equals ['a', 'b']` /
  `Actual: ()`.
- **Cancelling the question sends nothing** — `if (!confirmed && false)`.
  `cancelling the question sends nothing`:
  `Expected: an empty iterable Actual: [Command.trash(noteId: a)]`.
- **A selected card is exactly as tall** — the selected card given a
  6-pixel margin. `a selected card is exactly as tall as an unselected
  one` fails, on the `RenderFlex overflowed` the fixed masonry slot
  raises before the rect assertion is reached — red either way.
- **Pauses nest** — `pause() => _pauses = 1`. `two pauses stay quiet
  until both have resumed`: `Expected: <3> Actual: <5>`.

## The gate, at `482022a`

```text
cd mobile && fvm flutter analyze                     No issues found!
cd mobile && fvm flutter test                        All tests passed! (782)
cd mobile && fvm dart format --output=none
            --set-exit-if-changed .                  134 files, 0 changed
cairn arch check | grep "mobile/" | wc -l            0
git diff main -- core frontend mobile/lib/core
  mobile/test/support mobile/packages pubspec        0
git diff main -- list/layout list/preview            0
grep -rln "\.pinned\b" mobile/lib/notes/list         1  (selection.dart)
grep selected|selection  list/layout                 0
grep "ViewFilter\." open_notes_view.dart             0
grep sort/compareTo/case  the three files            0
grep _NotBuiltYet drawer | grep -c Archive           0
git diff main -- mobile/lib/notes/editor main.dart   0
```

No gate line was refused by the toolchain guard. What the guard did
refuse was a heredoc or a compound shell line in this isolated worktree
("too complex to verify that it stays inside the worktree"); plain single
commands and the Edit tool went through.

## Review: accepted with fixes

The maintainer took the label gap as a follow-up (option A), so
`Closes F118` stands. Six findings were fixed at `a296fd1`, each with a
test seen red first against the unfixed line (or a mutation of it).

- **The Undo notice never went away.** On this Flutter a `SnackBar`
  with an action persists unless `persist: false` says otherwise, which
  the frontend set on every snackbar and the port lost. `_say` sets it.
  Test `the Undo notice goes by itself` (archive two, pump ten seconds):
  red was `Expected: no matching candidates / Found 1 widget with text
  "Undo"`.
- **The trash question's tests could not see a trash sent early.**
  Both now take `from` before the overflow is opened and require that
  the only command until the answer is `TrashWindow`. Mutation — the
  batch run moved before `confirmTrashNotes` — reddened both:
  `is deeply equal to [Command.trashWindow()] / Actual:
  (Command.trashWindow(), Command.trash(noteId: a), ...`.
- **A reply landing after the screen went notified disposed
  listenables.** `_run` and `_chooseSort` return when the screen is no
  longer mounted after their await. Tests `a run whose screen went
  meanwhile touches nothing` and `a sort stored after the screen went
  re-opens nothing`, over a `_Withholding` core that holds the reply
  until after the screen is replaced. Red: `A NotesSelection was used
  after being disposed.` and `A OpenNotesView was used after being
  disposed.`
- **The account route had no `finally`.** With counted pauses a throw
  there left the list paused for good. A thrown route is also no longer
  an uncaught error: it says `Your account could not be opened. Try
  again.` Test `an account route that throws leaves the view live`; red
  was the uncaught `Bad state: the route would not open` and the
  sentence missing.
- **The height test measured the grid's slot.** It measures the card's
  own `Material`. Mutation — a selected card one pixel shorter at the
  bottom — reddened the rect: `Expected: Rect.fromLTRB(4.0, 60.0, 196.0,
  132.0) / Actual: ... 131.0)` (beside the overflow it also raises).
- **`SignedOut` and `AccountFull` sentences were untested.** Tests `a
  run refused as signed out says so, not a count` and `a run refused as
  account full says so, not a count`; with the two branches deleted both
  found 0 widgets with their sentence.

Two doc sentences in `notes-list.md` corrected: the undo's ids come
from the `BatchOutcome`, after the write, and the height test measures
the `Material`, not the slot.

### Follow-ups the review named, not fixed here

- The system back during a run clears the selection, and the run's
  `holdOnly(refused)` then re-enters selection mode with the refused
  notes.
- A partly refused tap under the open colour sheet narrows the
  selection to the refused notes, so the swatches tapped after it colour
  only those.
- A destination chosen before `_start` has read the settings opens under
  the manual sort, and `_start`'s own open then returns early because a
  view is already open — the device's sort is never applied.

## The gate, at `a296fd1`

```text
cd mobile && fvm flutter analyze                     No issues found!
cd mobile && fvm flutter test                        All tests passed! (788)
cd mobile && fvm dart format --output=none
            --set-exit-if-changed .                  134 files, 0 changed
cairn arch check | grep "mobile/" | wc -l            0
boundary diff                                        0
list/layout, list/preview diff                       0
grep -rln "\.pinned\b" mobile/lib/notes/list         1  (selection.dart)
grep selected|selection  list/layout                 0
grep "ViewFilter\." open_notes_view.dart             0
grep sort/compareTo/case  the three files            0
grep _NotBuiltYet drawer | grep -c Archive           0
```
