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

---

# After review, at `de8de4a`

The read-only review found seven things. Each one below is what was
wrong, what changed, and the mutation that proves the new test can fail.
Nothing in the plan's boundaries moved: no edit under `mobile/lib/core/`,
`test/support/`, `core/` or `frontend/`.

## The wrap the whole task rests on was held by nothing

`main.dart` wrapping `Phase.open` in `SyncRunning` could be deleted and
the suite stayed green: `SyncPresenceScope.maybeOf` answers null, both
list ports draw nothing, and an app that syncs nothing looks exactly
like one that does. The claim on `mobile/doc/architecture/sync.md` and
in this log — that `test/phase_route_test.dart` holds it there — was
wrong twice over: that file referenced nothing of sync, and its two open
phase tests pass with or without the wrap.

`phase_route_test.dart` now has *the open phase syncs on its own, with
nothing tapped*. It walks the real route to `Phase.open` over a fake
core that says a pass was due a minute ago, and asks that the schedule
was read and one pass sent with nothing tapped. Both documents now name
that test rather than the file.

## The two guards the plan's own Risks table named were untested

Removing either the overlap guard or the generation guard from
`SyncClock` left the suite green — the top two rows of the plan's Risks
table. Both are now driven from tests, which needed a way to hold a
reply open: a small decorator over `FakeCoreClient` in the test file
that answers a chosen command only when the test lets it. It is not a
second fake of the seam — what it changes is *when* the one fake
answers, which is the only way to ask what the clock does while an
action is in flight.

## A pass outside the schedule was a second writer of the outbox

Two of the three passes the app can run did not go through the clock at
all: `_moved(foreground)` awaited `core.syncPass()` of its own, and so
did *Sync now*. So `inactive → resumed` during an armed pass ran two
passes at once, against a page that says "nothing is armed while an
action is in flight … two overlapping passes are two writers of the same
outbox".

`SyncClock.passNow()` is now the one way in. It waits for an action
already in flight rather than joining it, then runs — what was sealed
while it waited is what it was asked to send — and it throws what the
core refused, because the surface that asked has somewhere to say it
where a due pass has not. `SyncPresence` carries it as a port so the
pushed sync screen, which has no clock, reaches the same guard.

**`_moved` has no `mounted` check.** One was written first and then
taken out: the clock is disposed on the way out of the open phase and a
disposed clock runs no pass, so a second guard beside it was one no
mutation could make fail. The rule is stated once, in `SyncClock`.

## The presence outlived its own reads

`notifyListeners()` after an unguarded `await` threw *A SyncPresence was
used after being disposed* out of an unawaited future when the open
phase ended while the mount read was in flight. `SyncPresence` now
carries a disposed flag and every read checks it after its await.

## The copy review answered two different questions the same way

`_readNote` returned null for any failure, so a core that could not
answer rendered "The note this copy was made from is no longer in your
notes" and offered *Keep both* — an acknowledgement that cannot be taken
back, over a question nobody answered. It is now narrowed to the core's
`NoSuchNote` by name; anything else says the core could not answer and
offers nothing.

The copy itself being gone was a dead end: "This copy is no longer here."
and no way out, so the banner came back at every launch. That case now
says what happened and offers the acknowledgement, which is the only
thing left to do with a notice whose copy has gone.

## A set-aside list that could not be read looked settled

`heldRows()` throwing left the section drawing nothing at all, beside an
empty state that is said in full — so a failed read read as "nothing is
set aside". A refusal is now worded in this slice and put where the list
would have been.

## The page drew a lifecycle that does not happen

`sync.md`'s sequence diagram showed `cancel()` before `Lifecycle` for all
three events; `_moved` cancels for `hidden` and `detached` only, because
a pass may be in flight when the app comes back. The diagram now draws
the three separately, with the foreground pass going through the clock.

Two things were added to the same page: the quiet stop that the per-kind
`_fired` memory can produce — a pass that fails without the core moving
`next_pass_at` disarms until a lifecycle event or a `StatusChanged`,
reachable only on a backwards clock step, since the real core stamps
`last_pass_at` before it dispatches — and where `ADR-0032` §6's "used of
its limit over a bar" is not drawn, because no reply carries the bytes
(`F123`).

## Every new claim was proved able to fail

Thirteen tests, twelve mutations. The tree was checked clean of every
one afterwards.

