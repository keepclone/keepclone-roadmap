# Make Sync now retry a failed picture transfer too

# Abstract

Sync now retries the sync of notes but not the upload and download of
pictures. So when only a picture transfer failed, the status says the
sync is blocked or offline and points the person at Sync now, yet
tapping it changes nothing until the picture transfer's own timer
retries, within about five seconds in the foreground. The old client's
Sync now retried pictures too.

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

## Widened, 2026-10-06: the tap ends every picture's wait (`U022`)

The maintainer answered `U022` with A (ADR-0032 r10 and its 2026-10-06
revision): the tap is the person's own try and is never refused or
delayed. So *Sync now* tries every picture now: it ends each picture's
wait - a failed transfer's (2 s up to 4 min) and a stalled download's
(4 min up to 1 h) - and keeps the wait's length, so a picture that
fails again waits as long as the schedule would have made it. The
schedule's own retries keep the waits. With `SyncNow` in the core
(`F144`, done), ending the waits is what the core does on `SyncNow`;
whether the transfer pass is started by the core or by the clock stays
this task's preparation's. The retry of one picture from its note, and
what the screen says after a tap, are `F153`'s.

# Goal

A *Sync now* tap retries what failed, record pass and transfer alike,
every picture's wait ended, and the status it leaves reflects both.

# Acceptance Criteria

- A tap runs the record pass and then the transfer pass, one after the
  other through the clock, never beside a scheduled action (a
  `sync_clock_test.dart` test with a fake core).
- A transfer-only failure that the tap's transfer clears leaves the
  status off `Blocked` when the button settles (widget test).
- A refusal from either pass reaches the snack bar as today.
- A core test: a picture inside its stall wait, and one inside a failed
  transfer's wait; `SyncNow` -> each is asked for in that transfer
  pass; a `SyncPass` -> neither is; a picture that fails again after
  the tap waits twice its earlier length.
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
