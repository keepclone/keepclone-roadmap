# Make a stuck widget test fail instead of hang

# Abstract

A widget test that deadlocks prints nothing for ten minutes

# Context

Three traps in the widget-test setup cost real time during F006, and every
one of them will be walked into again, because nothing in the suite says
they are there.

**A widget test runs on a fake clock**, and that has consequences nobody
meets until they do:

1. `await service.watchSomething().first` **deadlocks**. Drift delivers a
   watched query's first result on a real timer; only `pump` turns the fake
   clock; only the test body calls `pump` — and the body is what is blocked
   on the await. Awaiting a *future* is fine, because those complete on
   microtasks, which the fake clock drains itself.
2. **The deadlock is silent.** The binding's default per-test timeout is ten
   minutes, so the runner prints no name, no error and no stack; it looks
   exactly like a slow test until somebody gives up and kills it.
3. **A screen still on screen at the end of a test settles too late.** Its
   `dispose` runs in the binding's own cleanup, after the test body has
   closed the database and disposed the modules — so an editor's close does
   nothing, silently. And a `pageBack()` does not help in a test that has
   put the app into `hidden`: the transition never finishes there.

# Goal

Make the failure mode of a stuck widget test *legible*, and make the correct
way to read state the easy one.

# Acceptance Criteria

- A widget test that deadlocks fails within a minute, naming itself.
- There is a supported way to read a watched query from a widget test, and
  it is documented where the next person will look.
- The teardown ordering trap is documented, with the helper that avoids it.
- The whole suite still passes under the new timeout.

# Evidence

- `doc/roadmap/tasks/F006-discard-an-empty-new-note/40-log.md` — all three,
  as they were hit.
- `AutomatedTestWidgetsFlutterBinding.defaultTestTimeout` is ten minutes and
  is a settable field (`flutter_test/lib/src/binding.dart:1319`).
- Verified by probe: `tester.runAsync(() => stream.first)` delivers where
  `await stream.first` does not; a `pageBack()` after
  `handleAppLifecycleStateChanged(hidden)` leaves the route mounted.
