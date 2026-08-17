# Plan

## Analysis

`LabelsScreen` (`frontend/lib/notes/presentation/labels/labels_screen.dart`)
is one screen serving two modes. What it has today:

- `_CreateLabelRow` (`:307-350`) is a `TextField` row with two states, idle
  (plus + hint) and creating (cancel / field / done). It is built only
  `if (!selecting)` (`:231`).
- `_creating` is not set by a tap; it is set by a listener on `_createFocus`
  (`:75-79`). So **whoever asks for focus puts the row into its typing
  state** — which is why both new entry states are expressible with the
  existing widget.
- Select mode's search is the app-bar `TextField` (`:210-221`), backed by
  `_filterController` and `_filter`, `autofocus: true`.
- `_submitCreate` (`:109-123`) calls `LabelService.create`, which returns
  null when an active label answers to the name — the snackbar path.
- `StreamBuilder<LabelIndex>` is inside the `Scaffold` (`:223`), so the app
  bar cannot see the index.

The rule to reuse is `LabelIndex.nameToCreate` (`label_index.dart:138-145`):
the trimmed query unless an *active* label answers to it. A trashed one
answering is deliberately not null, because `LabelService.idForName`
(`label_service.dart:75-83`) restores that entry with the notes it carried.
`InlineLabelPicker` (`inline_label_picker.dart:51-58`) already renders
exactly this row; the select screen must offer the same thing, not a second
copy of the rule (T011).

Applying it needs two calls the screen already makes elsewhere:
`labels.idForName(name)` for the id, then `notes.addLabel(...)`
(`note_service.dart:236-242`), which is transactional and idempotent —
`linkLabel` is an `insertOrIgnore`, so a restored label the note already
carries costs nothing and touches nothing. `LabelService` deliberately
writes no note row outside `purge`; adding a create-and-attach method there
would break an invariant its class doc states, for no gain (T016 gave each
feature a service that owns *its* writes; the note write is
`NoteService`'s).

The two drawer entries (`app_drawer.dart:70-80` and `:137-151`) push the
identical `LabelsScreen.edit()`.

## Implementation strategy

**One field at a time, by construction.** In select mode the app-bar filter
is shown only when `index.active.isNotEmpty`, and the create row is a
`TextField` only when `index.active.isEmpty`. The conditions are
complements, so no state can put two fields holding the same name on screen.

That makes the app bar depend on the index, so the `StreamBuilder<LabelIndex>`
moves out to wrap the whole `Scaffold`. While `!snapshot.hasData` the app
bar shows the plain title and no create row is mounted: an autofocused
field mounted on the first frame and removed on the next would steal focus
from the field that should hold it.

Three shapes of the create affordance, chosen by mode and index:

| state | create row |
| --- | --- |
| edit mode | `_CreateLabelRow` as today, `autofocus` when `startCreating` |
| select, `active` empty | `_CreateLabelRow`, autofocused, the one field |
| select, `active` non-empty | tap row, iff `nameToCreate(_filter) != null` |

The tap row is a new private stateless widget in the same file, matching
`InlineLabelPicker`'s row exactly: `ValueKey('create-label')`, `Icons.add`,
`Text('Create "$name"')`.

**Submitting**: `_submitCreate` keeps its edit-mode behaviour (including the
duplicate-name snackbar, still reachable there). Select mode routes both
the tap row and the create field's submit through one method that calls
`idForName` then `addLabel`, then re-reads the note the way `_toggleOnNote`
does so the tick appears. No filter clearing: the typed name now matches an
existing label, so the tap row disappears and the label shows ticked in the
list — which is the feedback.

**The drawer**: a third named constructor, `LabelsScreen.create()`, setting
`mode = LabelsMode.edit` and a private `startCreating` field. Reasons in
`10-description.md`; call sites read as intents (`.edit()`, `.select()`,
`.create()`) rather than an option flag, and `LabelsMode` stays at two
values because what the page is *for* has not gained a third answer.

## Files to modify

- `frontend/lib/notes/presentation/labels/labels_screen.dart` — the
  constructor, the `StreamBuilder` move, the conditional app bar, the three
  create-row shapes, the select-mode create-and-apply.
- `frontend/lib/notes/presentation/notes_list/widgets/app_drawer.dart` —
  "Create new label" pushes `LabelsScreen.create()`; "Edit" unchanged.
- `frontend/test/notes/labels_screen_test.dart` — the eight tests.

Nothing in `lib/notes/domain/` changes. No ADR is affected: this uses the
label rules rather than altering them, so `frontend/doc/architecture/labels.md`
stays true as written.

## Checklist

1. Add `LabelsScreen.create()` and the `startCreating` field.
2. Point the drawer's "Create new label" at it.
3. Lift the `StreamBuilder` outside the `Scaffold`; render the plain title
   and no create row until `snapshot.hasData`.
4. Show the app-bar filter only when `active.isNotEmpty`; give select mode
   a title (`Label note`) for the other case.
5. Add the tap row widget and build it when
   `selecting && nameToCreate(_filter) != null`.
6. Build `_CreateLabelRow` in select mode when `active.isEmpty`, with
   `autofocus` — and in edit mode with `autofocus: startCreating`.
7. Route select-mode creation through `idForName` + `addLabel`, then
   refresh `_noteLabelIds`.
8. Write the eight tests.
9. `fvm dart format .`, `fvm flutter analyze`, `fvm flutter test`.

## Risks

- **Focus fighting on the first frame.** Step 3 is what prevents it; a test
  asserting exactly one `TextField` on an empty account is what proves it.
- **The app bar changing shape after the first label is created.** Intended:
  the filter field appears because there is now something to filter, and it
  takes the focus the create row has just released. Verify it does not
  reopen the keyboard on a row the user did not touch.
- **`autofocus` fires once per mount.** A create row dismissed and rebuilt
  will not re-grab focus; that is correct, and is why `_createFocus`'s
  listener stays the thing that drives `_creating`.
- Two agents' worth of edits to `labels_screen.dart` would collide; nothing
  else in flight touches it.
