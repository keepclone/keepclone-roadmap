# Execution Log

## 2026-08-07 — agent — started

Read `00-meta.yml`, `10-description.md`, `20-prompt.md`, `30-plan.md`,
`schema.yml`, `instructions.md`, ADR-0016, ADR-0021, ADR-0022,
`frontend/doc/architecture.md`, `doc/architecture.md`, and the code the task
names: `sync/data/snapshot_queue.dart`, `app.dart`, `main.dart`,
`sync/data/sync_repository.dart`, `sync/data/record_snapshots_table.dart`.

Dependency `U002` is `done`, so nothing blocks execution.

## 2026-08-07 — agent — the plan's second half does not work as written

The plan says: "at startup, queue any note whose `updatedAt` is newer than
its newest queue row".

`record_snapshots` is an **outbox** — `SyncRepository.forgetDelivered`
deletes a row the moment the server acks it (`U002` settled exactly this).
So in the steady state of an online device *no note has a queue row at all*,
and "newer than its newest queue row" is true for every note in the
database. Taken literally the reconciliation would re-queue the entire
account on every launch, depositing a duplicate retained version per note
per start (ADR-0016 keeps every version of a note, so nothing would ever
collapse them).

The comparison also cannot be repaired by adding a "last captured"
timestamp per record without a second problem: a note that arrived from a
*pull* has no capture of its own, and re-queueing it would push a sibling's
record straight back — the thing `SyncRepository` is explicitly built not to
do.

## 2026-08-07 — agent — what is implemented instead

Same goal, different mechanism: **write the schedule down, not the result.**

`SnapshotQueue` buffers a scheduled record in memory (`_pending`) until the
debounce window closes. A new `scheduled_snapshots` table mirrors that
buffer durably: a row is inserted when a record is first scheduled and
deleted in the same transaction that writes its queue row. Whatever is left
in the table at the next launch is precisely what a process that ended never
got to take, so `SnapshotQueue.resumeScheduled()` takes those snapshots and
nothing else.

Why this is better than the timestamp comparison:

- **No false positives.** It names the lost records rather than inferring
  them, so a pulled note, a delivered note and an untouched note are all
  silently correct.
- **Every kind, not only notes.** The kind is known at schedule time and is
  stored, so a lost labels/settings/devices record is recovered too.
- **No new rule about clocks.** Nothing compares two timestamps written by
  different code paths.

Residual window, accepted and documented: a repository awaits its
materialized write and *then* calls `scheduleNote`, which issues the
`scheduled_snapshots` insert without awaiting it. A process killed between
those two writes still loses the edit. Closing it would mean threading the
queue into every repository's transaction; the window is sub-millisecond and
the next edit to that note recovers it.

## 2026-08-07 — agent — the new table does not get a migration

First written with `schemaVersion` 1 → 2 and a `MigrationStrategy`, then
reverted. `U002` settled this exact question three days ago and is `done`:
`app_database.dart` documents that there is no install worth migrating, the
shape change goes into version 1, and the mitigation for a local dev
database is deleting it. Adding a migration here would reverse a decision
taken two tasks ago on nothing but my preference.

What makes it safe rather than merely consistent: `main.dart` awaits
`resumeScheduled()` before `runApp`, so a stale local database fails at
launch with `no such table: scheduled_snapshots` rather than degrading
quietly. `50-result.md` says to delete it.

`10-description.md`'s Goal and Acceptance Criteria were rewritten to state
the intent (a version lost to a process kill is recovered at the next start)
rather than the broken mechanism. `30-plan.md` was replaced with the real
plan. Per `instructions.md` that scope edit caps `ai_confidence` at 3, which
is also this task's cap for having had no user interaction.

## 2026-08-07 — agent — where the lifecycle observer lives

The prompt says "register a `WidgetsBindingObserver` in `_SignedInApp`".
ADR-0022 (binding on new work) says `app.dart` wires and does not implement,
and its "Why" section is specifically about lifecycle-ish logic that had
grown on a widget state in `app.dart`.

Both are satisfied by putting the observer boilerplate in a reusable
`core/lifecycle/on_leaving_foreground.dart` widget and having `app.dart`
wire one line: `OnLeavingForeground(onLeaving: snapshotQueue.flushAll, …)`.
It sits inside `App` rather than around it in `main.dart` deliberately —
`F039` adds the exit push to the same callback, and `_syncModule` is only
reachable from there.

Startup recovery is called from `main.dart`, before `runApp`: "startup"
means the process starting, and `main.dart` already does that kind of work
(`authService.restore()`).

## 2026-08-07 — agent — implementation and validation

Implemented, then ran `fvm dart format .`, `fvm flutter analyze` and
`fvm flutter test`. Results are in `50-result.md`.

## 2026-08-07 — agent — three corrections from review

The user raised three, all of them right.

**1. Recovery must not be on the startup path.** `await
snapshotQueue.resumeScheduled()` before `runApp` puts bookkeeping in front
of the first frame, and how fast the app opens is what a user notices. It
now runs from a post-frame callback in `App.initState`. Nothing on screen
reads a queue row, so nothing is waiting for it, and drift serialises on one
connection — running it before the UI's own queries would have put them
behind it.

