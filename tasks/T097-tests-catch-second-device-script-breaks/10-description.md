# Let the core's tests catch a break in the second-device script

# Abstract

The bridge measurement drives a second device with an example program
that enrols, types into a note and syncs, using the same commands as the
app. Every lint run compiles it, but only the measurement runs it,
against a live server, so a change in what a command answers breaks it
while every check stays green. F151 did exactly that: the sync command's
answer changed, and only a measurement run found it.

# Context

Found in `F151`'s execution (its `50-result.md`, "Findings to file",
`second_device_example`).

```yaml
80266138 fix(sync): let the measurement's second device wait for its
  pass. "Device B sent SyncPass and wanted PassFinished for a reply;
  the pass now answers Accepted and ends in an event, so the bridge
  measurement stopped at B's first pass"; +40 lines: synced() drives
  the pass as the actor does (take_call / arrived until the
  PassFinished naming it)
core/bindings/flutter/examples/second_device.rs (D016, 675bb40e):
  1-29     device B, driven by the environment (server URL, API key,
           secret, note id or note title, text, database)
  50-74    enrol_and_type: Enrol, Open, then the note's id as given or
           found by its title (titled and the view reads it calls,
           122-204), then type_into
  77-98    type_into: OpenNote, Edit, then synced() (210-229)
doc/toolbox.md (D016, 675bb40e):
  900-978  the row that builds it (cargo build --release -p
           keepclone-flutter --lib --examples) and runs it by hand
  857-898  tool/measure, its only automated caller
```

**Building it in a gate would not have caught this.** `cargo clippy
--all-targets` already compiles examples. The break was in behaviour,
not in types: the reply changed shape from one variant to another, and
the example matched on it at run time through `expect("PassFinished",
..)`. What the gate lacks is a run.

Decided (preparation, open to veto in `30-plan.md`):

```yaml
shape: >-
  test_over_the_steps. The script's steps (enrol, open, find the note,
  type, sync) move into a file beside the example's main, generic over
  the HTTP and clock ports; the example runs them over the real client,
  and a test in the binding crate runs the same file over the engine's
  fake server. cargo test then runs B's whole script.
rejected:
  shared_drive_helper: >-
    covers the pass only, not the view reads and edits the script also
    reads, and adds a Session method no shell needs
  live_sync_row: >-
    still needs a running backend, so cargo test would still not run it
what_the_test_claims: >-
  the script reaches its end with the pass completed, and the text it
  typed then reaches another device of the account: the landing the
  measurement waits for
note_named: by id (the measurement's way) and by title (the by-hand way)
unchanged: >-
  the command vocabulary, the Flutter binding's API and its generated
  Dart, mobile/tool/measure, and the example's name, environment and
  output
```

## Neighbours

- `D016` (say how to run the second device by hand): the same example,
  the by-hand side. It is independent of this task.

# Goal

A change to the command vocabulary or its replies that breaks device
B's script fails `cd core && cargo test`, not only the measurement.

# Acceptance Criteria

- A change to a reply device B's script reads fails `cd core && cargo
  test`. F151's case is the example: with `synced()` back in its
  pre-`80266138` form (`SyncPass` sent, `PassFinished` wanted for a
  reply), the suite fails (shown in the result).
- The script runs in that suite both ways a note is named: by id and by
  title.
- The example keeps its name, its environment variables and what it
  prints, so `mobile/tool/measure` and the toolbox's by-hand steps run it
  unchanged.
- `doc/toolbox.md`'s row for the example says which gate now runs its
  script.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `F151`'s `50-result.md`, "Findings to file", `second_device_example`
- `git show 80266138`
- `core/bindings/flutter/examples/second_device.rs:1-98` and
  `doc/toolbox.md:857-978` (D016, 675bb40e)
- Depends on `F151`: the fixed example lands with it
