# Result: B047

## Commit

Committed under the lead's permission, on
`fix/B047-restart-a-crashed-core-in-one-call` in the slot `agent3`,
base b47e736e, tip b5758e1d:

```text
fix(core): start a core whose thread died again with one call

start() over a dead thread only emptied the slot and answered
Stopped; a working core took a second start(), which no shell makes,
and no test drove the path. start() now checks the thread's inbox
before it re-subscribes and, when it is closed, spawns a fresh core
over this call's path, sink and store. The slot's code runs over a
slot passed in, so tests put a dead thread in a slot of their own
and leave the process's slot empty.

Closes B047
```

Steps the lead's brief took over: the commit (made here, with
permission), the status changes (`roady task start` and `roady task
review` not run), and committing this directory in the store.

## Summary

- `start()` over a slot whose thread died (its inbox closed) now spawns
  a fresh core in the same call, over the path, sink and store that
  call gives. A live thread is re-subscribed as before.
- The slot's code moved into `start_in` and `dispatch_in`, which take
  the slot as an argument. `start` and `dispatch` call them with the
  process's slot `ACTOR`, so `api.rs` is unchanged. `ACTOR` is now a
  plain `static Mutex` (`Mutex::new` is `const`); `OnceLock` went.
- Three tests drive `start_in` and `dispatch_in` over a slot they own.
- `bindings.md` says one `start()` recovers, names the window that
  still answers `Stopped` (plan row 3), and names the tests.

## Acceptance Criteria

| Criterion | Evidence | Shows |
| --- | --- | --- |
| One `start()` over a dead actor answers `Ok`; a command dispatched through the slot afterwards is served by a fresh core whose events reach this `start()`'s sink | `one_start_over_a_dead_actor_starts_a_core_that_serves_its_sink` passes. With the base's `start` logic put back over the same seam (the `is_alive` guard removed), it fails: `called Result::unwrap() on an Err value: CoreUnavailable { kind: Stopped, message: "the core stopped" }` | pass |
| A `start()` over a live actor still re-subscribes and opens no second session | `a_start_over_a_live_actor_keeps_its_session_and_opens_nothing` passes: `Ok`, the new sink gets the phase change, no file at the path given. With an always-respawn `start` it fails: `a re-subscribe opened a database at /tmp/keepclone-actor-…-10.sqlite`. The existing re-subscribe tests also pass | pass |
| A fresh start over a dead actor that the database refuses answers that refusal and leaves the slot empty | `a_fresh_start_the_database_refuses_answers_that_and_leaves_no_actor` passes: `JournalModeRefused`, then `NotStarted`. With the base's logic it fails: `left: Stopped, right: JournalModeRefused` | pass |
| Tests drive the same `start`/`dispatch` code over a slot the test owns, with a dead actor in it; no test leaves the process's slot filled | The three tests call `start_in`/`dispatch_in`, the bodies `start`/`dispatch` run with `ACTOR`. Each slot is a local `Mutex`. The only tests on `ACTOR` are the existing ones that never fill it (`a_command_before_the_first_start_is_core_unavailable` and `refusal_of_start`'s three callers, all refused starts); all pass, and the first would fail if any test left `ACTOR` filled | pass |
| `bindings.md` says what is true afterwards and no longer calls the path untested | The paragraph at the end of "`start()` is idempotent…" is rewritten; "untested by design" and "two `start()` calls" are gone (grep for both over `core/`, `doc/`, `mobile/doc` finds nothing). The `database_path` sentence above it now says only a starting call reads the path | pass |
| `cargo fmt --check`, `clippy -D warnings`, `cargo test` clean | below | pass |

The two failing variants were temporary edits of the `match` guard in
`start_in`, run with `cargo test -p keepclone-flutter --lib actor`
and reverted before the commit.

## Changes

```yaml
core/bindings/flutter/src/actor.rs:
  Actor::is_alive: false once the thread's inbox is closed
  ACTOR: a const-initialised static Mutex; its doc says a dead thread
    stays there until the next start replaces it
  start / dispatch: call start_in / dispatch_in over ACTOR; start's doc
    says what a call over a dead thread does, and the window
  start_in: re-subscribes a live actor, spawns otherwise; holds the
    guard for the whole call (boundary)
  dispatch_in: clones the actor out, drops the guard before the await
    (boundary)
  tests: three new tests, the helpers a_slot_holding_a_dead_actor and
    dispatched_through (a dispatch bounded by A_WHILE), and
    Database::unopened (a path with no file yet), which Database::bound
    now builds on
core/doc/architecture/bindings.md:
  the dead-actor paragraph (was :728-733) and the database_path
  sentence (:657)
```

## Tests

```yaml
cargo fmt --check: clean
cargo clippy --all-targets -- -D warnings: clean
cargo test --no-fail-fast: 1793 passed, 0 failed, 59 ignored, over
  101 test binaries; keepclone-flutter's lib 19 (16 at the base + 3)
actor tests, final tree: 5 runs of `cargo test -p keepclone-flutter
  --lib actor`, 19 passed each
```

The full suite ran on the tree before the last two edits, which were a
doc-comment rewording and a `rustfmt` line break in a test helper; fmt,
clippy and the five actor runs ran on the final tree. The new tests use
no random ids (paths come from the process id and a counter), so the
20-run rule does not apply; they do wait on a thread's panic, hence
the five runs. A dead actor prints "the shell's store fell over" to
stderr; that is the panic the tests cause, not a failure.

No mobile check, no regeneration, no device step: no Dart and no
`api.rs` change (plan).

## Documentation

- Updated: `core/doc/architecture/bindings.md`, as above; the doc
  comments on `ACTOR`, `start`, `start_in`, `dispatch_in`.
- Left alone: `api.rs` (boundary). Its `CoreUnavailable` doc ("which a
  shell answers by calling `start` again") is now true as it stands.

## Follow-up

- `api.rs`'s doc on `start` (lines 31-38) still says the core is
  started "if this is the first call" and that `database_path` "is
  read by the first call only". Since this change, a call over a dead
  thread starts a core and reads the path too. The doc is copied into
  the generated Dart, so fixing it needs a regeneration; it fits the
  next task that regenerates the bindings (U015 or F154). Same file:
  `NotStarted`'s doc ("No `start` has been made in this process") was
  already loose before this task, since a refused start also leaves
  `NotStarted`.

## Noticed

- The window of plan row 3 (the thread dies after the re-subscribe was
  posted) stays untested; the bindings page says so.
