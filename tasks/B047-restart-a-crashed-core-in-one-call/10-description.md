# Restart a crashed core with one call, not two

# Abstract

When the core's background thread has died, the bindings' first call to
start it again only clears away the dead thread and answers that the
core is stopped; a working core takes a second call. A shell that meets
a dead core calls `start()` once and shows that refusal, and the second
call is written down only in the bindings page. No test drives this
recovery, so nothing fails if it changes.

# Context

Names used below:

```yaml
the actor:   the thread that owns the core's session, and the handle
             (Actor) that posts into its mailbox
a dead actor: one whose thread panicked; it dropped its mailbox, so
             every post to it fails and every command answers Stopped
the slot:    the process-wide Mutex<Option<Actor>> (ACTOR in actor.rs)
start():     the bindings' call that fills the slot, or re-subscribes
             the live actor to a new event stream and secure store
dispatch():  the bindings' call that sends one command through the slot
```

What the code does at 6f0ea8a6:

```yaml
core/bindings/flutter/src/actor.rs:189-202
  start() takes the actor out of the slot (:195) and re-subscribes it;
  on a dead actor resubscribe answers Stopped and the early `?`
  returns with the slot empty (:196). Only the next start() reaches
  Actor::spawn (:200)
core/bindings/flutter/src/actor.rs:151-172
  resubscribe moves the sink and the store into the envelope it posts;
  a failed post drops them with the envelope
core/bindings/flutter/src/actor.rs:209-217
  dispatch answers NotStarted on an empty slot
core/bindings/flutter/src/actor.rs:1159-1177, :1185-1229
  the panic test drives Actor directly, never the slot; the tests that
  go through the static slot all need it empty
core/bindings/flutter/src/api.rs:138-143
  CoreUnavailable "says the actor is not there - which a shell answers
  by calling start again": one call, which today does not suffice
core/doc/architecture/bindings.md:728-733
  "Recovering from a dead actor takes two start() calls", "untested
  by design", and the reason: respawning in the failing call "would
  hide a defect behind a silently new session"
```

**Where a shell meets it.** The Flutter shell calls `start()` once per
Dart isolate, in `main()` (`BridgeCoreClient.starting`). The start
screen's Try again sends `Command::Start` through `dispatch()`, not
`start()`. So on a phone a dead actor meets `start()` only on a hot
restart, which a release build does not have. This task changes no
shell. Whether the app should start a stopped core again on its own is
`B218`'s ground (mobile, no milestone); a single `start()` that works
is what such a restart would rely on.

Since `B130`, `BridgeCoreClient` sends a command only after the
previous one has answered. A dead actor answers every call `Stopped`,
so the queue moves on. `B137` orders `start()` before the first
command.

`T052` (done, 6f0ea8a6, outcome 2A: docs only) measured that no
command meets the slot's lock while `start()` re-subscribes, in 62 hot
restarts, and kept the lock held. It left the slot's test seam to this
task.

Decided (defaults under a lead, open to veto in `30-plan.md`):

- One `start()` over a dead actor starts a fresh core in the same
  call, over the database path that call gives.
- Tests drive the slot's code over a slot they own; `ACTOR` stays one
  instance of that code.

# Goal

A shell that meets a dead core recovers by calling `start()` once, and
the path is covered by tests.

# Acceptance Criteria

- One `start()` over a slot holding a dead actor answers `Ok`, and a
  command dispatched through that slot afterwards is served by a fresh
  core whose events reach the sink that `start()` handed over.
- A `start()` over a live actor still re-subscribes it and opens no
  second session.
- A fresh start over a dead actor that the database refuses answers
  that refusal and leaves the slot empty.
- Tests drive the same `start` and `dispatch` code the bindings call,
  over a slot the test owns, with a dead actor in it. No test leaves
  the process's slot filled.
- `core/doc/architecture/bindings.md` says what is true afterwards and
  no longer calls the path untested.
- `cd core && cargo fmt --check`,
  `cargo clippy --all-targets -- -D warnings` and `cargo test` are
  clean.

# Evidence

- `F110`'s `50-result.md` Follow-up — no seam-level restart, the
  dead-actor path untested
- `T052`'s `50-result.md` — the lock stays held; the seam is this
  task's
- `core/doc/architecture/bindings.md:728-733`
- `core/bindings/flutter/src/actor.rs:151-217`, `:1159-1229`
- `core/bindings/flutter/src/api.rs:138-143`
