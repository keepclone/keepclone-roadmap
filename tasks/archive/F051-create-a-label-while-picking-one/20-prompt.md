# Execution prompt

Implement F051 in `frontend/`. Read `10-description.md` for the four entry
cases and the decisions already settled, then `30-plan.md` for the shape.
Do not re-litigate the decisions; they are recorded with their reasons.

## What you are building

`LabelsScreen` must offer a create affordance in `LabelsMode.select`, and
the drawer's two entries must land in different states.

Four entry cases, all in `labels_screen.dart` and `app_drawer.dart`:

1. **select + something typed** — a tap row `+ Create "<typed>"`, shown
   exactly when `index.nameToCreate(_filter)` is non-null. Its text comes
   from the app-bar filter (`_filter`), never from a second controller.
2. **select + empty account** — no filter field at all (nothing to filter),
   and the create row is the screen's one field, focused.
3. **drawer "Create new label"** — `LabelsScreen.create()`, a new named
   constructor, lands with the create field focused.
4. **drawer "Edit"** — `LabelsScreen.edit()`, unchanged: idle, nothing
   focused.

## Rules that are not negotiable

- **One text field on screen at a time.** The app-bar filter exists only
  when `index.active.isNotEmpty`; the create row is a `TextField` only when
  `index.active.isEmpty`. The two conditions are complements, which is what
  makes the property structural rather than a matter of care.
- **The create rule is `LabelIndex.nameToCreate`.** Do not re-derive it, do
  not add a second name comparison. A *trashed* label answering to the name
  is deliberately offered for creation.
- **The name-to-id rule is `LabelService.idForName`.** It restores a trashed
  entry rather than minting a second id. `LabelService.create` returns null
  on an existing name and is the wrong call for the select screen.
- **`LabelService` writes no note row except in `purge`.** Its class doc
  says so; keep it true. The screen sequences `labels.idForName(name)` then
  `notes.addLabel(...)`, the same two services `_toggleOnNote` already
  sequences.
- Wording and icon match `InlineLabelPicker`: `Icons.add` and
  `Create "<name>"`, with the same `ValueKey('create-label')`.

## Constraints

- `LabelsMode` stays at two values. What differs between the drawer's two
  entries is the initial focus, not what the page is for.
- Dart/Flutter rules in `frontend/CLAUDE.md`: small private widget classes,
  `const` where possible, 80-column lines, no trailing comments.
- `fvm flutter analyze` clean and `fvm flutter test` green before you are
  done, run from `frontend/`.

## Tests

Add to `frontend/test/notes/labels_screen_test.dart`, `testWithHarness` and
`package:checks`, named after the behaviour. One per entry case:

- `typing a name no label answers to offers to create it`
- `a typed name an existing label answers to is not offered`
- `creating from the picker puts the new label on the note`
- `an account with no labels opens straight into a focused create field`
- `an empty search with labels present offers nothing to create`
- `creating a name a trashed label answers to brings that label back onto
  the note`
- `the drawer's create entry lands in a focused create field`
- `the drawer's edit entry lands on an idle labels page`

The two drawer tests drive the real drawer: pump `NotesListScreen` through
the harness, open the drawer, tap the entry. The rest pump `LabelsScreen`
directly.

## Documentation

`frontend/doc/architecture/labels.md` describes the label rules. If you
change nothing about them — and you should not — it needs no edit. If the
first-frame guard below turns out to bite, that belongs in
`frontend/doc/architecture/things-that-bit-us.md`.

## The detail most likely to be got wrong

The screen's shape now depends on `index.active`, and on the first frame
the stream has no value yet. An autofocused field mounted on that frame and
removed on the next steals focus from the field that should have it. Decide
the shape only once `snapshot.hasData`; until then show the plain title and
mount no create row.
