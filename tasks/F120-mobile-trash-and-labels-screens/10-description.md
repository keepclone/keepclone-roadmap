# Give mobile/ the trash screen and the labels screen

# Abstract

`mobile/`'s drawer says `Trash`, `Labels` and `Create new label` are not
built yet, so a trashed note cannot be restored or deleted for good and
a label cannot be made, renamed or removed.

# Context

Unit 6d of `F100`, split from `F112` on 2026-09-21: after `F112`, beside
`F118`, `F115`, `F116` and `F121`. A shell unit — Dart only, in
`mobile/`, against `F110`'s fakes, with no rule state in Dart (`F100`,
"Leading a set of these tasks").

Two screens the drawer pushes:

- **the trash** — a view opened under `ViewFilter.trash()`, drawn with
  the list's own card, metrics and masonry; a line stating the account's
  window from `TrashWindow` and no countdown on any card; restore and
  delete forever on a card; `Empty trash` in the app bar; a tap opening
  `F113`'s editor with `readOnly: true`, which is the only by-hand route
  to a read-only note.
- **the labels screen** — the account's labels from `Labels`, created,
  renamed inline, trashed, restored and purged; `LabelNameEmpty`,
  `LabelNameInUse` and `NoSuchLabel` answered by the core and never
  pre-empted in Dart.

**No new message crosses the bridge.** Every command both screens send
is already typed in `mobile/lib/core/core_notes.dart` and
`core_views.dart`: `trash`, `restore`, `deleteForever`, `trashWindow`,
`labels`, `createLabel`, `renameLabel`, `trashLabel`, `restoreLabel`,
`purgeLabel`, and `ViewFilter.trash()` on `openView`.

The rules stay the core's: what the trash holds and for how long
(`ViewFilter::Trash` admits a note only inside the window, and
`TrashWindow` states it), what a name collides with, what a rename
refuses, which trashed label a create brings back, and that purging a
label is what strips it from every note. **No Dart folds a name,
compares two names or resolves an alias.**

`frontend/lib/notes/presentation/trash/` and `.../labels/` are the
read-only reference for the wording and the shape. What the core does
not answer — how many fork descendants a delete would take with it — is
not ported, exactly as `F118` did not port it.

# Goal

A person restores a note or deletes it for good, empties the trash,
reads a trashed note without editing it, and keeps their labels in
order — with no rule about any of it in Dart.

# Acceptance Criteria

- The trash opens a view under `ViewFilter.trash()` and closes it; it
  states the account's window from `TrashWindow`, puts no countdown on
  any card, and draws one masonry with no `Pinned` header.
- Restore and delete forever act on one card; delete forever and
  `Empty trash` each ask first, and cancelling sends nothing. A note
  deleted elsewhere while its card is drawn (`NoSuchNote`) is a design
  point with a test.
- A trashed card's cell is exactly as tall as the height the packer was
  given, across the arrangements that change a height.
- A card tap opens `F113`'s editor with `readOnly: true` and leaving it
  sends no operation for that note.
- The labels screen creates, renames, trashes, restores and purges
  through the core, re-reading `Labels` after each write; it is reached
  from the drawer's `Labels`, and from `Create new label` with the
  create row focused.
- A name the core refuses is answered with the core's verdict; no
  comparison of names, no trim-and-compare and no alias resolution
  exists in Dart.
- Every refusal has a sentence written in this task, and nothing a
  `Command`, a `Reply` or a `Failure` carries is rendered.
- The drawer's `Trash`, `Labels` and `Create new label` tiles are
  filled, not re-laid out; `Archive`, `Settings` and `Help & feedback`
  stay as they are. No new message crosses the bridge.
- Both screens are widget-tested over `FakeCoreClient`;
  `cd mobile && fvm flutter analyze` is clean and
  `cd mobile && fvm flutter test` is green with no core library present;
  `cairn arch check` names nothing under `mobile/`.

# Evidence

- `F112`'s `30-plan.md` and `50-result.md` — the split, the seams, and
  the machinery both screens reuse
- `F118`'s `30-plan.md` — the shared files, and V1, V5, V6, V10 and V12,
  which this task follows
- `core/doc/architecture/application-api.md` — the trash window, the
  label behaviour matrix, and why a name is never folded twice
- `frontend/lib/notes/presentation/trash/`,
  `frontend/lib/notes/presentation/labels/`,
  `frontend/doc/architecture/trash.md` and `labels.md` — read-only
- `ADR-0013`, `ADR-0018`, `ADR-0038` r4, `P001` r3
