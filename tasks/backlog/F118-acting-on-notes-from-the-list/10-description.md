# Act on notes from the list: selection, the batch bar, the sort sheet and the drawer's filters

# Abstract

The list draws notes and cannot act on them: no selection, no batch bar, no sort sheet, and the drawer's Archive and label entries do not swap the view.

# Context

`F112` was split on 2026-09-21: it draws the list over a core view and leaves the drawer's tiles dead. This unit is what acts on notes from there. Ported from `frontend/`'s presentation only — selection mode and its long-press, `SelectionAppBar`, pin, colour, label, archive and trash over a selection, the colour and label sheets, `sort_order_sheet` with `SetNoteSort`, and the drawer's Archive and label entries opening another view. Which notes a view holds and in what order is the core's; a selection is the shell's.

A shell unit: Dart only, in `mobile/`, against `F110`'s fakes, with no
rule state in Dart (`F100`, "Leading a set of these tasks").

# Goal

A person can select notes on the list and pin, colour, label, archive or trash them together, choose the sort, and open the archive or a label from the drawer.

# Acceptance Criteria

- Selection, the batch bar and both sheets are widget-tested over `FakeCoreClient`, with no core library present.
- A batch half-refused by the core is a design point with a test: what was applied stays, what was refused is said, the selection reflects it.
- The sort sheet sends `SetNoteSort` and holds no order of its own; the manual sort becomes selectable, which is the seam `F119` needs.
- The drawer's Archive and label entries close one view and open another, guarded by the view id as `F112`'s list is.
- No new message crosses the bridge; `mobile/lib/core/**`, `mobile/test/support/**` and `pubspec.yaml` are untouched.
- `cd mobile && fvm flutter analyze` is clean and `cd mobile && fvm flutter test`
  is green with no core library present; `cairn arch check` names nothing
  under `mobile/`.

# Evidence

- `F112`'s `30-plan.md`, the split and the seams it leaves
- `frontend/lib`, the presentation being ported, read-only
- `core/doc/architecture/application-api.md`
