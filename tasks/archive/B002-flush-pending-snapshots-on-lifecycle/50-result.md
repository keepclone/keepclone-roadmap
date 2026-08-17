# Commit

```
fix(frontend): keep an edit that outlives its process

An edit lived only in SnapshotQueue's debounce buffer for five seconds,
and a process killed inside that window took it with it: the note stayed
correct on the device and never reached the server.

Two halves of one rule. An app that stops being visible now flushes the
queue, via a small OnLeavingForeground widget in core/lifecycle that
app.dart wires in one line. And the schedule itself is written down --
scheduled_snapshots holds a record id and its kind from the moment a
record is scheduled until its queue row is written -- so whatever survives
a process that ended is taken after the next launch's first frame by
SnapshotQueue.resumeScheduled().

The schedule commits with the change it describes: SnapshotQueue.schedule*
returns a future, and each repository wraps its materialized write and its
schedule in one transaction, so no window is left where a change is safe
on the device and unknown to the sync queue.

Closes B002.
```

# Summary

`SnapshotQueue` buffers a scheduled record in memory until the debounce
window closes, `flushAll()` had no caller in `lib/`, and there was no
`WidgetsBindingObserver` anywhere in the app. An app killed while a note sat
in that window never produced a queue row for it, which is the whole gap
between "the note is safe on this device" and "the note exists".

The lifecycle half is what the task asked for. The startup half is not: the
plan's "re-queue any note whose `updatedAt` is newer than its newest queue
row" cannot work, because `record_snapshots` is an **outbox** and
`forgetDelivered` deletes a row on ack (`U002`). An online device's steady
state is no queue rows at all, so every note it owns satisfies that test —
and since ADR-0016 retains every version of a note, each launch would have
deposited a duplicate version of every note in the account.

What is implemented instead persists the **schedule** rather than a
watermark. `scheduled_snapshots` mirrors the queue's in-memory buffer: a row
appears when a record is first scheduled and is deleted in the same
transaction that writes its queue row. Whatever is left there at the next
launch is exactly what the last process owed and never took, so recovery
names the lost records instead of inferring them. That matters for three
reasons: a note that arrived from a pull is never mistaken for a local edit
and pushed back at the sibling that sent it; the recovery covers labels,
settings and device names as well as notes, none of which have a single
timestamp to compare; and nothing new depends on two clocks agreeing.

# Changes

**New**

- `frontend/lib/sync/data/scheduled_snapshots_table.dart` — record id and
  kind, no content. Its doc comment separates it from the two tables beside
  it: this is what the device owes *itself* a snapshot of, `RecordSnapshots`
  is what it owes the server, `PendingSnapshotPurges` what it owes the
  server a delete of.
- `frontend/lib/core/lifecycle/on_leaving_foreground.dart` — turns the app
  leaving the screen into a callback. In `core/` rather than `app.dart`
  because ADR-0022 is binding on new work, and its "Why" is about exactly
  this kind of logic accreting on a widget state in the composition root.

  It listens on `AppLifecycleState.hidden`, which is the only one of these
  states every platform reaches. Verified against the Flutter 3.32 SDK
  rather than assumed: `paused` is "only entered on iOS and Android",
  `detached` "only on iOS, Android, and web", and `hidden` is *synthesized*
  on the way to both so that a cross-platform handler can be written once.
  A first version listening on `paused`/`detached` would have done nothing
  at all on the Linux desktop build this project targets. A desktop window
  close reaches none of the lifecycle states, so `didRequestAppExit` covers
  it separately — and it is the one exit the app can await rather than
  merely start, so it does, while never answering `cancel`.

**Changed**

- `snapshot_queue.dart` — writes the schedule down (only when a record was
  not already scheduled, so a keystroke burst is still one write), deletes
  it in the flush transaction, and adds `resumeScheduled()`. `_Pending`
  became `_Scheduled` so the buffer and the table it mirrors share one name.
  `dispose()` deliberately leaves the rows standing: what it drops is the
  buffer, not the knowledge that something was buffered.

  `scheduleNote/Labels/Devices/Settings` return `Future<void>` and are
  awaited, so the schedule joins the caller's transaction rather than
  racing it — see "One transaction, not two writes" below. The row goes in
  before the buffer entry, so a caller's rollback cannot leave the buffer
  claiming a durability the table never got. And the debounce timer is
  created in the zone the queue was *built* in, because a timer armed
  inside a caller's transaction inherits it and fires its flush into a
  transaction that committed long before.

  The per-kind dispatch collapsed rather than grew. Resume needs a stored
  kind to find its assembler, which would have been a second switch beside
  the four `scheduleX` closures; instead both became one exhaustive
  `_assemble(recordId, kind)`, `_Scheduled` stopped carrying a closure, and
  every `scheduleX` is a one-liner.
