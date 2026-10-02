# Result — B102

## Commit

Committed on `fix/B102-label-view-shows-no-notes` as `468176d`, on
`d04fe2b`:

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
  six pinning tests (admission and order under all seven sorts, the
  counts per view, the pinned archived note beside a live one and
  alone, a pin not leading inside Archive under the title sort,
  Card.archived per view);
  existing Counted literals and the card field list gain the field
core/crates/keepclone-core/fixtures/golden-path.json: archived, archivedCount
bindings (generated, both halves): frb_generated.rs, frb_generated.dart,
  messages.dart, messages.freezed.dart
mobile/lib/notes/list/open_notes_view.dart:
  keeps where Archive starts in the core's whole count (count less
  archivedCount), reset with pinnedCount; archivedCount clamps that
  start between the pinned end and the held list's end, so a list
  held short of the count draws no Archive rather than a wrong one
mobile/lib/notes/list/notes_list_screen.dart:
  _NotesScrollView draws three slices, each its own MasonrySection
  and ValueKey, headings per D2 (no empty Others between Pinned and
  Archive; Notes heads Others exactly as on main); the selection bar
  gets onArchive /
  onUnarchive from _changedBy; _archiveSelection takes the ids and the
  value, and its undo reverses only what applied
mobile/lib/notes/list/selection.dart: selectedChangedBy
mobile/lib/notes/list/notes_destination.dart: isLabel
mobile/lib/notes/list/widgets/selection_app_bar.dart:
  inArchive/onArchive replaced by nullable onArchive and onUnarchive,
  each drawn only when offered
mobile/test/notes/list/notes_list_selection_test.dart:
  the fake admits archived notes to a label view, last, and counts
  them; group "a label view" (10 tests); _overflow taps the menu row
mobile/test/notes/list/open_notes_view_test.dart:
  3 archivedCount tests, one over a list held short of the count
mobile/test/notes/list/selection_app_bar_test.dart: new API, both offered
mobile/test/** (others): archived: / archivedCount: added, nothing else
core/doc/architecture/application-api.md, mobile/doc/architecture/notes-list.md
```

## Tests

- Every pinning test seen red, either against the code before its fix
  or under the mutation it pins; outputs in `40-log.md`.
- Gate at `468176d`: `cargo fmt --check` clean; clippy clean;
  `cargo test` 1141 passed (baseline 1135); `fvm dart format .` 0
  changed; `fvm flutter analyze` no issues; `fvm flutter test` 1447
  passed (the baseline was 1417, before the rebase added F127's
  tests); codegen run twice, nothing moved; collision check silent;
  the doc grep prints nothing.
- Emulator, debug APK of `651ae66`, the round-1 build (frames in
  `screenshots/B102-651ae66/`): the `ug` label view draws the three
  archived notes that carry `ug` under `Archive`, below `Others`; an
  archived card selected there is offered `Unarchive` and `Delete`
  only. B095 step 6 on that label view passes: back clears the
  selection, back again shows Notes. Round 2's changes (the `Others`
  heading rule, the short-list clamp) are pinned by tests; the
  emulator walked main at 26eabe0 on 2026-09-25, see Device check.
- Phone steps for the maintainer: none. Nothing here depends on the
  physical device; the emulator walk covers both device checks.

## Documentation

- `core/doc/architecture/application-api.md`: the `Label` row, the
  order line, `Counted` in the command table, `archived` in the card
  table, an `archived_count` paragraph beside `pinned_count`, and the
  trap "A label view is not the notes filter narrowed by a label"
  (binds `views.rs`, `messages.rs`, `notes_list_screen.dart`,
  `selection.dart`).
- `mobile/doc/architecture/notes-list.md`: the trap heading is now "A
  section per masonry, an index space per section", with the third
  section, the heading rule, and why Archive's start is kept as a
  position; the batch bar's archive offers in a label view and the
  undo's ids.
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
- (reviewer) Notes on main already draws an empty `Others` heading
  under `Pinned` when every note is pinned. This task kept that as it
  is.
- (reviewer) Pinning an archived card in a label view writes the pin
  with no visible change: the card stays in `Archive` (D4). That is
  U014's question, pin versus archive.

## Follow-up

None beyond the findings.

## Device check

```yaml
date:    2026-09-25
by:      the lead's agent
build:   a debug build of main at 26eabe0, APK sha256
         461aac5d51116b3d16fdd98ba1a854e723551fb84fd4b0cfcb24a382c685bcdd
device:  emulator-5554
frames:  {keepclone}/screenshots/26eabe0
```

- **The `ug` label view: PASS.** The archived notes that carry `ug`
  stand under `Archive`, below `Others`.
  Frame: `B102-label-view-archive-section.png`.
- **An archived card selected there: PASS.** Offered `Unarchive` and
  `Delete` only. Frame: `B102-archived-selected-overflow.png`.
- **B095 step 6 on the label view: PASS.** Back cleared the selection,
  and back again went to Notes. Frames: `B102-back-clears-selection.png`,
  `B102-back-goes-to-notes.png`.
