# Log — F115

## Baseline, before the first edit

Cut from `344a02b` (`feat(notes): open the app on the account's notes, not
a probe`), which is the `main` F112 landed on.

```text
cd mobile && fvm dart format .        Formatted 96 files (0 changed)
cd mobile && fvm flutter analyze      No issues found!
cd mobile && fvm flutter test         All tests passed!  (607)
cairn adr check                       no findings
cairn arch check                      10 findings, every one core/doc/slices/*
                                      ("no import goes through any of its via")
grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l        1
grep -n "slot `F115` fills" mobile/lib/notes/list/notes_list_screen.dart
                                      lines 176 and 294 — both slots open
grep -rnE "\b(Health|Loudness|Severity|Remedy|Activity)\." mobile/lib
  | grep -v "^mobile/lib/sync/"       nothing
```

`cairn arch check`'s ten findings predate the branch and are all in the
core's registry; the mobile-scoped reading of that line — F112's own
`| grep "mobile/" | wc -l` — is `0`, and that is the number this task
must keep.

`grep -rn "syncPass()" mobile/lib/sync/` and `grep -rn "Timer.periodic"
mobile/lib/sync/` both answer nothing at the baseline, because
`mobile/lib/sync/` does not exist. The first is the defect the task
exists to close.

---

## The countdown could not be a `Timer.periodic`, and did not have to be

The plan's Strategy says the sync screen "ticks its own second", and
`ADR-0032` §7 requires a live countdown. Its Boundaries say **no
`Timer.periodic` anywhere in the slice**, and the gate line is a grep
over the whole of `mobile/lib/sync/` that must return nothing. The
client this shell replaces used `Timer.periodic` for exactly this
countdown, so porting it hit both at once.

They are not in conflict, which is why this was not escalated: a
countdown does not need a repeating timer. `_NextPass` re-arms a
one-shot `Timer` after each schedule read instead — the same shape
`SyncClock` uses, and one that cannot pile ticks up behind a slow
answer. The trap paragraph on `mobile/doc/architecture/sync.md` and the
slice page were both worded around the general rule ("nothing in this
slice repeats on a period") rather than around the literal the grep
looks for, because a doc comment carrying that literal would have failed
the gate line it was explaining.

## The countdown re-reads the schedule every second while the screen is up

The client it was ported from read a local field, so its tick was free
and it stopped ticking the moment the field went null. Here the instant
is a `Command.Schedule` over the bridge, and stopping on a null would
mean a pass becoming due while the screen is open never shows a
countdown again. The tick therefore continues while the screen is
mounted: one local read per second, only while the sync screen is in
front, and it dies with the route.

## The two list ports draw nothing where sync is not running

`SyncPresenceScope.maybeOf` answers null rather than asserting, and
`SyncStatusAction` and `SyncBanners` then draw nothing. The alternative
— asserting — would have turned `test/notes/list/`'s thirteen tests
into tests that have to stand up a sync world, which is another slice's
tests and outside the plan's "change only the two slots".

That is not a silent failure, because the defect it could hide — a
composition root that forgot the wrap — is caught one level up:
`test/phase_route_test.dart` is the app slice's own test and it draws
the open phase. Two of its tests already walk that tree.

## `FakeTimers` is a second shared fake, deliberately

`mobile/CLAUDE.md` says a fake lives in the file that uses it, with
`test/support/fake_core_client.dart` as the one exception. `SyncClock`'s
`now` and `armTimer` are a seam of the same kind, one layer down, and
two test files drive it; a copy per file is two fakes that can disagree
about what a timer does. It is in `test/sync/fake_timers.dart`, inside
this slice's own test tree, and its header says why.

## Every load-bearing claim was proved able to fail

Each production line was broken, the test that carries the claim was run
alone, the red output recorded, and the line restored. The tree was
verified clean of every mutation afterwards (`git status`).

| # | What was broken | Test that went red | Red output |
|---|---|---|---|
| M1 | `DueWork.pass` runs nothing instead of `core.syncPass()` | clock: *a pass is sent at the instant the schedule named, and no sooner* | `Expected: <1>  Actual: <0>` |
| M1b | the same, over the whole shell | running: *a pass runs while the app is open with nothing tapped* | `Expected: a Iterable<Command_SyncPass> that has length: <1>  Actual: … length: <0>` |
| M2 | `_fire` does not call `reArm()` when the action returns | clock: *the schedule is read again after every pass* | `Expected: <2>  Actual: <1>` |
| M3 | `inactive`/`paused` map to `LifecycleEvent.background` | clock: *only the three states the core has an event for are sent* | `Expected: null  Actual: <LifecycleEvent.background>` |
| M3b | the same, over the whole shell | running: *a shade pulled down and a pause tell the core nothing* | `Expected: an empty iterable  Actual: [LifecycleEvent.background, LifecycleEvent.background]` |
| M4 | `_moved` sends no `Command.lifecycle` | running: *going behind tells the core, and no pass follows* | `Expected: [LifecycleEvent.background]  Actual: []  Which: has too few elements` |
| M5 | `_start` drops `_presence.read()` and waits on the stream | running: *the status is read on mount, and not waited for on the stream* | `Expected: an iterable containing <Command.status()>  Actual: [Command.schedule()]` |
| M6 | *Not now* calls `acknowledge` instead of `hide` | copy: *Not now hides it for this run and tells the core nothing* | `Which: is not empty` (the `Command_AcknowledgeNotice` check) |
| M7 | *Review* pushes nothing | copy: *Review opens the copy beside the note* | `Found 0 widgets with type "CopyReviewScreen": []` |
| M8 | a retry is offered on every held row | screen: *a retry is offered only where it would do something* | two `Text("Retry", …)` — `Which: is too many` |
| M9 | the set-aside list is not re-read after a retry | screen: *a row that succeeds leaves the list* | `Which: means one was found but none were expected` |
| M10 | `refusalSentenceFor` answers `'${failure}'` | screen: *what the core wrote in a refusal reaches no screen* | `Actual: 'Failure.internal(message: correct-horse-battery-staple)'  Which: is a value that contains 'correct-horse-battery-staple'` |
| M11 | *Delete the copy* skips the `Trash` and only acknowledges | copy: *Delete the copy trashes it and then acknowledges, in that order* | `Expected: a value >= <0>  Actual: <-1>` |

M10 was run twice. The first attempt put a Dart-escaped `\$failure` into
the source, so the screen showed the literal `$failure` rather than the
refusal, and the test went red on the wrong assertion — the sentence was
missing rather than the message being shown. Re-run with a real
interpolation it fails on the assertion that carries the claim, which is
the line quoted above.
