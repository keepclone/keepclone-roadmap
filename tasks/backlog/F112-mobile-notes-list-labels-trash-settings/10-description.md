# Re-plumb the notes list, labels, trash and settings in mobile/

# Abstract

The screens a person spends most of their time outside the editor on —
the list, its cards, the drawer, labels, the trash and settings — exist
only over drift and a Dart domain that is being deleted.

# Context

Unit 6 of `F100`. Works against `F110`'s Dart interface and its fakes;
does not touch `api.rs`, and reads `frontend/` as the reference for Keep's
phone behaviour without editing it. Runs beside `F111`, `F113`, `F115`
and `F116`.

The cut has already moved the rules: which notes a view holds, in what
order, and what a card shows are `F107`'s, answered in windows with
changed ranges. What is left here is drawing, and the view state around
it.

## What is ported, and what changes

```yaml
kept as the shell's, fed by the core:
  notes_list/layout/masonry_layout.dart          253 lines
  notes_list/layout/masonry_grid_delegate.dart   100
  notes_list/layout/note_card_metrics.dart       402
    the packing and the predicted heights stay in Dart. What changes is
    the input: a window of the core's Cards, in the order the projection
    answers, instead of a drift stream of notes. ADR-0031 is superseded
    as a decision and is still the behaviour to match
  notes_list/layout/note_reorder_drag.dart       a drag is view state
  preview/note_preview_plan.dart, note_preview_view.dart
    the preview's runs now come from the Card; whatever of these two
    still cuts a body does not survive the move
view state, in a cubit, holding no rule:
  selection mode and the selected set, the open sheet, scroll, a drag in
  flight, the window that has arrived, the view's id. Not the filter,
  not the sort, not the label view — those are view parameters the core
  holds (notes_list_cubit.dart loses them)
screens ported:
  notes_list_screen.dart, widgets/{app_drawer, note_card,
  selection_app_bar, settling_card, sort_order_sheet}
  trash/{trash_screen, trash_cubit, trash_state,
  widgets/{trash_banner, trash_confirmations, trashed_note_card}}
  labels/labels_screen.dart
  settings/presentation/{settings_screen, settings_cubit, settings_state,
  widgets/choice_sheet}
  core/theme/{app_theme.dart, note_palette.dart}      carried over
  checked_items_label.dart, note_text_styles.dart
not in scope:
  search — notes_search_bar.dart draws a screen that searches nothing
  today, and F021 builds search in the core
  the attachment tiles on a card — F116 fills them; this unit reserves
  the space the Card's attachment plan describes, so the height
  prediction is right before the pictures arrive
```

## Open questions

- **How much of the masonry survives.** `F100` leaves it open whether the
  packing over windows of a projection is kept or replaced by a simpler
  grid. The packing needs heights before layout, and heights need the
  Card's preview runs and attachment plan; if `F107`'s Card carries them,
  keeping it is the smaller change. Decide it against `F107`'s shipped
  Card, not against the proposal.
- What a window of a projection does to the scroll physics: `masonry_
  layout.dart` packs what it has, and the core answers ranges. Whether
  the shell asks ahead, and by how much, is unmeasured.
- Whether the drawer's label list is a view like any other or a
  command's answer.

**Settled since this was written:** per-device preferences are split,
not a single question. `F109`'s `DeviceSettings` carries `note_sort` and
nothing else, because the sort feeds a projection the core owns; theme
mode and column count stay in the shell, because they draw nothing the
core knows about.

# Goal

A person opens the app to their notes laid out as Keep lays them out,
sorts and filters them, selects several, pins, colours, labels and
trashes them, walks the drawer into a label and into the trash, restores
and deletes forever, and changes their settings — with no rule about any
of it in Dart.

# Acceptance Criteria

- The list draws from windows of a core view, in the order the core
  answers, and redraws only the range a `ViewChanged` event names.
- The masonry's predicted heights come from the Card, and the one test
  the approach rests on (`frontend/doc/architecture/notes-list.md`) has a
  successor in `mobile/` that passes.
- Selection, sheets, scroll and drags live in a cubit; no cubit holds a
  filter, a sort, a label view or an ordering rule (reviewed, not
  grepped).
- Pin, colour, label, archive, trash, restore, delete forever and a rank
  move all go through the core's commands and redraw from its events.
- The trash screen shows what is left of the retention window from the
  core's answer, not from a date computed in Dart.
- Labels and settings screens work through `F109`'s typed commands.
- Every screen has a widget test over the hand-written fake, and the
  suite passes with no core library present.
- `cd mobile && fvm flutter analyze` clean, `fvm flutter test` green,
  `cairn arch check` clean; `mobile/pubspec.yaml` gains no `drift`, no
  `http` and no `cryptography`.
- `mobile/doc/` describes the notes slice and how the list is laid out
  now; nothing under `frontend/` is edited.

# Evidence

- `frontend/doc/architecture/notes-list.md`, `trash.md`, `labels.md`,
  `typography.md` — what the successor has to match
- `frontend/lib/notes/presentation/notes_list/`, `trash/`, `labels/`,
  `preview/`; `frontend/lib/settings/presentation/`;
  `frontend/lib/core/theme/`
- `ADR-0031` (superseded), `ADR-0033`, `ADR-0017`, `ADR-0015`,
  `ADR-0007`; `ADR-0038` r4 and `P001` r3 for what a cubit may hold
- `doc/design-notes/2026-09-20-shell-over-the-core-the-cut-and-the-order.md`,
  fork 1 — the three kinds of state