| # | What was broken | Test that went red | Red output |
|---|---|---|---|
| M12 | `main.dart`'s `_open()` returns the list unwrapped | route: *the open phase syncs on its own, with nothing tapped* | `Which: does not contain <Command.schedule()>` |
| M13 | `passNow` runs its pass without waiting for the action in flight | clock: *a pass asked for while one is in flight waits for it* | `Expected: <1>  Actual: <2>` |
| M14 | the generation guard before `afterWorking()` | clock: *a pass in flight when the app goes behind reports nothing and arms nothing* | `Expected: <0>  Actual: <1>  Reason: nothing is listening` |
| M15 | the same guard | clock: *a pass in flight when the account closes reports nothing and arms nothing* | `Expected: <0>  Actual: <1>  Reason: the surfaces went with the account` |
| M16 | the generation guard before `reArm()` | clock: *a clock cancelled while it reports a pass arms nothing after* | `Expected: <0>  Actual: <1>` |
| M17 | `_work` swallows the refusal instead of throwing it last | clock: *what the core refused reaches whoever asked for the pass* | `Actual: completed to <null>  Which: did not throw` |
| M18 | `passNow`'s `if (_stopped) return` | clock: *a disposed clock runs no pass when one is asked for* | `Expected: <0>  Actual: <1>` |
| M18 | the same | running: *an app coming back as the account closes sends no pass* | `Expected: an empty iterable  Actual: (Command.syncPass())` |
| M19 | `readStatus` notifies without checking it was disposed | running: *the open phase ending while a read is in flight says nothing about a surface that has gone* | `A SyncPresence was used after being disposed.` |
| M20 | `_moved` sends a `core.syncPass()` of its own | running: *a pass in flight is not joined by the one coming back to the front* | `Expected: <1>  Actual: <2>  Reason: two overlapping passes are two writers of one outbox` |
| M21 | `_readNote` answers null for every refusal | copy: *a note the core will not answer for is not read as a note that is gone* | `Found 0 widgets with text "The app could not read this copy just now, …"` |
| M22 | the gone copy is a sentence with no way out | copy: *a copy that is gone leaves the notice, and the way to stop it coming back* | `Found 0 widgets with text "This copy is not in your notes any more, …"` |
| M23 | a `heldRows()` that throws returns and draws nothing | screen: *a list the core will not give is said, not left blank* | `Found 0 widgets with text "This device is no longer signed in to the account."` |

Two mutations of the third finding were tried and are recorded because
they say something: deleting `_moved`'s `mounted` check alone left the
suite green (the clock refuses), and so did deleting `passNow`'s
`_stopped` check alone while that `mounted` check was still there. Two
layered guards where only the pair is observable make a guard that
cannot fail, so the widget's was removed and the clock's is the one the
tests drive.

## After the delta review at 3cb564b

A scoped read-only review of the branch tip found one claim nothing
could fail, two more beside it, and two doc lines that were wrong.

**The button's route through the guard was not covered.** Reverting
`_SyncNowButton` from `presence.passNow()` to `presence.core.syncPass()`
left all 701 tests green: every widget fixture built its presence with
`passNow: core.syncPass`, so no assertion could tell the guarded pass
from a second writer sent past it. `_World` now takes a `passNow` of its
own, and the new test hands it one the core's cannot be mistaken for.

**Nothing held that a waiter is released when the clock stops under
it.** `passNow` called while an action is in flight waits on the action's
completer; if that completer were left uncompleted on a stop, the *Sync
now* spinner would turn for the rest of the run. Ninety-three sync tests
were blind to it.

**The sync screen read the status the clock had just reported.**
`_SyncNowButton._syncNow` awaited `presence.readStatus()` after the pass,
which `SyncClock._work` already does through `afterWorking` before it
hands the pass back, refused or not. No test depended on the ordering, so
the read is gone and the reason is on the widget.

**A failure on the account note said "this copy".** The two reads share
one `try`, so a note nobody answered for drew "could not read this copy"
with the copy read fine and sitting in the state beside it. `copy_words`
now has a sentence per read and the screen picks by which one failed.

**Two doc lines.** `mobile/doc/architecture/sync.md` cited `ADR-0032` §6
for "what the account stores, used of its limit over a bar"; §6 is "the
tapped surface is a page", and the storage ask is in the 2026-09-14
revision on a full account. The citation now names the revision.
`mobile/doc/slices/sync/sync.md` described the review as "two outcomes",
which is the comparison's pair and not what the file draws: three states
reach the screen, and the line now says which.

| # | What was broken | Test that went red | Red output |
|---|---|---|---|
| M24 | `_SyncNowButton` calls `presence.core.syncPass()` | screen: *Sync now asks the pass it was handed, and sends none of its own* | `Expected: <1>  Actual: <0>` |
| M25 | `if (!_stopped) done.complete();` in `_work`'s finally | clock: *a pass waiting on one in flight is released when the account closes* | `Expected: true  Actual: <false>  Reason: Sync now would spin on it for the rest of the run` |
| M26 | the unreadable sentence is `couldNotReadTheCopy` whichever read failed | copy: *a note the core will not answer for is not read as a note that is gone* | `Found 0 widgets with text "The app could not read the note this copy…"` |

M25 was run over the whole of `test/sync/`: ninety-five green, and only
the new test red.
