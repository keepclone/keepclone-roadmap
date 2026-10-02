# Stop the app missing its status and notices when it reconnects to the core

# Abstract

The app starts the core and then asks it for the current status and
every notice not yet acknowledged (such as a copy to review), but
nothing makes the core handle the two in that order. When the app
reconnects to a core that is still running (a hot restart, or Android
recreating the screen over a live process), the answer can go to the
listener being replaced, so the app shows no status until the next
change and no notice until the next start. On a cold start the same race
can refuse the request as "not started", and the app shows that refusal
instead of its first screen.

# Context

## The path, at 26eabe0

```yaml
core/bindings/flutter/src/frb_generated.rs:
  546-552 wire__crate__api__start_impl: wrap_normal, a pool job
  270-276 wire__crate__api__dispatch_impl: wrap_normal, a pool job
core/bindings/flutter/src/actor.rs:
  123     static ACTOR: Mutex<Option<Actor>>
  134-147 start: locks the slot; an actor there re-subscribes (the
          previous sink is dropped), none spawns one
  150-158 dispatch: locks the slot, clones the actor, posts
mobile/lib/core/bridge_core_client.dart:
  34-48   starting: bindings.start(...) answers a Stream, so there is
          no reply to wait on before the first send
  88-99   send: the queue starts from a completed future, so the first
          command goes to the pool at once
mobile/lib/core/core_account.dart:16 startSession sends Command.start
mobile/lib/main.dart:113-121 PhaseRoute listens, then startSession,
          then phase()
core/doc/architecture/bindings.md:512-515
  "It does not order start()" - the gap is documented, not closed
```

Frb puts both jobs on the pool in the order they were called
(`bindings.md`, layer 1), but a worker releases the queue before it
runs its job (layer 2). The job that locks `ACTOR` first is therefore
a race.

## What is lost, and when

- **A re-subscribe.** Examples are a Dart hot restart, and an activity
  recreated over a process whose actor still runs (on Android 11 and
  below, back at the root finishes the activity and keeps the process;
  `bindings.md`, "A command waiting behind another lives as long as the
  isolate"). If `Command.start` wins, the status and every
  unacknowledged notice go to the old sink. The phase is not lost,
  because `PhaseRoute` reads it with its own command after the start.
  The shell then shows no status until the next change, and no
  notice (a copy review) until the next `Command.start`.
- **A cold start.** If `Command.start` wins, it finds the slot empty
  and answers `CoreUnavailable { NotStarted }` (`bindings.md:548-551`,
  "true today and untested by design"). `PhaseRoute` then shows the
  refusal instead of a phase. How often this happens has not been
  observed. `start()` holds the lock across the database open, so
  `start()` usually wins.

The race predates `B130`. Before `B130`, every dispatch raced as well.

## Shapes

- **(d) from `B130`: a one-worker frb handler in the binding.** It
  keeps every call in send order, `start()` included. It also keeps a
  queued command alive as long as the process, not only the isolate,
  which `B130`'s result lists as the cost of its own choice (c). The
  price: a hand-written handler, a `threadpool` dependency, and
  `frb_generated.rs` regenerated.
- **Make `start()` answerable.** Return a future that the queue in
  `BridgeCoreClient` starts from, for example a first event on the
  stream that the client waits for. This changes the binding's
  contract and the `Stream`-shaped error (`bindings.md`, "`start()`
  answers a `Stream`").
- **Announce on subscribe.** Have the re-subscribe itself re-raise
  the status and the notices. This is a second source of the same
  announcement.

## Since B169: option (d) no longer orders start() against dispatch

Added 2026-09-26; the preparer re-reads the premise above, which was
read at 26eabe0. `B169` made `dispatch` a `pub async fn`, so frb
generates it as `wrap_async` and runs it on its tokio runtime, while
`start` is still a `wrap_normal` job on the thread pool. The two no
longer share a pool, and "both are separate jobs on frb's worker
pool" in the path above is out of date.

```yaml
at 0607bb0f:
  core/bindings/flutter/src/frb_generated.rs:276 dispatch: wrap_async
  core/bindings/flutter/src/frb_generated.rs:552 start: wrap_normal
  core/bindings/flutter/src/actor.rs:189-202 start (sync, holds the
    slot across resubscribe); :209-217 async dispatch (the guard
    dropped before the await)
  core/doc/architecture/bindings.md:578-581 "A handler inside the
    binding that spawned every dispatch on one thread in order would
    keep the order and the process lifetime both; a one-worker thread
    pool would not, since dispatch is not a pool job."
  core/doc/architecture/bindings.md:599-602 "It does not order
    start()": a pool job, outside the queue and apart from the runtime
    dispatch runs on
```

So shape (d) as written, a one-worker pool, orders nothing between
`start()` and `Command.start` any more: the two run on different
executors. What would still order them is a handler that runs `start`
and every `dispatch` through one ordered executor (the page's "spawned
every dispatch on one thread in order"), which is a different and
larger change than (d)'s price above, or one of the other two shapes.
The abstract's closing sentence ("A one-worker frb handler ... would
close it") is kept as what was believed at filing, and no longer
holds.

## Neighbours

- `T052`: `start()` holds the `ACTOR` lock across the re-subscribe's
  wait. A single worker changes where that wait is felt. Whoever
  prepares the second of the two re-reads it.
- `B047`: a dead actor takes two `start()` calls to recover. It is the
  same slot, and the same test harness would drive both.
- `B130`: the queue this leaves unordered, and option (d).

# Goal

`Command.start` is served after the `start()` sent before it, on a
cold start and on a re-subscribe. The status and the notices it
announces reach the sink that the current shell listens on.

# Acceptance Criteria

- A shape is chosen with the maintainer, and `bindings.md` says what is
  ordered afterwards. The "It does not order `start()`" paragraph
  becomes true the other way or is removed.
- A binding test drives `start()` and a dispatch posted right after it,
  on a live actor, and asserts that the dispatch's events reach the new
  sink. It fails at 26eabe0 if the race can be forced; if it cannot,
  the log says so.
- On a cold start, a dispatch posted right after `start()` is served,
  not answered `NotStarted`. A test covers it, or the page says why the
  answer stays.
- The core gate and the mobile gate are clean. The bindings are
  regenerated if the handler changes.

# Evidence

- Found in `B130`'s review (2026-09-25; `50-result.md`, Findings:
  "`start()` is not ordered against the first `dispatch`", and the
  plan's option table, "Failure mode" row).
- `core/bindings/flutter/src/frb_generated.rs:270-276, 546-552`
- `core/bindings/flutter/src/actor.rs:123-165`
- `mobile/lib/core/bridge_core_client.dart:34-48, 88-99`
- `mobile/lib/main.dart:113-121`
- `core/doc/architecture/bindings.md:453-551`
- `T052`, `B047`: the same slot
