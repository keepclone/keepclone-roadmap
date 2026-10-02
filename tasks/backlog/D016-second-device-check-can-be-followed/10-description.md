# Make the by-hand second-device check possible to follow

# Abstract

The toolbox's by-hand recipe for opening a note on a second device needs
the note's id, which the app never shows, and does not say to sync the
first device first, without which the server has nothing for the second
device to open. A maintainer following it cannot finish the run, though
the automated test shows the same sequence works.

# Context

```yaml
core/bindings/flutter/examples/second_device.rs:19,36-67
  enrols, Command::Open, then Command::OpenNote { note_id } straight
  from KEEPCLONE_NOTE_ID; no view is opened
mobile/tool/measure/core_bridge_test.dart:81,99,104
  the automated caller gets it right: it creates the note in process,
  calls syncPass() and only then runs the second device
doc/toolbox.md:670-687
  the by-hand row: no sync step, and no way to get an id from a title
```

The app never shows a raw note id, so a maintainer following the row
has no path from "the note I just typed" to a value for the
environment variable. And without a pass on the first device there is
nothing on the server for the second one to open.

The automated test proves the sequence works; the documented by-hand
run does not describe it.

# Goal

Somebody following the row can reproduce a cross-device landing without
reading the source.

# Acceptance Criteria

- The row says to sync the first device before running the second, and
  why.
- The example can find a note by its title, or the row says exactly how
  to obtain an id by hand.
- The row is checked by running it as written, against a live stack.
- `doc/toolbox.md` carries whatever flag the example gains.

# Evidence

- `F112`'s review — `second_device` needs a `SyncPass` before it opens
  a view, and a by-title lookup for by-hand runs
- `core/bindings/flutter/examples/second_device.rs:19`, `:36-67`
- `mobile/tool/measure/core_bridge_test.dart:81`, `:99-104`
- `doc/toolbox.md:670-687`
