# Plan

## Analysis

**What exists.** `SyncStatus` is a single immutable value built by a pure
`SyncStatus.from` (`frontend/lib/sync/domain/sync_status.dart:83-120`) out
of facts read together by `SyncStatusTracker`
(`sync/domain/sync_status_tracker.dart:165-190`). Everything that says
anything about sync reads that one value, and `SyncState` is read in only
four places in `lib/` — `sync_status.dart`, `sync_status_icon.dart`,
`sync_status_text.dart`, `systemic_hold_banner.dart` — plus two test files.
So replacing the enum is a contained change, not a sweep.

**What is missing, and where it already lives.**

| Fact needed | Where it exists today |
| --- | --- |
| pulling / pushing | `SyncEngine.flush` is `_pullAll` then `_pushQueued` (`sync_engine.dart:100-128`); nothing is published |
| whether the pull had anything | `_pullAll` returns `_PulledLog` with `delivered` |
| whether the push had anything | `_pushQueued` reads the outbox; empty is the common case |
| the next attempt's instant | `SyncScheduler` is a fixed `Timer.periodic` (`sync_scheduler.dart:31,150`); the instant is derivable, never exposed |
| when this device last heard from the server | `lastSuccessfulSync`, already on the status |
| how many changes are undelivered | `pendingChanges`, already on the status |
| what a hold costs | `SyncSeverity`, already on the status |

**The engine is per-session, the tracker is not.** The stack is assembled
in `SyncModule` (`sync_module.dart:347-360`) and released when the session
goes; `_tracker` is built once in the constructor (`:76-82`) and outlives
every stack. So activity must be *pushed* from the engine into the tracker
at assembly, not pulled by the tracker from an engine it would have to
re-find.

## Implementation Strategy

**1. Two axes on the model, and `SyncState` deleted.**

```dart
enum SyncActivity { idle, downloading, uploading }
enum SyncHealth   { healthy, blocked, broken }
enum SyncLoudness { calm, warn, alarm }
```

`health` is derived from facts already on the status — `updateRequired`,
quarantine, held rows and `remedy` give broken; `isOffline` and a failed
attempt a retry may fix give blocked. `loudness` is derived from health,
severity and time, and is what the icon colours from:

```
healthy                                    -> calm
blocked, offline under 24 h                -> calm
blocked, over 24 h                         -> warn
blocked, over 7 d                          -> alarm
broken, severity local                     -> warn
broken, severity systemic (or unknown kind)-> alarm
```

Keeping `loudness` in the domain rather than in the icon is what stops the
tooltip, the screen and the glyph from disagreeing. `SyncSeverity` keeps
its current meaning and its ADR references; it is an input here, not a
replacement.

**2. The engine reports its phase, when the phase has work.**

`SyncEngine` takes `void Function(SyncActivity) onActivity`, defaulted to a
no-op so existing tests construct it unchanged. It reports
`downloading` on the first page that actually delivers records, `uploading`
before sending a non-empty batch, and `idle` in a `finally` around `flush`.
An attempt that finds nothing reports nothing, which is what keeps a
five-second idle poll from strobing the icon.

`SyncModule` passes `_tracker.reportActivity` at assembly
(`sync_module.dart:347`).

Rejected: adding progress events to the scheduler's outcome stream.
`SyncOutcome` is documented as "what one flush attempt did"
(`sync_outcome.dart:1-9`) — a terminal fact — and mixing transient progress
into it would make every existing `switch` over that sealed class wrong in
a way the compiler cannot point at.

**3. A latch holds an activity state visible for one second.**

A small `SyncActivityLatch` in `sync/domain/`, with an injected `Duration`
and an injected timer factory, so the floor is testable without waiting.
It sits between `reportActivity` and the published status: a state may be
entered immediately and may not be left before the floor expires. In the
domain rather than the widget, because two surfaces reading the same value
must not latch independently.

**4. The next attempt is an instant, not a countdown.**

