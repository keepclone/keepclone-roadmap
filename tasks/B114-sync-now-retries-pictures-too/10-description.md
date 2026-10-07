# Make Sync now retry a failed picture transfer too

# Abstract

Sync now retries the sync of notes but not the upload and download of
pictures, and it ends no picture's wait. So when only a picture failed,
the status points the person at Sync now, yet tapping it changes
nothing: the picture is tried on the transfer's own schedule, within
5 s, and a picture whose download stalled is not tried for up to an
hour whatever the person taps. The old client's Sync now retried
pictures too.

# Context

```yaml
read at main 484bc7cb:
  core/crates/keepclone-core/src/application/record.rs:94-99
    sync_now: the storage read made due, then exactly sync_pass; no
    transfer, no picture wait touched
  core/crates/keepclone-core/src/application/sync.rs:255-285
    the schedule: a transfer is due 5 s after the last one started
    (last_transfer_at); :316-320 Foreground forgets it, so a transfer
    is due at once on the return to the front
  core/crates/keepclone-sync/src/transfer.rs
    :728-741 owes_download skips an address inside either wait
    :802-816 wait_longer, a 404 ("not yet"): 2 s doubling to 4 min
             (wanted_blobs)
    :826-849 put_off_stalled, a stalled body: 4 min doubling to 1 h
             (stalled_blobs); nothing but the clock ends either wait
    uploads have no per-picture wait: every pass sends every owed one
  mobile/lib/sync/sync_clock.dart:151 syncNow -> SyncNow through the
    guard; after any command it re-reads the schedule and fires what is
    due (_work :268, _armOnce :196, _fire :246, _run :289)
  mobile/lib/sync/sync_screen.dart:264-309 the button; it spins until
    the record pass is over
old client (reference):
  frontend/lib/sync/domain/sync_scheduler.dart:130-160  syncNow asks
    for every wanted picture now and starts a transfer pass beside the
    flush
```

## Decided

The maintainer answered `U022` with A on 2026-10-06 (ADR-0032 r10 and
its 2026-10-06 revision): the tap is the person's own try and is never
refused or delayed. *Sync now* tries everything now - notes, then
pictures up, then pictures down - and ends every picture's wait, keeping
the wait's length, so a picture that fails again waits as long as the
schedule would have made it. The schedule's own retries keep the waits.
ADR-0014 §6 already says a 404's wait ends "at once when the user asks
to sync".

Settled in preparation (2026-10-07, open to veto in `30-plan.md`):

- **The core does all of it on `SyncNow`** (P001 r3: a rule the same
  on every platform is the core's): it ends the waits and makes a
  transfer pass due at once, as the return to the front already does.
  The shell's clock sends that transfer from the schedule it re-reads
  after every command. No message changes shape; the doc comment on
  `Command::SyncNow` changes, so the bindings are regenerated.
- **The return to the front ends no wait** (the old open question). It
  already gets a transfer at once (`sync.rs:316-320`), and it is not a
  person asking (`F144` V3).
- **What is not a wait stays**: a picture whose bytes did not hash
  (refused for the process) and one refused as too large (for good)
  are pictures that can never arrive, and stay the tile's to say
  (ADR-0032, 2026-10-06; `F153`'s open question).
- **The button still settles when the record pass is over.** What the
  button shows while pictures move is `F153`'s (`U020`).

A picture the server refuses every time (B100's `rejected`) is sent on
every pass already, and stays `Blocked` / `SyncNow` whatever the button
does: how far that escalates is `U015`'s.

The retry of one picture from its note, the status additions ("tried
just now", the notes listed), the busy button and the words are
`F153`'s. What a stall reads as (offline today) is `B149`'s.

# Goal

A *Sync now* tap tries what failed, notes and pictures alike: every
picture's wait ends, a transfer pass runs at once, and the status
reflects each pass once it has ended.

# Acceptance Criteria

- After a `SyncNow`, the next transfer pass asks for a picture inside
  its stall wait and one inside its 404 wait; after a `SyncPass`, a
  scheduled transfer or the return to the front, neither is asked for.
- A picture that fails again after the tap waits twice its earlier
  length, for both waits.
- A picture whose bytes did not hash, or one refused as too large, is
  not tried again by a tap.
- After a `SyncNow` the schedule names a transfer due at once, unless
  one is in flight; then the next is due as that one ends.
- A transfer-only failure that the tap's transfer clears leaves the
  status off `Blocked` once that transfer has ended.
- The clock sends the transfer the schedule names after a tap at once,
  through its one guard.
- A `SyncNow` the core refuses outright still reaches the snack bar; a
  transfer that ends refused is said by the status, as a scheduled one
  is.
- `application-api.md`, `attachments.md`, `mobile/doc/architecture/
  sync.md`, the doc comments on `Command::SyncNow` and on
  `CoreSync.syncNow` say what the tap does; ADR-0032's `built_note` and
  its README row no longer name `B114`.
- The core and mobile gates are clean, the bindings regenerated, and
  `cairn adr check` clean.

# Evidence

- B100's `50-result.md`, Follow-up: "Sync now runs no transfer pass
  (sync_clock.dart, lines 130 and 233)"
- `U022` (answered 2026-10-06, A) and `U020` (the button, `F153`)
- ADR-0032 r10 and Revisions 2026-10-06; ADR-0014 §6
- `core/crates/keepclone-sync/src/transfer.rs:728-849`,
  `core/crates/keepclone-core/src/application/record.rs:94-99`,
  `.../application/sync.rs:255-320` (main 484bc7cb)
- `frontend/lib/sync/domain/sync_scheduler.dart:130-160`
- `F144`'s `30-plan.md` (Boundaries: "No transfer pass on the tap";
  Risks: "`B114` may then want to hang on `SyncNow`")