- `sync_repository.dart` — `_forget` drops a note's schedule along with
  everything else it drops, so a purged note is not resurrected as an
  assemble that finds nothing.
- `app.dart` — takes the queue, wraps its tree in `OnLeavingForeground`, and
  calls `resumeScheduled()` from a post-frame callback. Inside `App` rather
  than around it in `main.dart` because `F039` hangs the exit push off the
  same callback and needs `_syncModule`.
- `main.dart` — passes the queue to `App`, and nothing else. Recovery was
  briefly `await`ed here before `runApp` and moved out: nothing on screen
  reads a queue row, so a launch must not spend time on it, and drift
  serialises on one connection — running it first would have put the UI's
  own queries behind it.
- `app_database.dart` — registers the table.
- `note_repository.dart`, `document_repository.dart`, `label_repository.dart`,
  `device_name_repository.dart`, `settings_repository.dart` — each wraps its
  materialized write and its schedule in one `_db.transaction`.
  `NoteRepository.addLabel`/`removeLabel` are wrapped for the same reason:
  a note's snapshot carries its labels, so the `note_labels` write and the
  schedule are one change.

# One transaction, not two writes

The first version left a window open and said so: a repository awaited its
own write and *then* scheduled, without awaiting the row the queue wrote. A
process ending between the two lost that version until the record was next
touched.

