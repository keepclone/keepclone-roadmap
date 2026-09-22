# Act on notes from the list: selection, the batch bar, the sort sheet and the drawer's filters

# Abstract

The list draws notes and cannot act on them: no selection, no batch bar, no sort sheet, and the drawer's Archive and label entries do not swap the view.

# Context

`F112` was split on 2026-09-21: it draws the list over a core view and
leaves the drawer's tiles dead. This unit is what acts on notes from
there. Ported from `frontend/`'s presentation only — selection mode and
its long-press, `SelectionAppBar`, pin, colour, label, archive and trash
over a selection, the colour and label sheets, `sort_order_sheet` with
`SetNoteSort`, and the drawer's Archive and label entries opening another
view. Which notes a view holds and in what order is the core's; a
selection is the shell's.

A shell unit: Dart only, in `mobile/`, against `F110`'s fakes, with no
rule state in Dart (`F100`, "Leading a set of these tasks").

## Three facts about the core that shape this unit

Read out of `core/crates/keepclone-core/src/application/` on 2026-09-22.
None of them is a gap this unit fills:

- **There is no command over a set of note ids.** Every list write names
  one note — `SetPinned`, `SetArchived`, `SetColour`, `AddLabel`,
  `RemoveLabel`, `Trash` — and answers `Done` or `Refused`, whole-command.
  A batch is therefore *n* commands the shell sends, and a batch that is
  half-refused is an outcome the shell composes rather than a reply it
  receives. That is why this unit needs no new message.
- **A view's sort and filter are fixed when the view is opened.**
  `SetNoteSort` writes this device's `meta` row and re-sorts no open view;
  `OpenView(sort, filter)` is the only place either is chosen. Choosing a
  sort, or a destination in the drawer, therefore closes one view and
  opens another — the lifecycle `F112` already built, under a second set
  of arguments.
- **One write reprojects every open view**, so *n* commands raise up to
  *n* `ViewChanged`. `OpenNotesView` already unions the ranges that arrive
  while it is paused and drains once, which is what a batch runs inside.

# Goal

A person can select notes on the list and pin, colour, label, archive or trash them together, choose the sort, and open the archive or a label from the drawer.

# Acceptance Criteria

- Long-press enters selection mode and the app bar becomes the batch bar,
  counting what is selected; a tap toggles a note while selecting; the
  close control and the system back both leave it; the plus is not
  offered while selecting.
- Each batch action sends **one command per selected note**, with the view
  paused for the run, and the list re-reads the view once when the run
  ends rather than once per note.
- Pin over a mixed selection pins everything unless everything is already
  pinned, in which case it unpins; the selection's own cards answer which,
  and `pinned_count` still sections the list.
- A batch the core half-refuses is a design point with a test: what was
  applied stays, one sentence says how many could not be done, and the
  selection is left holding exactly the notes that were refused.
- The colour sheet and the label sheet act over the whole selection; the
  label sheet says which labels the selection has all of, some of or none
  of, and no label name is compared or folded in Dart.
- The sort sheet sends `SetNoteSort` and holds no order of its own; the
  view is re-opened under the chosen sort; the manual sort is selectable,
  which is the seam `F119` needs.
- The drawer's Archive and label entries close one view and open another,
  guarded by the view id as `F112`'s list is; the app bar says which view
  is open, and the archive's batch bar offers unarchive rather than
  archive.
- Every bar, sheet and screen in this unit has a widget test over
  `FakeCoreClient`, with no core library present, and nothing a `Command`,
  a `Reply` or a `Failure` carries is rendered.
- No new message crosses the bridge; `mobile/lib/core/**`,
  `mobile/test/support/**`, `core/**`, `frontend/**` and
  `mobile/pubspec.yaml` are untouched.
- `cd mobile && fvm flutter analyze` is clean and `cd mobile && fvm flutter test`
  is green with no core library present; `cairn arch check` names nothing
  under `mobile/`.

# Evidence

- `F112`'s `30-plan.md` and `50-result.md` — the split, the seams it
  leaves, and the three follow-ups it names for this unit
- `mobile/doc/architecture/notes-list.md` — the view's lifecycle, the
  pause, and what `Card.pinned` may and may not be read for
- `core/doc/architecture/application-api.md` — the command set, what a
  reprojection costs, and where the note sort lives
- `frontend/lib`, the presentation being ported, read-only
