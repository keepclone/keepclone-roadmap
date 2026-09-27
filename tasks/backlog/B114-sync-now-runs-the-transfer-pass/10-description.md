# Let Sync now run the transfer pass too, as the old client's did

# Abstract

*Sync now* runs the record pass and nothing else. Since `B100`
(d02135f) a refused or unreachable transfer is a failed attempt the
status reads, with the remedy `SyncNow` — so the button that remedy
points at does not touch what failed. After a transfer-only failure a
tap leaves the status `Blocked` (or `Offline`) until the transfer's
own timer fires, within five seconds in the foreground; the person
tapped and saw nothing change.

# Context

```yaml
mobile, at f14ed83:
  lib/sync/sync_screen.dart:237-245  _syncNow -> presence.passNow()
  lib/sync/sync_clock.dart:121-131   passNow waits for the action in
    flight, then _work(DueWork.pass)
  lib/sync/sync_clock.dart:233-239   _run: pass -> core.syncPass(),
    transfer -> core.transferPass(); only the schedule's timer ever
    asks for the transfer
  lib/sync/sync_running.dart:127-141  the return to the front also
    calls passNow
core docs:
  core/doc/architecture/application-api.md:836-843  says "sync now"
    runs no transfer, so an Unreachable transfer's offline clears on
    the transfer's own schedule
  mobile/doc/architecture/sync.md:29,91,150  passNow -> SyncPass
old client (reference):
  frontend/lib/sync/domain/sync_scheduler.dart:130-160  syncNow asks
    for every wanted picture now and starts a transfer pass beside the
    flush
```

The core already has the command (`Command::TransferPass`); this is
the shell choosing to send it on a tap, through the clock so it never
runs beside a scheduled action. No message changes.

A picture the server refuses every time (a hash mismatch, B100's
`rejected`) stays `Blocked` / `SyncNow` whatever the button does: how
far that escalates is `U015`'s, not this task's.

## Open question

Whether the return to the front sends the transfer too. It shares
`passNow` today; the schedule already makes a transfer due on its own,
so only the tap may need it. The old client's resume flushed without a
transfer.

## Widened, 2026-09-27: re-read after `F144`

`F144` (ready, prepared 2026-09-27) adds `Command::SyncNow` beside
`SyncPass` and makes the sync screen's *Sync now* send it
(`sync_screen.dart:273-277 -> sync_running.dart:54 ->
sync_clock.dart:146` at `818122d7`), while the schedule's pass and the
return to the front keep `SyncPass`. It edits the same two files this
task plans to (`sync_clock.dart`, `sync_screen.dart`) and says, in its
plan's Risks, that this task "may then want to hang on `SyncNow`
rather than on the clock". So this task is sequenced after `F144`
(`depends_on`), and its preparation re-reads it on what `F144` lands:

- the tap is no longer the same command as the schedule's pass, so
  "a tap runs the transfer too" may be the core answering `SyncNow`
  with both passes rather than the shell's clock sending a second
  command; that choice, and whether it is a message change after all,
  is this task's preparation's;
- the "No message changes" line in Context holds only for the
  shell-side shape;
- the open question (does the return to the front send the transfer)
  is unchanged: `F144` keeps the return to the front on `SyncPass`
  (its V3).

# Goal

A *Sync now* tap retries what failed, record pass and transfer alike,
and the status it leaves reflects both.

# Acceptance Criteria

- A tap runs the record pass and then the transfer pass, one after the
  other through the clock, never beside a scheduled action (a
  `sync_clock_test.dart` test with a fake core).
- A transfer-only failure that the tap's transfer clears leaves the
  status off `Blocked` when the button settles (widget test).
- A refusal from either pass reaches the snack bar as today.
- `application-api.md`'s connectivity paragraph and
  `mobile/doc/architecture/sync.md` say what the button runs.
- `cd mobile && fvm dart format .`, `fvm flutter analyze` and
  `fvm flutter test` clean.

# Evidence

- B100's `50-result.md`, Follow-up: "Sync now runs no transfer pass
  (sync_clock.dart, lines 130 and 233)"
- `mobile/lib/sync/sync_clock.dart:121-131, 233-239`
- `frontend/lib/sync/domain/sync_scheduler.dart:130-160`
- `F144`'s `30-plan.md` (Boundaries: "No transfer pass on the tap";
  Risks: "`B114` edits `sync_clock.dart` and `sync_screen.dart`"),
  2026-09-27
