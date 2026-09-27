# Let Sync now read the account's storage once while the account is full

# Abstract

While the account is full, the core reads `GET /account/storage` at
most once a minute, and nothing a person does brings that forward. So a
*Sync now* tap after freeing space elsewhere can do nothing for up to a
minute. The old client's *Sync now* left the full state for that
attempt. Here a tap makes the storage read due on the pass it asks for,
through a new command, `SyncNow`.

# Context

```yaml
read at 818122d7:
core/crates/keepclone-sync/src/push.rs:
  24      READ_WHILE_FULL_EVERY_MILLIS = 60_000
  48-68   push(): on a full account it reads only once
          `last_storage_read` is a minute old; otherwise push_done,
          with nothing read and nothing sent. The read is already a
          parked step (Out::RoomRead), answered by room_answered
  296-299 storage_request() stamps last_storage_read (the transfer's
          507 read goes through it too)
  304-331 storage_answered(): first the baseline, then room since it
          ends the full state, in one transaction that re-reads the
          cursor
core/crates/keepclone-sync/src/engine.rs:389
  last_storage_read: Option<i64>, in memory, None in a new process
core/crates/keepclone-core/src/application/messages.rs:113-124
  Command::SyncPass carries nothing: the schedule's pass and a person's
  tap are the same command, so the core cannot tell them apart
core/crates/keepclone-core/src/application/record.rs:70-80
  sync_pass(): a second one sent while a pass is in flight answers
  Accepted and does nothing more (F151)
core/crates/keepclone-core/src/application/sync.rs:315-320
  Lifecycle Foreground makes a pass due now (last_pass_at = None)
mobile/lib/sync/sync_screen.dart:273-277 -> sync_running.dart:54
  -> sync_clock.dart:146 passNow -> core.syncPass()
  Sync now is the same SyncPass the schedule sends; the return to the
  front (sync_running.dart:138) also calls passNow
frontend/lib/sync/domain/sync_scheduler.dart:130-160,
frontend/lib/sync/domain/account_storage.dart:143-155 (reference)
  syncNow: storage.tryOnce() leaves the full state for this attempt;
  the old client did nothing of the kind when the app resumed
```

The floor is right for passes the schedule makes due. A read every
five seconds would ask the server twelve times as often, and waiting
does not change the state (ADR-0035 r2). A tap is different: it is a
person asking whether the room they freed elsewhere has worked.

**The tap reads; it does not push blind.** The old client's `tryOnce`
pushed what was waiting whatever the account said. ADR-0028 §3 says
the client "learns there is room again from the account's storage
figures, not by sending the refused writes again". So the tap makes
the read due now, and the existing judgment decides. If there is room
since the baseline, the full state ends and everything goes in the
same push step.

**Google Keep** has no storage cap on notes, so the old client is the
reference here.

This is a message change. `Command::SyncNow` is added beside
`SyncPass`, and both halves of the Flutter binding are regenerated. It
lands alone in its slot (`core/doc/architecture/bindings.md`).

# Goal

A *Sync now* tap on a full account reads the account's storage on the
pass it asks for, so room freed elsewhere is used at once.

# Acceptance Criteria

- Full, last read 10 s ago, room made elsewhere: `SyncNow` reads the
  storage in that pass, leaves the full state and pushes what was
  waiting. One pass, and the clock does not move.
- The same with `SyncPass` instead: no storage read, and the account
  stays full (`keepclone-sync/tests/server_states.rs` holds unchanged).
- `SyncNow` on an account that is not full sends the same requests
  that `SyncPass` sends, and no storage read.
- `SyncNow` sent while a record pass is parked before its push step is
  answered `Accepted` and starts nothing of its own, and the running
  pass reads the storage.
- `Lifecycle(Foreground)` followed by `SyncPass` reads no storage
  before the floor.
- The sync screen's *Sync now* sends `SyncNow`. A due pass and the
  return to the front still send `SyncPass`, through the clock's one
  guard (mobile tests with a fake core).
- `application-api.md`, `core/doc/architecture/sync.md`,
  `doc/architecture/sync-loop.md` and `mobile/doc/architecture/sync.md`
  say what a tap does on a full account.
- The core and mobile gates in `CLAUDE.md` are clean, and regenerating
  the binding a second time changes nothing.

# Evidence

- `push.rs:48-68`, `messages.rs:113-124`, `sync_clock.dart:146`
  (818122d7)
- `frontend/lib/sync/domain/sync_scheduler.dart:153`,
  `account_storage.dart:143-155`
- ADR-0028 §3, ADR-0035 r2
- found in the 2026-09-23 preparations; prepared 2026-09-27
