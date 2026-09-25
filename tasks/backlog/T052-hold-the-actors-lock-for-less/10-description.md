# Stop a hot restart blocking every command behind one lock

# Abstract

`start()` holds the process-wide actor lock across `resubscribe`'s
wait, and the actor answers that envelope only after the command it is
already running — so a hot restart during a sync pass stalls every
other command for the length of the pass.

# Context

```yaml
core/bindings/flutter/src/actor.rs:139-146
  start: held = actor_slot() at :139, kept alive across
  actor.resubscribe(sink, store)? at :141
core/bindings/flutter/src/actor.rs:160-165
  actor_slot locks the static ACTOR mutex (:123)
core/bindings/flutter/src/actor.rs:96-108
  resubscribe blocks on done.recv()
core/bindings/flutter/src/actor.rs:213-251
  serve drains the mailbox in order, so the reply waits for whatever
  Dispatch is in flight - a whole session.dispatch, a sync pass included
core/bindings/flutter/src/actor.rs:154
  dispatch needs the same lock
```

The wait itself is the actor's design and is fine. What is not is that
the lock is held while waiting: a command issued from another isolate
during the restart blocks on the mutex for as long as the in-flight
command takes, rather than for the resubscribe.

`start()` runs on every hot restart, so this is mostly a development
cost — but the same path is the shell's way back after the core is
stopped, and nothing measures it.

Since `B130` (2026-09-25, `50-result.md`, Findings), the queue in
`BridgeCoreClient` (`mobile/lib/core/bridge_core_client.dart:88-99`)
sends a command only after the previous one has answered. A dead actor
answers every call `Stopped` (its answer channels drop), so the queue
moves on. A hung actor holds every later command in Dart, as the
mailbox did before. The queue does not cover `start()`, so the case
this task is about (a `start()` holding the lock while a dispatch
waits on it) is unchanged. `B137` orders `start()` against the first
command, and whichever of the two is prepared second re-reads the
other.

# Goal

A resubscribe waits on the actor without holding the door shut behind
it.

# Acceptance Criteria

- The lock is released before the wait, and the slot cannot be seen
  half-written by another caller while it is.
- A test drives a `start()` concurrent with a slow `Dispatch` and
  asserts the second command is not blocked for the dispatch's
  duration.
- The two-call recovery and the `NotStarted` answer are unchanged, or
  their change is deliberate and documented in
  `core/doc/architecture/bindings.md`.
- `cd core && cargo clippy --all-targets -- -D warnings` and
  `cargo test` are clean.

# Evidence

- `F110`'s `50-result.md` Follow-up — the mutex is held across the wait
- `core/bindings/flutter/src/actor.rs:96-108`, `:123`, `:139-165`,
  `:213-251`
- `core/doc/architecture/bindings.md` — the actor and its mailbox
- `B047` — the other thing this slot does not do