`SyncScheduler` records the tick it last fired and exposes
`nextAttemptAt`; the tracker folds it into the status. A `DateTime`, never
a `Duration` — the status is republished on outcomes, so a stored duration
would be stale between them, and the widget that counts down subtracts
from `now` itself at 1 Hz. **Nothing in the app bar rebuilds on that
timer:** the countdown widget lives on the sync screen only.

**5. The screen.**

`RecordsNeedingAttentionScreen` becomes `SyncScreen`
(`sync/presentation/sync_screen.dart`), titled for what it now answers.
Top to bottom: the state sentence; the two impact sentences; the next
attempt with `Sync now`; then the existing held/quarantined `_RecordCard`
list unchanged. The current empty state — "Nothing is held" — stops being
the whole screen and becomes the empty case of its last section, which is
what makes "nothing is waiting to go out, but this device may not be
showing the latest" sayable.

Two new pure functions beside the existing `sentenceFor` in
`sync_status_text.dart`, so they are testable without a widget:

```dart
String outboundImpact(SyncStatus status);          // "3 changes have not been sent"
String? inboundImpact(SyncStatus status, DateTime now);  // null when healthy
```

**6. The ADR.**

`doc/adr/0032-what-the-app-says-about-sync.md`, area `client`. It records
the two axes, the loudness ladder with its two windows, and the reversal of
`F001`'s "syncing now is deliberately absent" with the reason: a checkmark
during an attempt is false information. `doc/adr/00-RULES.md` governs how
it is written and what else must move in the same pass —
`doc/adr/README.md`'s table and `doc/architecture.md`.

## Files to Modify

| File | Why |
| --- | --- |
| `frontend/lib/sync/domain/sync_status.dart` | `SyncActivity`, `SyncHealth`, `SyncLoudness`; `SyncState` removed; `from` takes activity and `nextAttemptAt` |
| `frontend/lib/sync/domain/sync_activity_latch.dart` *(new)* | the one-second floor, with an injected clock and timer |
| `frontend/lib/sync/domain/sync_status_tracker.dart` | `reportActivity`, the latch, and folding both new facts into `_read` |
| `frontend/lib/sync/domain/sync_engine.dart` | `onActivity`, reported only where there is work |
| `frontend/lib/sync/domain/sync_scheduler.dart` | `nextAttemptAt` |
| `frontend/lib/sync/sync_module.dart` | wire the engine's reporter to the tracker; expose `nextAttemptAt` |
| `frontend/lib/sync/presentation/sync_status_icon.dart` | glyph from activity and health, colour from loudness, animation while active, target is `SyncScreen` |
| `frontend/lib/sync/presentation/sync_status_text.dart` | sentences per cell; `outboundImpact`, `inboundImpact` |
| `frontend/lib/sync/presentation/sync_screen.dart` *(renamed from `records_needing_attention_screen.dart`)* | the detail surface |
| `frontend/lib/sync/presentation/systemic_hold_banner.dart` | reads `SyncState` today; reads health instead |
| `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart` | the icon's `onPressed` target |
| `frontend/lib/auth/presentation/account_screen.dart` | its tile points at `SyncScreen` |
| `frontend/test/sync/sync_status_test.dart` | the derivation table, cell by cell |
| `frontend/test/sync/sync_status_tracker_test.dart` | activity in, status out; the latch's floor |
| `frontend/test/sync/sync_status_icon_test.dart` | glyph and colour per cell; no rebuild on a timer |
| `frontend/test/sync/records_needing_attention_screen_test.dart` | renamed with the screen; the new sections |
| `frontend/test/sync/sync_engine_test.dart` | reports on work, silent on an empty poll |
| `frontend/doc/architecture/sync-status.md` | the model it describes is being replaced |
| `doc/adr/0032-what-the-app-says-about-sync.md` *(new)*, `doc/adr/README.md`, `doc/architecture.md` | the decision, its index row, and the pass `00-RULES.md` requires |

## Task Checklist

1. Write ADR-0032 first and get it accepted — the model below is its
   consequence, and `00-RULES.md` says argue before writing down.
