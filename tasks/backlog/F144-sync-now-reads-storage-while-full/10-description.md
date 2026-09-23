# Let Sync now read the account's storage once while the account is full

# Abstract

While full, the core reads storage at most every 60 s and no command
brings that forward, so a Sync now tap after freeing space can do
nothing for up to a minute. The old client's Sync now tried once.

# Context

```yaml
core/crates/keepclone-sync/src/push.rs:20-23
  READ_WHILE_FULL_EVERY_MILLIS = 60_000
core/crates/keepclone-sync/src/push.rs:177-193
  room(): Full, read not due -> Room::NoneAndReadNotDue
core/crates/keepclone-core/src/application/messages.rs:96
  Command::SyncPass carries nothing
mobile/lib/sync/sync_screen.dart:232-237 -> sync_clock.dart:121
  Sync now is passNow, the same pass the schedule makes due
frontend/lib/sync/domain/sync_scheduler.dart:137-152 (reference)
  syncNow: storage.tryOnce(), "a full account is left for this attempt"
```

The floor is right for due passes; a tap is a person asking whether
room freed elsewhere worked.

Open: a flag on `SyncPass`, a `SyncNow` command, or a read of its own —
a message change, runs-alone slot after `T048`; whether a return to the
front (also `passNow`) counts as asking.

# Goal

A Sync now tap on a full account reads storage on that pass.

# Acceptance Criteria

- Full, read 10 s ago, room freed: a tap leaves full and pushes.
- No tap: no read before the floor (`tests/server_states.rs` holds).
- A tap on an account that is not full adds no storage request.
- Core and mobile gates in `CLAUDE.md` clean; regeneration idempotent.

# Evidence

- `push.rs:181-189`; `sync_scheduler.dart:153`
- found in the 2026-09-23 preparations