Consequence: it can no longer fail loudly by crashing the launch, so
`resumeScheduled` catches and logs at severe instead, which is the policy
the sync loop already follows. The rows it did not get to stay put for the
next launch.

**2. `paused`/`detached` is not cross-platform.** Verified against the
Flutter 3.32 SDK source rather than assumed
(`bin/cache/pkg/sky_engine/lib/ui/platform_dispatcher.dart`):

- `paused` — "only entered on iOS and Android".
- `detached` — "only entered on iOS, Android, and web".
- `hidden` — every platform: about to be paused on mobile, minimized or on
  an invisible desktop, a hidden window or tab on the web. The framework
  *synthesizes* it on the way to `paused` and `detached`
  (`ServicesBinding._generateStateTransitions`) explicitly so that "a
  cross-platform implementation that wants to know when an app is
  conceptually hidden [can] only write one handler".

So the original code did nothing at all on a Linux desktop build, which this
project targets. The observer now listens on `hidden` alone, and adds
`didRequestAppExit` for a desktop window close, which passes through none of
the lifecycle states. That one is also the only exit the app can *await*
rather than start, so it does — while never answering `cancel`.

Worth stating plainly, because it is what makes the remaining platform
variance affordable: the flush is the optimization, the stored schedule is
the guarantee. No trigger has to be trusted for correctness.

**3. `_rescheduleByKind` centralises across features.** Correct, and it was
the *second* per-kind dispatch in the class — the four `scheduleX` methods
were the first. Collapsed into one exhaustive `_assemble(recordId, kind)`
switch expression, so `_Scheduled` no longer carries a closure, every
`scheduleX` is a one-liner, and resume needs no dispatch of its own.

Not fixed further, deliberately. The full inversion is `T015` /
[ADR-0023](../../../adr/0023-records-route-to-their-domain.md), and its
**open question 2** is literally this question: whether one registration
covers both directions or only intake — recorded as still open because it
decides that task's size. Settling it inside `B002` would pre-empt an
unanswered design question and touch every feature module. Two things are
worth knowing meanwhile: Dart checks the switch for exhaustiveness, so a new
`RecordKind` does not compile until it is handled — ADR-0023 records losing
that as an accepted cost of the registry, mitigated by a composition-time
assert. A note was added to `T015` so the sharpened question is not lost.

## 2026-08-08 — agent — the residual window is closed after all

The entry above accepted a window: a repository awaited its materialized
write and *then* scheduled, without awaiting the row it wrote. The user
asked the obvious question — why is that not simply one transaction — and
the honest answer is that my justification for leaving it open was wrong.

I had claimed closing it "would put the sync queue inside every feature's
transaction", implying the queue or its database handle would have to be
threaded through. It does not. Drift resolves every statement through
`Zone.current` (`connection_user.dart:95-103`, "Inside a transaction block,
drift will replace this with an engine specific to the transaction"), so a
statement `SnapshotQueue` issues inside a caller's `_db.transaction` block
joins that transaction by itself. The only real obstacle was that
`scheduleX` was `void` and fired the insert with `unawaited`, which inside
a transaction block races the commit.

So: `scheduleNote/Labels/Devices/Settings` return `Future<void>`, and the
five repositories wrap their write and their schedule in one transaction.
Inside `_schedule` the row is written *before* the buffer entry, so a
caller's rollback cannot leave the buffer claiming a durability the table
never got.

Two things fell out that are worth having found:

**A debounce timer armed inside a transaction is a bug.** The same zone
mechanism that carries the transaction *into* `SnapshotQueue` also carries
it into any timer created there — so the flush five seconds later resolved
to a transaction that had committed long before, and drift threw "Cannot
use the database after the transaction completed". Four widget tests caught
it. The queue now captures the zone it was constructed in and creates its
timers there. Recorded in ADR-0016 and in the architecture doc's "things
that bit us", because the first symptom points at the flush and the cause is
three layers away.

**`addLabel`/`removeLabel` had the same gap and are wrapped too.** A note's
snapshot carries its labels, so a process ending between the `note_labels`
write and the schedule loses the label from sync exactly as an edit would.

Not closed by this and not worth pretending otherwise: **no test
distinguishes the old behaviour from the new one.** Drift serialises
statements on one connection, so a read issued after a fire-and-forget
insert still sees it, and a rollback swallowed the unawaited insert too.
The defect being fixed is a crash between two commits, which nothing in a
single-process test can observe. The new test pins the invariant that a
schedule belongs to its caller's transaction — it would catch someone
moving the write onto a separate connection — but it passes against the old
code as well, and is documented as such rather than counted as coverage.

Also asked and settled: whether the debounce belongs in the sync layer at
all, or on the UI. It stays. Keystroke-level debouncing is *not* what it
does — the materialized write happens on every keystroke deliberately — and
the "commit now" signal is already the UI's (`EditorSession` →
`flushPending`). What the timer buys is one retained server version and one
push instead of dozens, which is ADR-0016/ADR-0021 policy the UI should not
know; non-UI writers (`purge`, `_collapseDuplicateNames`, device rename,
settings mint) need it with no widget in sight; coalescing has to happen per
*record*, which four separate UI surfaces write into; and the schedule has
to survive the process, which a widget's timer cannot. The name `debounce`
is the part that invites the question, and renaming it to something like
`quietPeriod` was offered and declined — the wording stays.
