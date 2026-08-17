# Execution prompt — F039

Make the app attempt a push as it leaves the foreground, so an edit written
just before closing does not wait for the next launch.

Read `10-description.md` first, then `30-plan.md`. Everything below is
settled; none of it is yours to re-open.

## What to build

`SyncModule` gains the "on the way out" behaviour and `app.dart` wires it:

1. `SyncModule` takes the `SnapshotQueue` and exposes one method — flush the
   queue, then `syncNow()`, awaited under a fixed timeout.
2. `app.dart` passes that method to `OnLeavingForeground` in place of
   `snapshotQueue.flushAll`.

Nothing else changes. `OnLeavingForeground`, `SyncScheduler` and
`SyncEngine` are untouched.

## Settled decisions

- **Full flush, not a push-only path.** Use `SyncScheduler.syncNow()`, which
  runs `SyncEngine.flush()` — bootstrap, pull, push, purges. Do not add a
  push-only entry point; that is a second way past the in-flight guard and
  it inverts the engine's load-bearing pull-then-push ordering.
- **The timeout is 2 seconds**, a named constant, constructor-injectable so
  a test can shorten it. It bounds the *awaited* desktop path; on the
  visibility path the caller does not wait anyway.
- **The policy lives in `SyncModule`**, not in a widget state in `app.dart`
  (`ADR-0022`). The point is that it is testable with fakes and no widget
  tree.
- **The queue is flushed first, always** — including when sync is suspended.
  Durability does not depend on there being a session.
- **Web is out of scope.** A hidden tab gets `hidden` like everything else;
  a closing tab is `U006`'s question.

## Constraints

- The callback must be safe to run more than once for one exit
  (`hidden` then `didRequestAppExit`). `flushAll` already is, and `syncNow`
  joins a flush in flight rather than starting a second.
- It must never throw at the platform. A timeout is a normal outcome, not an
  error; an unreachable server is already `SyncUnreachable`.
- It must never answer `AppExitResponse.cancel`. Do not touch that.
- Do not `await` the push on the visibility path from inside `SyncModule` in
  a way that changes `OnLeavingForeground` — the widget decides who waits.

## Definition of done

- `fvm flutter analyze` clean.
- `fvm flutter test` green, with the new coverage listed in the plan's
  checklist. Report failures with their output.
- `ADR-0021` and `frontend/doc/architecture.md` describe what now exists —
  the architecture doc currently states that only the durable half of the
  exit pair is built and that `F039` is not.
- `40-log.md` written as you go; `50-result.md` at the end, first section a
  Conventional Commit proposal closing F039.
