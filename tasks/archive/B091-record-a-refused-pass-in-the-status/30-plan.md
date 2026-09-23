# Plan — B091

## Analysis

- `pass()` (`application.rs:247-270`) and `flush()` (`application/
  sync.rs:230-241`) call `record_pass` only on `Ok`. On `Err` they
  answer `Refused` and raise `pulled()`, which restates the status.
- `SyncState::last_outcome` alone feeds `last_attempt_failed`,
  `is_offline` (`sync.rs:77-85`, `status.rs:345-352`) and so health.
- A network drop is already `Ok(Unreachable)`. An `Err` is either
  `AccountError::Server` (the server answered) or a local fault, which
  says nothing about the server.
- The shell draws it as is: `mobile/lib/sync/sync_words.dart`
  `_blockedSentence` says "The last sync failed. Trying again shortly."
  when neither stale nor offline, as the old client did (whose tracker
  set `_failed`, left `_offline`: `sync_status_tracker.dart:201-215`).

## Implementation Strategy

A refused pass or flush records an ending internal to `SyncState`. It is
a failed attempt until a pass completes, and it is classed from the
`AccountError` before `refusal()` consumes it:
- **Server answered** (`Server`, `ServerUnavailable`,
  `UpgradeRequired`, `SignedOut`, `AccountFull`): `is_offline` is false.
- **On this device** (anything else): `is_offline` is as the ending
  before it left it.
- `Err(Unreachable)`, if it ever occurs, is an `Unreachable` ending.

The ladder, unchanged, gives `Blocked` / `SyncNow`; no activity is
entered, so `record_pass` is not reused. Rejected: a new `PassOutcome`
(a message change the shell draws the same), `ServerUnavailable` (it
names 5xx or 429), `Unreachable` (it says "Offline" wrongly).

## Open to veto

| Question | Default |
| --- | --- |
| is_offline, refusal the server answered | cleared (the old client kept `_offline`) |
| is_offline, fault on this device | unchanged |
| message / binding change | none: internal to `SyncState` |
| health / remedy / loudness | `Blocked` / `SyncNow` / ADR-0032 §2 as it stands |

## Task Checklist

- [ ] Run the done gate as a baseline on c79ead4 and log it.
- [ ] `tests/application_sync.rs`: rewrite
      `a_refused_pass_leaves_the_last_attempt_as_it_found_it` as
      test 1, red on the unchanged sources.
- [ ] `application/sync.rs`: the ending, its two readers, the refusal
      record, and `flush()`'s `Err` arm. `status.rs` only if the
      predicates' type moves.
- [ ] `application.rs`: `pass()`'s `Err` arm and its doc comment.
- [ ] Tests 2-5, each red under its mutation; B089's stay unchanged.
- [ ] `application-api.md`: B089's "records no outcome" paragraph and
      the two facts; `cairn context` on each file touched.

## Load-bearing tests (claim → mutation a reviewer repeats)

1. After a completed pass, a pass refused on a 418 push reads
   `last_attempt_failed`, `Blocked` and `SyncNow`, with one
   `StatusChanged`. Mutation: drop the record in `pass()`'s `Err`.
2. The same holds for a flush refused on `Background`. Mutation: drop it
   in `flush()`.
3. The next completed pass clears it; an `Unreachable` one reads
   offline. Mutation: the refusal outlives `record_pass`.
4. Offline stays offline: after `Unreachable`, a device fault leaves
   `is_offline` true (an in-crate `SyncState` test: no local-fault
   fixture). Mutation: the device class clears reachability.
5. After `Unreachable`, a refusal the server answered clears
   `is_offline` and sets `last_attempt_failed`. Mutation: the server
   class read as the device class.
6. B089's `a_refused_pass_enters_no_activity`, unchanged. Mutation:
   `record_pass` on the `Err` path.

## Boundaries

- Nothing in `messages.rs`, the bindings, generated files or `mobile/`
  changes. If the shell would need to draw something new, stop and ask.
- `transfer()` untouched: it never moves health (ADR-0032 2026-09-14).
- `health_of`, `remedy_of`, `loudness_of`, `pulled()`, `refresh_after`,
  B089's event order and the `Failure` answered stay as they are.
  `frontend/` is read-only.

## Definition of done

Sources touched first (shared target). No Flutter gate or generator.

```sh
cd core && CARGO_TARGET_DIR={keepclone}/keepclone/core/target cargo fmt --check
cd core && CARGO_TARGET_DIR={keepclone}/keepclone/core/target cargo clippy --all-targets -- -D warnings
cd core && CARGO_TARGET_DIR={keepclone}/keepclone/core/target cargo test
git status --porcelain core/bindings/flutter mobile   # nothing
grep -rn "records no outcome" core/crates/keepclone-core/src core/doc   # nothing
```

## Risks

- The class read after `refusal()` consumed the error: test 5 shows it.
- F139 (in progress) edits `status.rs` and `application_sync.rs` too.
