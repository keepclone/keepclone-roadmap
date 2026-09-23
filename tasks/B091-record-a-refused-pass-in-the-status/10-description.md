# Record a refused pass in the sync status

# Abstract

When a pass or flush returns `Err` it skips `record_pass`, so
`last_attempt_failed` still describes the pass before it. A device whose
every pass is refused therefore reads Healthy.

# Context

```yaml
core/crates/keepclone-core/src/application.rs:247-270      pass(): record_pass on Ok only
core/crates/keepclone-core/src/application/sync.rs:230-241 flush(): the same
core/crates/keepclone-core/src/application/sync.rs:77-85   both flags read last_outcome
core/crates/keepclone-core/src/application/status.rs:59-70 and decide health
mobile/lib/sync/sync_words.dart  _blockedSentence          what the screen says
frontend/lib/sync/domain/sync_status_tracker.dart:201-215  the old client's flags
```

The `Err` endings are the ones B089 handles, and a network drop is not
among them: that is already `Ok(Unreachable)`. An `Err` is one of two
kinds:
- a server answer this build does not read: an unmapped status, or an
  unreadable ack, page or room;
- a local fault.

`PassOutcome` has no variant for either, and adding one is a message
change. `record_pass` also latches an activity, which a refused pass
must not enter. B089 restates the status on the refused path; this task
records it. Found while preparing B089.

On the old client a failed attempt set `_failed` and left `_offline`
alone, and the screen said "The last sync failed. Trying again shortly."
The mobile shell reads the same two flags and says the same. So the
answer changes in the core and nothing new is drawn.

# Goal

A refused pass or flush counts as a failed attempt, and health reads
Blocked on it (ADR-0032 §1: "an attempt failed") until a pass completes.
A refusal the server answered also shows the device is not offline. A
fault on this device says nothing about reachability.

# Acceptance Criteria

- After a completed pass, a pass refused on a `418` push reads
  `last_attempt_failed`, health `Blocked` and remedy `SyncNow`, with one
  `StatusChanged`. A flush refused the same way reads the same.
- The next completed pass clears the flag. A refused pass enters no
  activity.
- After an `Unreachable` pass, a refusal the server answered clears
  `is_offline`, while a fault on this device leaves it true.
- No message, binding or shell change. The `cd core` gates are clean.

# Evidence

`application/status.rs:345-352`. `tests/application_sync.rs:1037`
(`a_refused_pass_leaves_the_last_attempt_as_it_found_it`) pins today's
behaviour, and this task rewrites it. `answer_pushes_with(Some(418))`
and `set_unreachable(true)` produce both endings.
