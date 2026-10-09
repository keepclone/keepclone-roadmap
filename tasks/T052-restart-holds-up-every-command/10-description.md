# Measure what a hot restart waits for, and free the core's lock only if a command waits on it

# Abstract

On every hot restart the app reconnects to the core that is still
running, and the Rust side holds the lock every command needs while it
waits for the core to finish the step it is on. This task was filed
on the belief that other commands wait on that lock for a whole sync;
on current main no command reaches the lock during the reconnect, and
a sync no longer keeps the core busy while it waits on the network.
Nobody has measured how long the reconnect waits or whether any command
meets the lock, so this task measures both and changes the code only
if a command does.

# Context

Names used below:

```yaml
start():      the bindings' call a new Dart isolate makes once, in
              main(), through BridgeCoreClient.starting. On a running
              core it re-subscribes: it hands the core the new event
              stream and secure-store closures.
the slot:     the process-wide Mutex<Option<Actor>> (ACTOR) holding the
              handle on the core's thread. start() and dispatch() are
              the only two callers that lock it.
the mailbox:  the core thread's inbox. It serves one envelope at a time,
              in the order they were sent.
a step:       one piece of a sync pass's database work, served as one
              envelope. The network wait between steps holds no
              envelope (F150, F151).
```

What the code does at f3c63e77:

```yaml
core/bindings/flutter/src/actor.rs:194-198
  start() locks the slot (:194) and keeps the guard while
  actor.resubscribe(..) waits (:196), then puts the actor back (:197)
core/bindings/flutter/src/actor.rs:151-163
  resubscribe posts a Resubscribe envelope and blocks on done.recv()
  (:162) until the core thread has served it
core/bindings/flutter/src/actor.rs:383-399
  the loop serves envelopes in order, so the Resubscribe is answered
  after the envelope in flight and every envelope queued before it
core/bindings/flutter/src/actor.rs:213-216
  dispatch() locks the slot only to clone the actor, then awaits
core/bindings/flutter/src/actor.rs:219-224
  actor_slot(): the lock
```

What the reconnect waits for is one step, not a sync. Since F150 and
F151 (c5f3c8a6, 1b725591) a pass answers `Accepted` at once and waits
for the network outside the mailbox. The longest steps measured are in
`core/doc/architecture/application-api.md` ("A command waits behind
one step of a ... pass"): 55-137 ms on a first sync of 1,000 to
10,000 notes on the host, and 390 ms for the step sealing 500 notes
over the bridge. The exceptions are F152's eight account commands
(passphrase, recovery kit, API keys), which still hold the mailbox for
a network round trip.

No command from the new isolate meets the lock. Since B137
(19920815), `BridgeCoreClient` hands the bindings no command before
`start()` has answered
(`mobile/lib/core/bridge_core_client.dart:38-43`,
`mobile/test/core/core_client_test.dart`). A command the old isolate
handed over is a task on frb's runtime from the moment Dart called it, and
reaches the lock long before a hot restart's new `start()` runs. No
other isolate calls the bindings.

Freeing the lock would not make any command answer sooner. A command
that got past the lock would post into the mailbox behind the same
envelope and wait for it there. What the held lock costs is a runtime
worker thread, blocked for the length of the reconnect, per command
that meets it.

`core/doc/architecture/bindings.md:606-613` already says a dispatch
from the previous isolate can block a runtime worker on the lock
(T052). B047 changes what `start()` does on a dead core and edits the
same function; T055 shortens the database work a step does, which is
what the reconnect waits for.

# Goal

Whoever runs the app with hot restart knows how long the reconnect
waits and whether any command waits on the lock. The lock is freed
during the wait if, and only if, a command was measured waiting on it.

# Acceptance Criteria

- How long `start()` holds the slot on a hot restart, and how many
  commands waited on the slot's lock while it did, are measured on a
  device during typing and sync, and the figures are in
  `core/doc/architecture/bindings.md`.
- If a command waited on the lock for one frame (16 ms) or longer:
  `start()` no longer holds the lock while it waits for the
  re-subscribe, no caller can see the slot empty or half-written while
  it waits, and a test fails if the lock is held across the wait.
- If none did: the code is unchanged, and `bindings.md` says why no
  command meets the lock and why freeing it would not answer any
  command sooner.
- The two-call recovery from a dead core and the `NotStarted` answer
  are unchanged (B047 owns them).
- `cd core && cargo clippy --all-targets -- -D warnings` and
  `cargo test` are clean.

# Evidence

- `F110`'s `50-result.md` Follow-up — the mutex is held across the wait
- `core/bindings/flutter/src/actor.rs:151-163`, `:178`, `:189-224`,
  `:383-432` at f3c63e77
- `core/doc/architecture/bindings.md:586-675` — the lane, the shell's
  ordering of `start()`, and the re-subscribe
- `core/doc/architecture/application-api.md` — the longest step of a
  transfer and of a record pass
- `B137` (19920815) — the shell sends nothing before `start()` answers
- `B047` — what `start()` does on a dead core; same function
- `T055`, `F152` — what a step and an account command hold the mailbox
  for
