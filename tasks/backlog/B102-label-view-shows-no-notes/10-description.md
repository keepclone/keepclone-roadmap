# Show the notes a label carries in its view, which comes up empty

# Abstract

On the phone, a label's view showed no notes although a note carried
that label. The maintainer tagged a note, opened the label from the
drawer, and the view was empty. It was seen on build `044e912`
(2026-09-24, B095 step 6). The cause is not known yet.

# Context

## What was seen

The device check of 2026-09-24 walked a debug build of main at
`044e912` on a Galaxy S23. For `B095` step 6 the maintainer put a label
on a note, opened that label from the drawer, and the view was empty.
Because of that, step 6 could not be checked on a label view (it
passed on Archive and Notes). How the label was put on the note (the
label sheet, a chip, or a typed `#name`) is not recorded. The first
step is to reproduce it and write down the steps that do.

## What should happen

A label's view shows every live, unarchived note that carries the
label under its own id or under an id that resolves to it
(`ADR-0018`). The core decides this in `project`
(`core/crates/keepclone-core/src/application.rs`): it resolves the
filter's id and every carried id against one read of the labels, and
`views::carries` keeps a note whose carried id resolves to the same
survivor. The shell opens the view with
`ViewFilter.label(labelId: label.id)` from the drawer's `Labels`
answer (`mobile/lib/notes/list/notes_destination.dart`,
`notes_list_screen.dart` `_show`).

## Where it may come from

These are candidates, not findings. Several label changes landed on
2026-09-23 and 2026-09-24:

- `F142` (`LabelsChanged`): the list reads the labels again on the
  event, and `_kept` may replace the destination. The list's
  `_covered` counter holds the event back while a route is on top.
  A view left paused, or replaced without reopening, would draw
  nothing.
- `B076`: a `#` create that names an existing label ends on that
  label. If the note ends up carrying an id that is not the one the
  drawer lists, or one that resolves to nothing, the filter drops it.
- `B090`: the strip on pull takes off an id added at the same time
  as its purge. A strip that takes off a live label would empty the
  view.
- `B081` (ready, not landed): the drawer omits merged ids. If the
  view filters on an id that is not the survivor, nothing matches.
- The filter itself: label id against alias, or `admits` leaving out
  an archived note (the label view shows only unarchived notes).

## Priority

The lead asks that this task is taken before any other new task: a
label view that shows nothing makes the labels feature look broken,
and it blocks B095 step 6 on a label.

# Goal

A note that carries a label shows in that label's view, and a test
pins the path that broke.

# Acceptance Criteria

- The fault is reproduced on the emulator against main, and the steps
  are written down in the log.
- The cause is named, and the task says whether it is in the core, the
  shell, or both.
- The fix makes the note show in the label's view.
- A test pins the cause (a core test in
  `keepclone-core/tests/`, a widget test over the fake core, or
  both), and it is seen red against the code before the fix.
- If the cause is one of the tasks named above, its doc page says what
  was wrong (a `trap:` block where a reader would otherwise write the
  same code again).
- B095 step 6 is walked on a label view and passes.
- The core and mobile gates in `CLAUDE.md` are clean.

# Evidence

- The device check of 2026-09-24 on build `044e912`:
  `{keepclone}/screenshots/phone-checks-044e912.md`,
  B095 step 6, and the maintainer's report
- `core/crates/keepclone-core/src/application.rs`, `project` and
  `resolve_carried`
- `core/crates/keepclone-core/src/application/views.rs`, `admits` and
  `carries`
- `mobile/lib/notes/list/notes_list_screen.dart`, `_heard`,
  `_readLabels`, `_kept`, `_covered`, `_show`
- `F142`, `B076`, `B090` (archive), `B081` (ready)
