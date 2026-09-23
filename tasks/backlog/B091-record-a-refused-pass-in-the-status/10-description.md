# Record a refused pass in the sync status

# Abstract

A pass or flush returning `Err` skips `record_pass`: `last_attempt_failed`
keeps the pass before it, and a pass refused every time reads Healthy.

# Context

```yaml
keepclone-core/src/application.rs:243-250       pass(): record_pass on Ok only
keepclone-core/src/application/sync.rs:230-251  flush(): the same
keepclone-core/src/application/sync.rs:79-85    both flags read last_outcome
keepclone-core/src/application/status.rs:59-69  and decide health
frontend/lib/sync/domain/sync_status_tracker.dart:214  the old client did
```

The `Err` endings are `B089`'s: an unmapped status, an unreadable ack,
page or room, a local fault after the pull. `PassOutcome` has no variant
for them and a new one is a message change; `record_pass` also latches
an activity a refused pass must not enter. `B089` restates the status on
the refused path and leaves `last_outcome` alone; both rewrite the same
`Err` arms. Found preparing `B089`. Open: does a refused pass clear
`is_offline`? The old client left `_offline` alone on `SyncFailed`.

# Goal

A refused pass or flush counts as a failed attempt, and health reads
Blocked on it (ADR-0032) until a pass completes.

# Acceptance Criteria

- A pass or flush refused on a `418` push: `last_attempt_failed`,
  health `Blocked`, one `StatusChanged`.
- A completed pass after it clears the flag; no activity is entered.
- `is_offline` after a refused pass is pinned by a test.
- No message or binding change; the `cd core` gates are clean.

# Evidence

`application/status.rs:346-352`; `tests/application_sync.rs:908-943`
already produce the refused pass with `answer_pushes_with(Some(418))`.
