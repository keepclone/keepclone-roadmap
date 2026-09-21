# Give mobile/ the trash screen and the labels screen

# Abstract

Mobile/ has no trash screen and no labels screen, so a trashed note cannot be restored or deleted for good and a label cannot be made, renamed or removed.

# Context

Split from `F112` on 2026-09-21. The trash is a view with `ViewFilter.trash`; its banner reads the `TrashWindow` and no card counts down. It passes `readOnly: true` to `F113`'s editor, which is the only by-hand route to a read-only note. The labels screen creates, renames, trashes, restores and purges; `LabelNameInUse` and `LabelNameEmpty` are answered by the core and a name is never folded in Dart.

A shell unit: Dart only, in `mobile/`, against `F110`'s fakes, with no
rule state in Dart (`F100`, "Leading a set of these tasks").

# Goal

A person can restore or delete a trashed note for good, read it without editing it, and keep their labels in order.

# Acceptance Criteria

- The trash screen and the labels screen are widget-tested over `FakeCoreClient`; every refusal has a sentence and nothing generated is rendered.
- A trashed note opens in `F113`'s editor read-only and sends no operation.
- Delete forever asks first; a note deleted elsewhere while its card is drawn (`NoSuchNote`) is a design point with a test.
- A label name the core folds onto an existing one is answered with the core's verdict; no comparison of names exists in Dart.
- The drawer's trash and labels tiles are filled, not re-laid out. No new message crosses the bridge.
- `cd mobile && fvm flutter analyze` is clean and `cd mobile && fvm flutter test`
  is green with no core library present; `cairn arch check` names nothing
  under `mobile/`.

# Evidence

- `F112`'s `30-plan.md`, the split and the seams it leaves
- `frontend/lib`, the presentation being ported, read-only
- `core/doc/architecture/application-api.md`
