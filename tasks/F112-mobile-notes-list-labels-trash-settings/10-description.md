# Draw the notes list in `mobile/`, over windows of a core view

# Abstract

`Phase.open` still draws a probe with two buttons. This unit replaces it
with the screen a person actually opens the app to: their notes, laid
out as Keep lays them out, drawn from windows of a projection the core
owns — with a way into the editor, a way to make a note, and a way to
the account.

# Context

Unit 6 of `F100`, narrowed. It was one task covering the list, cards,
the masonry, sections, batch editing, manual ordering, labels, the trash
and settings; sized against `F113` (~4900 lines) and `F111` (~4100), the
reference alone is ~6500 lines of `frontend/` presentation and the port
is not one-for-one. It is now the first of five, and the one that gets
to a working baseline shell:

```yaml
F112  the list: windows, cards, the masonry, sections, the FAB, the
      drawer's shell, the editor from a card, the account from the drawer
F118  acting on notes from the list: selection and the batch bar, the
      sort sheet, the drawer's Archive and Label filters
F119  manual ordering: dragging a card to a new position
F120  the trash screen and the labels screen
F121  the settings screen, and the standing recovery-kit nudge
```

Works against `F110`'s Dart interface and its fakes; does not touch
`api.rs`; reads `frontend/` as the reference for Keep's phone behaviour
without editing it. Runs beside `F115` and `F116`.

The cut has already moved the rules: which notes a view holds, in what
order, where the pinned section ends, and what a card shows are the
core's, answered in windows with changed ranges
(`core/doc/architecture/application-api.md`). What is left here is
drawing, measuring, and the view state around it.

## What is ported, and what changes

```yaml
kept as the shell's, fed by the core:
  notes_list/layout/masonry_layout.dart          253 lines
  notes_list/layout/masonry_grid_delegate.dart   100
  notes_list/layout/note_card_metrics.dart       402
    the packing and the predicted heights stay in Dart. What changes is
    the input: the core's Cards, in the order the projection answers,
    instead of a drift stream of notes. ADR-0031 is superseded as a
    decision and is still the behaviour to match
  preview/note_preview_plan.dart, note_preview_view.dart
    the preview's runs now come from the Card; whatever of these two
    still cuts a body does not survive the move
  widgets/note_card.dart, core/theme/note_palette.dart,
  note_text_styles.dart, checked_items_label.dart
view state, in a ChangeNotifier, holding no rule:
  the view's id, the cards that have arrived, the pinned count the core
  answered, the pending changed range, whether another route is on top.
  Not the filter, not the sort, not the ordering
not in this unit:
  selection, the batch bar, the sort sheet, the colour and label sheets,
  the drawer's Archive and Label filters   F118
  dragging a card                          F119
  the trash and labels screens             F120
  the settings screen                      F121
  search — F021 builds it in the core
  the attachment tiles on a card — F116 fills them; this unit reserves
  the space the Card's attachment plan describes, so the height
  prediction is right before the pictures arrive
  the sync indicator and the copy notice — F115; this unit leaves the
  slot and names it
```

**Settled since this was written:** per-device preferences are split.
`F109`'s `DeviceSettings` carries `note_sort` and nothing else, because
the sort feeds a projection the core owns; theme mode and column count
stay in the shell.

# Goal

A person opens the app to their notes, laid out as Keep lays them out,
with the pinned ones in their own section; they tap a card and the
editor opens on it, press the plus and write a new one, and reach the
account from the drawer. The list stays true while they are away from
it, and nothing in Dart decides which notes it holds or in what order.

# Acceptance Criteria

- The list draws from a core view opened with the sort the device's
  settings carry, and closes that view when the screen goes.
- It redraws from the core's own count and window when a `ViewChanged`
  names a range, and never from a length the shell inferred.
- A view id the core no longer holds (`NoSuchView` after a restart or a
  second `Start`) is recovered from without the person being shown
  anything about it.
- A window answer for a view that was closed or re-opened while it was
  in flight is dropped, not drawn.
- Pinned and Others come from the core's `pinned_count`; the header
  appears if and only if something is pinned.
- The masonry's predicted height equals the laid-out card's exactly,
  across the matrix of arrangements, column widths and text scales that
  `frontend/doc/architecture/notes-list.md` rests on, and the scroll
  extent is the packed height rather than an extrapolation.
- The FAB creates a note through the core and opens the editor on it; a
  card tap opens the editor on that note; the drawer reaches the account
  screen. `main.dart` no longer draws a probe on `Phase.open`.
- Every screen in this unit has a widget test over the hand-written
  fake, and `cd mobile && fvm flutter test` passes with no core library
  present.
- `cd mobile && fvm flutter analyze` clean; `cairn arch check` reports
  nothing under `mobile/`; `mobile/pubspec.yaml` gains no entry.
- `mobile/doc/` describes the list slice and how the list is laid out
  now; nothing under `frontend/` is edited.

# Evidence

- `core/doc/architecture/application-api.md` — the vocabulary, what
  `Start` drops, the card, filters and orders, the projection and how a
  range is computed, and its two traps
- `frontend/doc/architecture/notes-list.md` — what the successor has to
  match, including the two traps at its foot
- `frontend/lib/notes/presentation/notes_list/`, `preview/`;
  `frontend/lib/core/theme/note_palette.dart`
- `ADR-0031` (superseded), `ADR-0033`, `ADR-0015`, `ADR-0007`;
  `ADR-0038` r4 and `P001` r3 for what view state may hold
- `doc/design-notes/2026-09-20-shell-over-the-core-the-cut-and-the-order.md`,
  fork 1 — the three kinds of state
- `F111`'s `50-result.md` — the recovery kit's one-shot, left for
  whoever draws `Phase.open`