The justification for leaving it — that closing it would mean threading the
queue into every feature's transaction — was wrong. Drift resolves every
statement through `Zone.current` (`connection_user.dart:95-103`: "Inside a
transaction block, drift will replace this with an engine specific to the
transaction"), so a statement `SnapshotQueue` issues inside a caller's
`_db.transaction` joins it with nothing handed over. The only obstacle was
that `scheduleX` was `void` and fired its insert with `unawaited`, which
races the commit. Making it a future and awaiting it costs a `transaction`
wrapper in five repositories and nothing else.

The same zone mechanism is a trap in the other direction, and cost real
time: a `Timer` created inside the caller's transaction inherits its zone,
so the debounce flush five seconds later resolves to a transaction that
committed long ago and drift throws. Four widget tests caught it. The queue
captures the zone it was constructed in and creates its timers there.

# Tests

`fvm flutter analyze`: no issues. `fvm flutter test`: **262 passed**, 6
skipped — the live-backend suite, which skips itself when nothing is
listening. Those 6 were then run against a real backend
(`cd backend && docker compose up -d`) and also passed, so the push path is
covered end to end and not only by fakes.

New coverage:

- `test/sync/snapshot_queue_test.dart`, group "surviving a process that
  ends" — a fresh queue over the same database stands in for the next
  launch. An edit killed inside the window is taken; a snapshot already
  taken is *not* taken again; a non-note record is recovered too; a note
  deleted meanwhile is forgotten rather than retried forever; and a resumed
  snapshot carries what the note is now, not what it was when scheduled.
- `test/core/on_leaving_foreground_test.dart` — `hidden` calls back; a full
  mobile exit (`inactive` → `hidden` → `paused`) calls back exactly once;
  staying in the foreground never does; an exit request is answered
  `AppExitResponse.exit` *after* the callback ran; and a torn-down observer
  stops listening.
- `test/app_test.dart` — both halves of the wiring, end to end, with a
  five-minute debounce so nothing can fire on its own. One test drives the
  app to `hidden` and finds the note queued; the other creates a note,
  unmounts, checks the schedule survived with no queue row, and relaunches
  over the same database to find the snapshot taken with nobody having
  called `resumeScheduled`. The second deliberately goes through the
  repository rather than the FAB, because closing the editor flushes on its
  own and the test would have passed without the thing it is about. Both
  were mutation-checked: removing the wiring fails them.
  The shared setup was extracted into a `pumpApp` helper.

**What is not covered, stated rather than glossed over.** No test
distinguishes the transaction from the fire-and-forget version it replaced.
Drift serialises statements on one connection, so a read issued after an
unawaited insert still sees it, and a rollback swallowed that insert too —
the defect is a crash between two commits, which nothing in a single-process
test can observe. The new test in `snapshot_queue_test.dart` ("a schedule
commits with the write that caused it, or not at all") pins the invariant
and would catch someone moving the schedule onto its own connection or
transaction; it passes against the old code as well. The four widget tests
that caught the zone bug were the real check on this change.

# Documentation

- **ADR-0016** — a 2026-08-07 revision. Three triggers were not enough
  because a process can end without any of them firing; the answer is not a
  fourth trigger but writing the schedule down. It records why the
  `updatedAt` comparison was rejected, that which trigger fires is a
  platform matter while the rule is not, and that the recovery is
  deliberately off the startup path. It also records that this is what makes
  ADR-0021's "a killed process loses the delivery attempt, never the edit"
  true rather than aspirational. No other ADR's reasoning changes: ADR-0021's
  cost bullet already claimed this and now holds, and ADR-0022 is followed
  rather than amended.
- **`frontend/doc/architecture.md`** — `scheduled_snapshots` in the table
  list and a paragraph on it beside its two siblings; the coalescing note
  gains the third trigger and explains why `OnLeavingForeground` listens on
  `hidden`, plus the sentence the whole design rests on — *the flush is the
  optimization, the stored schedule is the guarantee*; the sync section says
  plainly that only the durable half of the exit pair is built and `F039` is
  not; and two new "things that bit us" entries: *`paused` does not exist
  outside iOS and Android*, and *you cannot reconcile against the outbox,
  because a delivered row is gone*.
- **`T015`** — a note under its open question 2 (one registration for both
  directions, or intake only?) recording that the outgoing side now has a
  second reader of the kind→assembler mapping, plus an evidence line
  pointing at `SnapshotQueue._assemble`. Nothing else in that task changed.
- **`doc/architecture.md`** — the cadence sentence gains the third trigger
  and the stored schedule.
- **Task files** — `10-description.md`'s Goal and Acceptance Criteria now
  state the intent rather than the broken mechanism, with the outbox problem
  in Context; `30-plan.md` was replaced with the real plan; `40-log.md`
  records both decisions and the reversal on the migration.

# Follow-up

- **Delete your local database before running the app.** The new table is
  folded into `schemaVersion` 1, which is what `U002` settled — there is no
  install worth migrating and Drift will not rebuild an existing file. Since
  the recovery no longer runs before `runApp`, a stale database no longer
  stops the launch: it shows up as a severe log (`no such table:
  scheduled_snapshots`) and schedules that quietly fail to be written down.
  If a real migration is wanted instead, that reverses `U002`'s trade-off
  and should be decided as such.
- **The debounce stays in the sync layer, and the name stays too.** Asked
  and settled: the timer is not keystroke debouncing — the materialized
  write happens on every keystroke deliberately, and the "commit now" signal
  is already the UI's (`EditorSession` → `flushPending`). What it buys is
  one retained server version instead of dozens, which is ADR-0016/ADR-0021
  policy the UI has no business knowing; non-UI writers need it with no
  widget in sight; it has to coalesce per *record*, which four separate UI
  surfaces write into; and the schedule has to outlive the process. Renaming
  `debounce` to something that says "policy" rather than "input handling"
  was offered and declined.
- **`F039` is the other half of the exit.** The rows this task makes durable
  still wait for the next launch to go out. Its push hooks onto the same
  `OnLeavingForeground` callback — and note that `didRequestAppExit` is the
  one path where a push could actually be *awaited*, which is a better
  window than the best-effort one ADR-0021 describes. Anything added there
  has to be safe to call more than once, as `flushAll` already is.
- **The outgoing side is a routing problem now, and `T015` owns it.**
  `SnapshotQueue._assemble` is one exhaustive, compiler-checked switch, so
  adding a `RecordKind` cannot silently miss it — but it is still the sync
  layer knowing four domains, which is what ADR-0023 inverts. `T015`'s open
  question 2 decides whether that inversion covers the outgoing direction;
  it was not settled here, because settling it means touching every feature
  module and pre-empting a question the user left open.
