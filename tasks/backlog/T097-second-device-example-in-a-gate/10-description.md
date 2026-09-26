# Run the second device's example where a gate sees it break

# Abstract

`core/bindings/flutter/examples/second_device.rs` is device B of the
bridge measurement (`mobile/tool/measure`). It enrols, opens a note,
types and runs a pass over the same `Session` and commands the shell
uses. It is compiled by every `cargo clippy --all-targets`, but it is
run only by the measurement, against a live backend. So a change in
what a command answers breaks it, and every gate stays green. `F151`
hit exactly this: `SyncPass` now answers `Accepted` and ends in an
event, and B still expected a `PassFinished` reply. The measurement
stopped at B's first pass. It needed a fix commit of its own,
`80266138`.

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
core/bindings/flutter/examples/second_device.rs (F151):
  1-20     device B, driven by the environment (server URL, API key,
           secret, note id, text, database)
  40-73    enrol_and_type: Enrol, Open, OpenNote, Edit, then synced()
doc/toolbox.md (84607642):
  724-746  the row that builds it (cargo build --release -p
           keepclone-flutter --examples) and runs it by hand
  700-722  tool/measure, its only caller
```

**Building it in a gate would not have caught this.** `cargo clippy
--all-targets` already compiles examples. The break was in behaviour,
not in types: the reply changed shape from one variant to another, and
the example matched on it at run time through `expect("PassFinished",
..)`. What the gate lacks is a run.

## Shapes (for preparation)

```yaml
test_over_the_steps:
  move enrol_and_type's steps into a function the example calls with a
  real Http, and a test in keepclone-flutter calls with the core's fake
  server; cargo test then runs B's whole script. It needs the fake
  server reachable from the bindings crate's tests (it lives in the
  core's test support)
shared_drive_helper:
  the example's synced() is a copy of how the actor drives a pass; a
  helper on Session (or in the core's test support) that runs a pass to
  its PassFinished, used by the example and by the core's own tests,
  means a message change breaks a tested function. It covers the pass,
  not the rest of B's script
live_sync_row:
  run the example in the core's live_sync tests. Still by hand and
  against a stack, so it only moves the problem
```

## Neighbours

- `D016` (say how to run the second device by hand): the same example,
  the by-hand side. It is independent of this task.

# Goal

A change to the command vocabulary or its replies that breaks device
B's script fails `cd core && cargo test`, not only the measurement.

# Acceptance Criteria

- With `80266138`'s `synced()` reverted to the pre-F151 `send(..,
  Command::SyncPass)` and `expect("PassFinished", ..)`, `cd core &&
  cargo test` fails (shown in the result).
- The example still runs as the toolbox row says, against a live
  backend, unchanged for its caller.
- `doc/toolbox.md`'s row for the example says which gate now covers
  it.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `F151`'s `50-result.md`, "Findings to file", `second_device_example`
- `git show 80266138`
- `core/bindings/flutter/examples/second_device.rs:1-73` (F151's
  branch), `doc/toolbox.md:700-746` (84607642)
- Depends on `F151`: the fixed example lands with it
