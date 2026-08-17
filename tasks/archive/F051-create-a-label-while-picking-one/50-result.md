# Result

## Commit

```text
feat(labels): let the note's label picker create the label it is missing

Labelling a note offered only labels that already existed: typing a name
no label answered to filtered the list to nothing and left no way out,
and the drawer's "Create new label" landed on the same idle page its
"Edit" entry did.
```

## Summary

`LabelsScreen` now offers a create affordance in `LabelsMode.select`, and
the drawer's two entries land in different states.

Four entry cases:

| entry | what it does now |
| --- | --- |
| select, a name typed | `+ Create "<name>"` row, creating the label and putting it on the note |
| select, no labels in the account | the create row is the screen's one field, focused; the app bar is a title |
| drawer **Create new label** | `LabelsScreen.create()`, landing in a focused create field |
| drawer **Edit** | `LabelsScreen.edit()`, unchanged and idle |

The page itself opens quiet: the search field is there to be tapped, not
typed into on arrival, so no keyboard covers the list the user came to tick
a label in. The one field that opens focused is the create row, and only
where there is nothing to tick.

The create row wakes without moving: cancel takes the position the plus
had, create sits at the row's right edge, and the field is ruled off above
and below while it is being typed in — one pixel, the hint's colour, edge
to edge.

The rule for what may be created is `LabelIndex.nameToCreate`, which the
`#` picker in the note body already uses; the rule for which id a name
lands on is `LabelService.idForName`, which restores a trashed entry with
the notes it carried rather than minting a second one. Neither was
re-derived here, and nothing in `lib/notes/domain/` changed.

**One text field on screen, by construction.** The app-bar filter exists
exactly when `index.active.isNotEmpty` and the create row is a `TextField`
exactly when it is not, so no state can put two fields holding the same
name on screen. Both conditions also require the label set to have
arrived: a field autofocused on the first frame and removed on the next
takes the focus from the field that should hold it.

## Changes

- `frontend/lib/notes/presentation/labels/labels_screen.dart`
  - `LabelsScreen.create()`, a third named constructor over
    `LabelsMode.edit` and a library-private `_startCreating`. `LabelsMode`
    stays at two values: what differs is the initial focus, not what the
    page is for.
  - The `StreamBuilder<LabelIndex>` moved outside the `Scaffold`, so the
    app bar can see the set it depends on.
  - The app bar is the filter field only while `filtering`; otherwise a
    title — `Label note` while labelling, `Edit labels` on the edit page.
    That field no longer autofocuses.
  - `_CreateNameRow`, the tap row offering `Create "<name>"`, keyed and
    worded as `InlineLabelPicker`'s.
  - `_CreateLabelRow` gained `autofocus`, which is also what puts it into
    its typing state: `_createFocus` is what drives `_creating`. It became
    a `Column` so its two rules can stretch to the screen's width, and its
    buttons take a style that keeps their icons where the idle plus was —
    zero padding, a 24x48 minimum size and `MaterialTapTargetSize.shrinkWrap`,
    because a padded tap target inflates the layout box and not only the
    hit area.
  - `_createOnNote` sequences `LabelService.idForName` then
    `NoteService.addLabel` — the pair `_toggleOnNote` already sequences —
    and re-reads the note so the tick appears. `LabelService` still writes
    no note row outside `purge`.
- `frontend/lib/notes/presentation/notes_list/widgets/app_drawer.dart` —
  **Create new label** pushes `LabelsScreen.create()`. **Edit** unchanged.
- `frontend/test/notes/labels_screen_test.dart` — twelve tests added.

## Tests

`fvm flutter analyze` clean; `fvm flutter test` green, 851 tests.

Twelve added — one per entry case, one for the create field's own submit,
and one each for the three the user's review settled:

- `the create row keeps its icons in place as it wakes up`
- `the field being typed in is ruled off above and below`
- `the picker opens on the list, not on the keyboard`
- `typing a name no label answers to offers to create it`
- `a typed name an existing label answers to is not offered`
- `creating from the picker puts the new label on the note`
- `an account with no labels opens straight into a focused create field`
- `creating from that field puts the label on the note, and the app bar
  becomes the filter`
- `an empty search with labels present offers nothing to create`
- `creating a name a trashed label answers to brings that label back onto
  the note`
- `the drawer's create entry lands in a focused create field`
- `the drawer's edit entry lands on an idle labels page`

`creating from that field ...` is the one the prompt did not ask for. The
eight it named leave `_createFromField` — the create *field*'s submit in
select mode, and so the only way an account with no labels can create
anything — uncovered, because both create tests tap the offer row. It also
settles the plan's second risk: the app bar becomes the filter as the
create row goes, and one field is on screen throughout without either
grabbing a focus the user did not ask for.

`the create row keeps its icons in place` measures the plus's position and
then cancel's, rather than asserting a number the theme could move.

The two drawer tests drive the real drawer: `NotesListScreen` through the
harness, its menu button, then the entry.

## Documentation Updates

`frontend/doc/architecture/things-that-bit-us.md` gained one entry: an
`IconButton` renders its icon 12 pixels in from where a bare `Icon` does,
and zero padding does not bring it back — `MaterialTapTargetSize.padded`
inflates the layout box, not only the hit area. It cost a debugging round
here and applies to any row that swaps a quiet icon for a button.

Nothing else. `frontend/doc/architecture/labels.md` describes the label
rules this change *uses* — name equality, `nameToCreate`, `idForName`, and
why a trashed entry comes back rather than being minted again — and none of
them moved. No ADR is touched. The first-frame focus guard never bit,
having been built in from the start; that constraint is stated where the
shape is decided.

## Follow-up

None
