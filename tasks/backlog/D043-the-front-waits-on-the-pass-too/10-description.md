# Say that the return to the front waits on pass_in_flight as Sync now does

# Abstract

`mobile/doc/architecture/sync.md` says `pass_in_flight` is read "only
by *Sync now*". The return to the front reads it too: `SyncRunning`
calls the clock's `passNow` on `LifecycleEvent.foreground`, and
`passNow` waits for the schedule read that says the flag is false. A
reader changing how the button waits misses the lifecycle path.

# Context

Found in `F144`'s execution (its `50-result.md`, findings not folded
in), 2026-09-27; the wording predates `F144`.

```yaml
at 5bd312a6:
  mobile/doc/architecture/sync.md:44-48  "`pass_in_flight`, which only
    *Sync now* reads (below)"
  mobile/doc/architecture/sync.md:175-186  "Sync now resolves on the
    schedule, not on the event": passNow's wait, described for the
    button alone
  mobile/lib/sync/sync_running.dart:127-142  _moved: on foreground,
    await _clock.passNow()
  mobile/lib/sync/sync_clock.dart:146-160, 204  passNow and the
    passInFlight read that completes it
on feat/F144-sync-now-reads-storage-while-full:
  mobile/doc/architecture/sync.md:61  the same sentence
  mobile/lib/sync/sync_clock.dart:147  passNow => _askedFor(syncPass)
```

`F144` reshapes `passNow` and edits the same page, so this lands after
it and describes what `F144` leaves.

# Goal

The page names every reader of `pass_in_flight`.

# Acceptance Criteria

- `mobile/doc/architecture/sync.md` no longer says only *Sync now*
  reads `pass_in_flight`; it says the return to the front waits on it
  through `passNow` too, and the "resolves on the schedule" paragraph
  does not read as the button's alone.
- No code changes.

# Evidence

- `F144`'s `50-result.md`, findings not folded in, 2026-09-27
- `mobile/doc/architecture/sync.md:44-48, 175-186`,
  `mobile/lib/sync/sync_running.dart:127-142`,
  `mobile/lib/sync/sync_clock.dart:146-160, 204` at `5bd312a6`
- Depends on `F144`: it edits the same page and `passNow`