2. Add the three enums; derive `health` and `loudness` in `SyncStatus.from`;
   delete `SyncState` and fix the four readers.
3. Table-test every cell of the derivation in `sync_status_test.dart`,
   including both escalation windows at their boundaries.
4. Add `SyncActivityLatch` with its own test: entered at once, not left
   before the floor, a second report during the floor extends nothing.
5. Give `SyncEngine` `onActivity` and report only where there is work;
   test that an empty poll reports nothing.
6. Expose `nextAttemptAt` on the scheduler and fold it into the status.
7. Wire the engine's reporter to the tracker in `SyncModule`.
8. Rework the icon: glyph, colour, animation while active, new target.
9. Rename the screen and build its sections; keep the record cards as they
   are.
10. Write `outboundImpact` and `inboundImpact` and test both with the other
    side empty.
11. Revise `frontend/doc/architecture/sync-status.md` and the doc comment
    on the model.
12. `fvm dart format .`, `fvm flutter analyze`, `fvm flutter test`.

## Boundaries

- **`SyncSeverity` is not redefined.** What a hold costs the account is the
  owning domain's answer (`ADR-0024` §6, `ADR-0028` §6). It becomes an
  input to loudness; its values, its `holdSeverity` contract and its
  registry routing stay exactly as they are.
- **`SyncOutcome` gains no members.** It is what an attempt *did*. Activity
  is a different kind of fact and travels on its own seam.
- **Do not change the five-second interval, the debounce, or the exit push
  timeout.** None of them is what this task is about, and `ADR-0021`
  records why the last one is two seconds.
- **Do not touch the outbox, the gate, quarantine or the record
  handlers.** This task changes what is *said* about sync and nothing about
  what sync does. A diff under `sync/data/` is a sign of drift.
- **The app bar must not rebuild on a timer.** The countdown is on the
  screen; the icon's animation is a `TickerProvider` on a widget that is
  already rebuilding, not a status republished at 1 Hz.
- **Do not drop the record-level list.** `RecordAttention`, `canRetry` and
  the per-record remedies are `F046`'s work and stay reachable; the screen
  grows around them.
- **Do not add a router.** `ADR-0009` stands; the screen is a plain
  `Navigator` push like every other one here.
- **Do not add a dependency** for the animation. Flutter's own
  `AnimatedSwitcher` or an `AnimationController` covers it.

## Definition of done

```sh
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze          # no issues
cd frontend && fvm flutter test             # all green

# the old model is gone, not shadowed
grep -rn "SyncState" lib/                   # returns nothing

# the axes are in the domain, not derived in a widget
grep -n "SyncActivity\|SyncHealth\|SyncLoudness" lib/sync/domain/sync_status.dart

# the decision is written down and indexed
test -f ../doc/adr/0032-what-the-app-says-about-sync.md
grep -n "0032" ../doc/adr/README.md
```

`tool/golden_path_check.py` reads the sync status the app publishes as part
of the golden path, so **check whether its assertions name the icon or the
sentence**, and update it in the same pass if they do — nothing fails when
it goes stale. No local schema column changes, so its SQLite half is
unaffected. Backend suites are out of scope.

## Risks

| Risk | What would show it |
| --- | --- |
| Deleting `SyncState` touches more than the four readers found — a test or a widget matches on it indirectly | `grep -rn "SyncState" lib/ test/` before starting, and the analyzer after |
| The latch makes a fast flush *look* slower than it is, and someone reads the settled state as delayed | it is the point, but it must never delay a *failure*: health changes are not latched, only activity |
| "Downloading" never appears in practice because most pulls deliver nothing, so the state is built and unseen | true and accepted — it earns its place at first sync and on a slow link. Verify on a real first enrolment, not a unit test |
| The two impact sentences contradict each other at a boundary (nothing pending, but a push just failed) | test both with the other side empty, which the checklist names |
| The ADR reopens `F001` and the architecture doc is left describing the old model | step 11 and the `grep` in the done gate; `00-RULES.md` requires the same pass |
