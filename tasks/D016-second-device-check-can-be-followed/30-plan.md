# Plan — D016

## Open to veto

Defaults this preparation took, under a lead, with no maintainer in the
session. Each holds unless vetoed.

| # | Default | Why | Rejected |
| --- | --- | --- | --- |
| V1 | `second_device` finds the note by title, from a new variable `KEEPCLONE_NOTE_TITLE`, beside `KEEPCLONE_NOTE_ID`. | Works on any build, needs no `run-as` and reads no database. | Only documenting the database route: needs a debug build, works only after the list has drawn the note closed, and reads a JSON shape that is no contract. |
| V2 | Exactly one of the two variables is set. The title must match exactly one live note (the Notes list: not archived, not trashed); none or several stops the run with a sentence. | A wrong note typed into is worse than a stop. | Taking the first match. |
| V3 | The row takes the API key and secret from Account > Devices and keys > "Create a key for a new device". The server address is the host's spelling of the stack, `http://localhost:<port>`, not the dialog's `10.0.2.2` line. | It is the path `doc/recovery.md` names for adding a device. | The recovery-kit reminder: same three lines, but framed as a backup. |
| V4 | "Sync first" means the app's Sync screen (the `Sync status` action) reads "Everything is synced". | It reads the core's own "nothing made here is undelivered", open notes included. | A fixed wait of n seconds. |
| V5 | The row is rewritten in place. `golden_path_check.py` is not extended and is not offered as a substitute. | It drives one device, and its note ends in the trash. | Pointing the row at it. |
| V6 | The landing is read in the app's editor, with the note open while the program runs. | It is the case the measurement proves, and the one a device check needs. | Reading the card on the list. |
| V7 | A device run is required: the emulator, one agent at a time, a stack of the executor's own (`docker compose -p`). | An acceptance criterion asks for the row to be followed as written; reading cannot show that. | Reading only; a phone. |

## Boundaries

- **Change only** `core/bindings/flutter/examples/second_device.rs`
  (behaviour and its doc comment), the `second_device` row of
  `doc/toolbox.md` (lines 866-896 on main) and, if its one-line
  description of the program goes false,
  `core/doc/slices/bindings-flutter/bindings-flutter.md`.
- **Nothing under `mobile/lib/`, `core/crates/` or `backend/`.** The app
  shows no note id, as Keep shows none; this task adds no screen or log
  line for one.
- **The id path stays as it is.** `KEEPCLONE_NOTE_ID` behaves as today,
  and `mobile/tool/measure/support/measure.dart` and
  `core_bridge_test.dart` are not touched.
- **No test that runs the program.** That is T097, which also edits
  this file; leave it room.
- **`golden_path_check.py` and the toolbox's debug-build, emulator and
  "Driving the emulator by hand" rows (D021, D034, D037) are not
  edited.** The new row may name them.
- **Secrets stay in the environment**, never in an argument list
  (the row's existing reason).
- **Never the shared stack on `:8080`**, and never pause or rebuild it.

## Definition of done

Product checks the paths imply (`doc/toolbox.md`):

- `cd core && cargo fmt --check`
- `cd core && cargo clippy --all-targets -- -D warnings`
- `cd core && cargo test`
- `cd core && cargo build --release -p keepclone-flutter --lib --examples`
- `cd mobile && KEEPCLONE_CORE_LIB=../core/target/release/libkeepclone_flutter.so fvm flutter test tool/measure`,
  with `KEEPCLONE_SERVER_URL` naming the executor's own stack
- the rewritten row, followed as written on the emulator

Assumptions about the tree (check before the first edit; a broken one
is a log line):

- `second_device.rs` sends Enrol, Open, OpenNote, Edit, SyncPass, in
  that order, and Open answers only after the bootstrap pull.
- `OpenView { filter: Notes }` and `ViewWindow` on a just-bootstrapped
  account list every live note, each `Card` with its `id` and `title`.
- The only caller of the program is `measure.dart`'s
  `runSecondDevice`, and it passes `KEEPCLONE_NOTE_ID`.
- The app shows no note id on any screen and logs none.
- "Create a key for a new device" shows server, API key and recovery
  code in one dialog, and the code works as `KEEPCLONE_SECRET`.

## Phases

1. **Program.** Add the by-title lookup (V1, V2) after Open and before
   OpenNote. Claims to prove: a unique title opens that note; no match
   and several matches each stop with their own sentence; the id path
   is unchanged; any view the lookup opens is closed. The doc comment
   names both variables.
2. **Row.** Rewrite the by-hand part of the row as numbered steps a
   reader can follow from the app: a stack of one's own and the app
   joined to it (point at the toolbox's emulator row, "The shell on
   the emulator, against the packed release library", rather than copy
   it); a note with a
   unique title; the key dialog (V3); the Sync screen (V4) and why; the
   note open in the editor (V6); the command; what the editor then
   shows. Say that each run joins one more device to the account, as
   the Devices list will show.
3. **Run.** Follow the row exactly as written on the emulator (V7).
   Where the row and the run differ, fix the row and run again. Then
   the product checks above.

## Risks

- **The view is empty right after the bootstrap.** Shows as "no note
  titled …" for a note the app synced. Then the lookup needs a step the
  measurement never took; log it and find what fills the view.
- **The landing does not appear in the open editor** on the app while
  the measurement passes. That is an app finding, not this task's:
  file it per CLAUDE.md, and say in the row what was seen.
- **The guard refuses running the built binary** from an agent's
  worktree. Shows as a refused Bash call; record it as friction and
  report it to the lead rather than working around it.
- **The installed app is older than the stack's wire.** Install this
  branch's app (the debug-build row, D021) unless the installed one is
  shown to be built from the same `mobile/lib` and core.
