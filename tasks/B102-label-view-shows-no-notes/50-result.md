# Result — B102

## Commit

Committed on `fix/B102-label-view-shows-no-notes` as `651ae66`, on
`1e2fb38`:

```text
fix(labels): show a label's archived notes in its view, under Archive

A label's view admitted only live, unarchived notes, so a note that
was archived and carried a label was in no label view: the view read
"Nothing in" a label the note visibly carried. Keep's label view holds
the archived notes too, and so does this one now, last, in a titled
Archive section under Pinned and Others.

The core counts where that section starts (Counted.archived_count), as
it counts where Pinned ends, and a pinned archived note stands in
Archive. Card gains archived so a label view's batch bar can offer
Unarchive for archived cards, Archive for live ones, both for a mix,
each acting on and undoing only the cards it changes.

Closes B102
```

## Summary

A label's view now holds every note not in the trash that carries the
label, archived ones included, as Keep's does (S1). The core orders
them after every live note and counts that tail (`archived_count`), so
the phone draws `Pinned`, `Others`, `Archive` as three sections from
the core's counts (S2, D1, D2). A pinned archived note stands in
`Archive` and is not in `pinned_count` (D4). `Card.archived` (S3) lets
the batch bar in a label view offer `Archive`, `Unarchive` or both
(D3), each acting on the selected cards it changes, with an undo over
exactly those. Notes, Archive and Trash admit, order, section and
offer what they did.

Where to look: `views.rs` (`admits`, `order_key`, `leads`,
`in_the_archive_section`, the two counts) and the screen's
`_selectionBar`/`_changedBy`/`_archiveSelection`.

## Changes

```yaml
core/crates/keepclone-core/src/application/views.rs:
  admits: Label has its own arm, not trashed, archived or not
  order_key: first term in_the_archive_section (label view only),
    then behind_the_pinned
  leads / in_the_archive_section: the one rule the order and both
    counts read
  pinned_count: take-while-leads; archived_count: trailing archived
    cards in a label view, 0 elsewhere
core/crates/keepclone-core/src/application/messages.rs:
  Card.archived; Reply::Counted.archived_count; ViewFilter::Label and
  ViewCount docs
core/crates/keepclone-core/src/application/cards.rs: card_of fills archived
core/crates/keepclone-core/src/application.rs: view_count answers the count
core/crates/keepclone-core/tests/application.rs:
  four pinning tests (admission and order under all seven sorts, the
  counts per view, the pinned archived note, Card.archived per view);
  existing Counted literals and the card field list gain the field
core/crates/keepclone-core/fixtures/golden-path.json: archived, archivedCount
bindings (generated, both halves): frb_generated.rs, frb_generated.dart,
  messages.dart, messages.freezed.dart
mobile/lib/notes/list/open_notes_view.dart:
  archivedCount from Counted, reset with pinnedCount, clamped so it
  never reaches the pinned slice
mobile/lib/notes/list/notes_list_screen.dart:
  _NotesScrollView draws three slices, each its own MasonrySection
  and ValueKey, headings per D2; the selection bar gets onArchive /
  onUnarchive from _changedBy; _archiveSelection takes the ids and the
  value, and its undo reverses only what applied
mobile/lib/notes/list/selection.dart: selectedChangedBy
mobile/lib/notes/list/notes_destination.dart: isLabel
mobile/lib/notes/list/widgets/selection_app_bar.dart:
  inArchive/onArchive replaced by nullable onArchive and onUnarchive,
  each drawn only when offered
mobile/test/notes/list/notes_list_selection_test.dart:
  the fake admits archived notes to a label view, last, and counts
  them; group "a label view" (8 tests); _overflow taps the menu row
mobile/test/notes/list/open_notes_view_test.dart: 2 archivedCount tests
mobile/test/notes/list/selection_app_bar_test.dart: new API, both offered
mobile/test/** (others): archived: / archivedCount: added, nothing else
core/doc/architecture/application-api.md, mobile/doc/architecture/notes-list.md
```

## Tests

- Every pinning test seen red before the fix; outputs in `40-log.md`.
- Gate at `651ae66`: `cargo fmt --check` clean; clippy clean;
  `cargo test` 1139 passed (baseline 1135); `fvm dart format .` 0
  changed; `fvm flutter analyze` no issues; `fvm flutter test` 1428
  passed (baseline 1417); codegen run twice, nothing moved; collision
  check silent; the doc grep prints nothing.
- Emulator, debug APK of `651ae66` (frames in
  `screenshots/B102-651ae66/`): the `ug` label view draws the three
  archived notes that carry `ug` under `Archive`, below `Others`; an
  archived card selected there is offered `Unarchive` and `Delete`
  only. B095 step 6 on that label view passes: back clears the
  selection, back again shows Notes.
- Phone steps for the maintainer: none. Nothing here depends on the
  physical device; the emulator walk covers both device checks.

## Documentation

- `core/doc/architecture/application-api.md`: the `Label` row, the
  order line, `Counted` in the command table, `archived` in the card
  table, an `archived_count` paragraph beside `pinned_count`, and the
  trap "A label view is not the notes filter narrowed by a label"
  (binds `views.rs`, `messages.rs`, `notes_list_screen.dart`,
  `selection.dart`).
- `mobile/doc/architecture/notes-list.md`: the third section and its
  headings under "Two sections, two index spaces"; the batch bar's
  archive offers in a label view and the undo's ids.
- No ADR revised: `cairn adr for` names ADR-0013, 0015, 0038; none
  speaks to what a label view admits, and ADR-0018 is the wire's
  records.

## Deviations from the plan

- The APK is a debug build (the lead's protocol), not the checklist's
  release build.
- `SelectionAppBar`'s API changed shape (nullable callbacks instead of
  `inArchive`) and `NotesDestination.isLabel` was added; both inside
  the files the plan names or beside them.

## Findings to file

- In a label view, `Archive`/`Unarchive` leave the notes in the view,
  so the selection stays after the batch (only notes leaving a view
  leave the selection). Keep leaves selection mode after a batch
  action; worth checking whether the list should clear it here.
- `doc/toolbox.md` has no row for a debug APK build, which the device
  protocol builds.

## Follow-up

None beyond the findings.
