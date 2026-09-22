# Bring the core back in one call after its thread dies

# Abstract

The first `start()` after the actor thread has died answers `Stopped`
and only empties the slot, so a shell has to call `start()` twice to
get a working core — and no test drives that sequence.

# Context

```yaml
core/doc/architecture/bindings.md:478-486
  "Recovering from a dead actor takes two start() calls: the first
  meets a thread that will not answer, returns Stopped and empties the
  slot, and only the second spawns a fresh one" - and both this and the
  NotStarted race are called "true today and untested by design"
core/bindings/flutter/src/actor.rs:139-146
  start empties the slot through held.take() and the early ? return
core/bindings/flutter/src/actor.rs:150-158
  dispatch answers CoreUnavailable::stopped() or not_started()
core/bindings/flutter/src/actor.rs:412-423
  a_panic_on_the_actor_thread_answers_rather_than_hanging drives
  Actor::dispatch directly, never super::start and the static slot
```

A shell that meets a dead core reasonably calls `start()`, is refused,
and shows the refusal — which is what `mobile/lib/main.dart` does. The
second call that would actually fix it is knowledge living only in a
paragraph of the bindings page.

Untested by design was the right call for `F110`, whose gate was the
seam itself. It is not a state to leave standing: nothing fails if the
recovery changes shape.

# Goal

A shell that meets a dead core recovers by doing the obvious thing
once, and the path is covered.

# Acceptance Criteria

- One `start()` on a dead actor either spawns a fresh one or answers
  something that says what to do next; the two-call sequence is not the
  contract.
- A test drives the module-level `start`/`dispatch` over the static
  slot with a dead actor, and asserts the recovery.
- `core/doc/architecture/bindings.md` says what is true afterwards.
- `cd core && cargo test` is clean, and
  `cd mobile && fvm flutter test` still passes with no core library.

# Evidence

- `F110`'s `50-result.md` Follow-up — no seam-level restart, the
  dead-actor path untested
- `core/doc/architecture/bindings.md:478-486`
- `core/bindings/flutter/src/actor.rs:139-158`, `:412-423`
- `B048` — what a phone actually shows when this happens
