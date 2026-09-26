# Keep a device signed in across a server restored from an older backup in step with the account

# Abstract

When whoever runs the server restores it from an older backup, a device
that stays signed in keeps a local cursor above the restored log's last
sequence. The server allocates new sequences from the restored mark, so
rows other devices push after the restore land at or below this
device's cursor and its pulls never deliver them. The notes the restored
server lost stay on this device and nowhere else. Devices on one account
diverge, and nothing says so. **Not verified by a run**: traced through
the code below.

# Context

Found in `B158`'s review (2026-09-26). `doc/recovery.md` describes only
the device that *signs in again* after a restore; the device that never
left is not described anywhere.

## The path, at d4517683

```yaml
backend/src/main/kotlin/com/keepclone/backend/sync/SyncService.kt:
  366-368  pull: the caller's cursor, parsed, no check against the log
  379-391  highWaterMark = maxSeq; rows after the cursor; a partial page
           answers nextCursor = max(lastDelivered, highWaterMark), and
           lastDelivered is the caller's cursor when no row came
  396-400  deviceCursors.recordPullPosition(nextCursor): the device's
           row on the server is set to the cursor it sent
  614-630  positionFault: a checkpoint's pulledThroughSeq above lastSeq
           is refused; its doc says "the account's last sequence only
           grows", which a restore breaks
core/crates/keepclone-sync/src/pass.rs:
  242-266  pull_to_drain: asks from the stored cursor; a page with no
           rows, or a next cursor not above it, ends the drain
  322-324  apply_page: cursor = max(cursor, next): it never moves down
core/crates/keepclone-sync/src/push.rs:
  182-191  record_ack: the cursor steps over this device's own rows only
           when first_seq == cursor + 1; after a restore it is not, so
           the acked sequences go into own_sequences and the cursor
           stays above the log
```

## What follows (traced, not run)

```yaml
restored_mark: M (the backup's last sequence); device D's cursor C > M
another_device_pushes: sequences M+1 .. land in the log
D_pulls: rows after C: none until the log passes C; nextCursor stays C;
  rows M+1 .. C are never delivered to D
D_pushes: its edits land at the new sequences; the others see them
D_holds: notes the restore lost; D marks nothing dirty for them, so
  nothing re-sends them, and no other device learns of them
D_checkpoints: a checkpoint pulled through C > the restored lastSeq is
  refused PULLED_THROUGH_SEQ_OUT_OF_RANGE (positionFault), on every push,
  until the log passes C (not traced to what the outbox does with it)
the_other_devices: whichever pulled before the restore have the same
  gap by their own cursors
```

`doc/recovery.md:125-147` says a server that lost notes "looks exactly
like an account whose notes were deleted", and that a device signing in
again "takes the restored log as the truth". For a device that stays
signed in it neither takes the log as the truth nor keeps it: it keeps
its own notes and misses the others' rows.

## Neighbours

- `U005` (v5): a *dishonest* host that withholds or rolls back, and a
  client-side chain to detect it. This task is the honest operator's
  restore, which the server can know about; it may share the detection.
- `B158` (review): the rejoin's re-read; its result escalates that an
  empty re-read after a restore forgets every note that owes nothing,
  which `doc/recovery.md` accepts.
- `F045`: the backup a person owns, the documented answer to a lost
  server.

## Open questions

- Where the fix lives: the server refusing a cursor above its
  high-water mark with a code the core reads as "the log went back"
  (the core then re-reads from zero, as a rejoin does), the core
  checking `next_cursor < cursor`, or an operator step in the backend's
  restore docs (revoke every device, so each rejoins).
- What the device does with the notes only it holds: push them again as
  new rows (the restore undone for them), or drop them as the rejoin
  does (`doc/recovery.md`'s rule). The two devices must end equal.
- Whether a backup restore is a supported operation at all, and so a
  v2.1 bug or a documented limit.

# Goal

After a server restore, every device still signed in to the account
converges with the restored server and with the others, by one rule
that `doc/recovery.md` states, and none silently misses rows pushed
after the restore.

# Acceptance Criteria

- A test (live, or the fake server with a restore switch) restores the
  log under a signed-in device and pushes from a second device: red at
  the task's base (the first device never sees the row), green after.
- The rule for the notes only the stale device held is the maintainer's
  and is recorded (an `ADR-0013` revision if it changes what an absence
  means).
- `doc/recovery.md` describes the signed-in device as well as the one
  that signs in again; `backend/README.md` or the operator docs say
  what a restore does to devices.
- The core and backend gates are clean.

# Evidence

- `backend/src/main/kotlin/com/keepclone/backend/sync/SyncService.kt:366-400,
  614-630` (at d4517683)
- `core/crates/keepclone-sync/src/pass.rs:242-266, 322-324`
- `core/crates/keepclone-sync/src/push.rs:182-191`
- `doc/recovery.md:125-147`
- `B158`'s `50-result.md`, Follow-up (the re-read after a restore)
- Not reproduced; `evidence_confidence` stays at 5 until a run shows it
