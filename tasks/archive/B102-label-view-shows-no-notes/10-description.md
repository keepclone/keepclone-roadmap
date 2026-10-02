# Show a label's archived notes in its view, under an Archive section

# Abstract

On the phone, a label's view showed no notes although a note carried
that label. The maintainer tagged a note, opened the label from the
drawer, and the view was empty. It was seen on build `044e912`
(2026-09-24, B095 step 6). The note was archived, and a label view
leaves archived notes out. The maintainer decided that a label's
view shows them, in an `Archive` section, as Keep does.

# Context

## What was seen

The device check of 2026-09-24 walked a debug build of main at
`044e912` on a Galaxy S23. For `B095` step 6 the maintainer put a label
on a note, opened that label from the drawer, and the view was empty.
Because of that, step 6 could not be checked on a label view (it
passed on Archive and Notes).

## What should happen

A label's view shows every note not in the trash that carries the
label under its own id or under an id that resolves to it
(`ADR-0018`), **archived notes included**, as Keep's label view does.
The maintainer decided this on 2026-09-24, and the shape with it:
three titled sections, as Keep draws them.

```text
Pinned     live notes carrying the label, pinned
Others     live notes carrying the label, not pinned
Archive    archived notes carrying the label, under the two
```

A selection there can take archived notes back out of the archive:
the batch bar offers `Unarchive` for archived cards and `Archive` for
live ones.

The core decides which notes a view holds in `project`
(`core/crates/keepclone-core/src/application.rs`): it resolves the
filter's id and every carried id against one read of the labels, and
`views::carries` keeps a note whose carried id resolves to the same
survivor. The shell opens the view with
`ViewFilter.label(labelId: label.id)` from the drawer's `Labels`
answer (`mobile/lib/notes/list/notes_destination.dart`,
`notes_list_screen.dart` `_show`).

## The cause

Reproduced on emulator-5554 with the debug APK of main 044e912, the
build the maintainer walked, over nine ways of attaching a label
(`40-log.md`, step 1; frames in `screenshots/B102-044e912/`,
`B102-repro-<n>.png`): the view is empty exactly when the labelled
note is archived, whichever came first; every path on a live note
shows the note. The label filter admits only live, unarchived notes
(`views.rs` `admits`), which is the code's design and was the old
client's too (`frontend/`, `notes_list_cubit.dart`): a gap against
Keep, not a regression. B095 step 6 was walked on Archive first, and
the Archive's selection bar offers `Label`, which is how the note
carrying the label was an archived one.

The other candidates preparation read and probed (`B076`'s `#` over an
existing name, `B090`'s strip on pull, a merge as in `B081`, `F142`'s
deferred reads, `OpenNotesView`) keep the note in the view in every
case tried; `30-plan.md` keeps that table.

## What the decision costs

- **A message change.** `Card` gains `archived`, so the batch bar can
  tell an archived card from a live one; without it the bar in a label
  view offers `Archive` on an archived card and writes nothing. Where
  the Archive section starts is the core's answer, as where Pinned
  ends is (`30-plan.md`, D1). The bindings regenerate, so the task
  runs alone in the runs-alone slot.
- **Pin and archive meet.** A note both pinned and archived (possible
  today; `U014` owns pin versus archive) stands in the Archive
  section of a label view, not in Pinned.

## Priority

The lead asks that this task is taken before any other new task: a
label view that shows nothing makes the labels feature look broken,
and it blocks B095 step 6 on a label.

# Goal

A label's view shows every note carrying the label, the archived ones
in an `Archive` section under `Pinned` and `Others`, and a selection
there can archive the live notes and unarchive the archived ones.

# Acceptance Criteria

- An archived note carrying a label is in that label's view, after
  every live note, under an `Archive` heading; a trashed one is not.
  The Notes and Archive views hold what they held.
- The label view draws up to three titled sections, `Pinned`,
  `Others`, `Archive`, and a section with no cards draws no heading
  (`30-plan.md`, D2, open to veto). A pinned archived note stands in
  `Archive`.
- Every card says whether its note is archived (`Card.archived`), in
  every view.
- In a label view the batch bar offers `Unarchive` for a selection of
  archived cards and `Archive` for live ones; a mixed selection offers
  both, each acting on the cards it applies to (D3, open to veto).
  Taking `Unarchive` leaves the notes in the label view, moved to
  `Others`. Notes and Archive offer what they offered.
- A core test pins the admission and the order, and a widget test
  over the fake core pins the sections and the bar; each is seen red
  against the code before the fix.
- `core/doc/architecture/application-api.md`, "Filters and orders",
  states the `Label` row as it now is and carries a `trap:` block: a
  label view is not the notes filter narrowed by a label.
- B095 step 6 is walked on a label view and passes.
- The core and mobile gates in `CLAUDE.md` are clean.

# Evidence

- The device check of 2026-09-24, a debug build of main at `044e912`,
  walked by the maintainer on a Galaxy S23: `B095` step 6 (in Archive
  or a label, long-press a card; back clears the selection, back again
  shows Notes) passed on Archive and Notes; the label view showed no
  notes. `B095`'s result records it
- The maintainer's report of that walk
- `core/crates/keepclone-core/src/application.rs`, `project` and
  `resolve_carried`
- `core/crates/keepclone-core/src/application/views.rs`, `admits` and
  `carries`
- `mobile/lib/notes/list/notes_list_screen.dart`, `_heard`,
  `_readLabels`, `_kept`, `_covered`, `_show`
- The reproduction, 2026-09-24 (`40-log.md`, step 1): emulator-5554,
  debug APK of main 044e912; of nine ways of attaching `ug`, only the
  two that end on an archived note left "Nothing in ug"
- The maintainer's decision of 2026-09-24: archived notes in a
  label's view, in a titled `Archive` section under `Pinned` and
  `Others`
- `F142`, `B076`, `B090`, `B081` (all done)
