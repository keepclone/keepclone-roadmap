# Keep devices in step after the server is restored from an older backup

# Abstract

When the server is restored from an older backup, a device that stays
signed in keeps its place in the server's change log beyond the restored
end, so it does not download the changes other devices make after the
restore until the log grows past that place. The notes the restore lost
stay on that device and nowhere else, so devices on one account silently
differ. Traced through the code, not seen in a run.

# Context

Found in `B158`'s review (2026-09-26). `doc/recovery.md` describes only
the device that *signs in again* after a restore; the device that never
left is not described anywhere.

## What the person sees

A phone and a tablet, both signed in. The server is restored from last
night's backup.

```yaml
today (traced):
  - the tablet stops receiving the phone's new notes and edits, with no
    message; once enough is written it receives the later ones, and the
    ones in between never arrive
  - notes written yesterday stay on the phone and the tablet and are
    gone from the server: a device signed in afterwards never sees them
  - edits made after the restore to notes edited yesterday cannot be
    applied on the other device (they build on history the server lost)
    and sit on its sync screen as changes that cannot be read
  - some edits are refused by the server for good and listed as refused
  - once the log has grown past the phone's place, a checkpoint from the
    phone deletes the other device's newer changes of that note from the
    server
after:
  - each device, on its first sync after the restore, reads the server
    again and puts back every note it holds; every device ends with
    every note, yesterday's included
  - a note deleted forever after the backup comes back once, as the
    backup had it, and has to be deleted again
  - nothing asks the person anything
```

## The path, at d4d93c9b

```yaml
backend/src/main/kotlin/com/keepclone/backend/sync/SyncService.kt:
  378-418  pull: the caller's cursor, parsed, no check against the log;
           a partial page answers nextCursor = max(lastDelivered,
           highWaterMark), and lastDelivered is the caller's cursor when
           no row came; recordPullPosition writes it (greatest, so a
           cursor written above the log never comes down)
  646-666  positionFault: a checkpoint's pulled_through_seq above
           last_seq is refused; its doc says "the account's last
           sequence only grows", which a restore breaks. Once the log
           regrows past it, the checkpoint is stored and compacts its
           record's deltas up to it, other devices' included
core/crates/keepclone-sync/src/pass.rs:
  570-603  page_answered: a page with no rows, or a next cursor not
           above the one asked from, ends the drain
  676      apply_page: cursor = max(cursor, next): it never moves down
core/crates/keepclone-sync/src/push.rs:
  279-320  record_ack: the cursor steps over own rows only when
           first_seq == cursor + 1; after a restore it is not, so the
           acked seqs go into own_sequences (in memory)
core/crates/keepclone-sync/src/apply.rs:
  141-143  a pulled row whose seq is in own_sequences is skipped as this
           device's echo: after a restore that seq may be another
           device's row
```

Neighbours: `U005` (v5) is a dishonest host; this task is the honest
operator's restore. `B158` and `B162` built the rejoin's re-read, which
judges a note by absence. `F045` is the backup a person owns.
`B230` is a push of very many rows.

# Decided

The mechanism binds the wire for future clients, adds a fact the server
stores, and changes a rule `doc/recovery.md` states; `30-plan.md` lays
out the options. The maintainer accepted RFC023 option a on 2026-10-17,
with the three recommendations:

- **How a restore is found.** The server gives each account's log an
  identity and every device names it and the highest position it has
  seen on each sync call; a position above the log's end makes the
  server mint a new identity, and a call naming any other identity is
  refused `log_restarted`.
- **What a device does with what only it holds.** It reads the log
  again from the start and puts back a checkpoint of every record it
  holds. Not: drop what the log does not name, as a rejoin does.
- **A restore from a backup is a supported operation**, documented for
  operators.
- **A new ADR** records the mechanism, refining ADR-0012 and ADR-0013.
  The RFC was the argument before it is written; its text is still the
  maintainer's to read at review.

# Goal

After a server restore, every device still signed in to the account
converges with the restored server and with the others, by one rule
that `doc/recovery.md` states, and none silently misses rows pushed
after the restore.

# Acceptance Criteria

- A device signed in across a restore receives every row another device
  pushes after it, wherever its old position was.
- A note or an edit that a device held and the restore lost is back on
  the server after that device's next sync that drains the log, and
  reaches a device that signs in afterwards.
- A second device signed in across the same restore finds it too, even
  when the log has grown past its old position before it syncs.
- No write the server takes after a restore is based on a position from
  before it: no checkpoint compacts by it, no delete forever is carried
  out by it.
- A server restarted without a restore makes no device read the log
  again.
- The rule is recorded (an ADR, with what it revises named), and
  `doc/recovery.md` and the operator docs say what a restore does to
  devices.
- The core and backend gates are clean.

# Evidence

- `backend/src/main/kotlin/com/keepclone/backend/sync/SyncService.kt:378-418,
  646-666` (at d4d93c9b)
- `core/crates/keepclone-sync/src/pass.rs:570-603, 676`
- `core/crates/keepclone-sync/src/push.rs:279-320`
- `core/crates/keepclone-sync/src/apply.rs:141-143`
- `doc/recovery.md:125-147`
- `B158`'s `50-result.md`, Follow-up (the re-read after a restore)
- Not reproduced; `evidence_confidence` stays at 5 until a run shows it
