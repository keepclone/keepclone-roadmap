# Result — B091

## Commit

```text
fix(sync): count a refused pass as a failed attempt

A pass or flush that ended in an error recorded nothing, so the status
went on reading the pass before it: a device whose every pass the
server refused, or failed on a local fault, read Healthy.

It now records its own ending: last_attempt_failed until a pass
completes, so health reads Blocked. A refusal the server answered
clears is_offline; a fault on this device leaves it as it was. No
message changes, and a refused pass still enters no activity.

Closes B091
```

Final: branch `review/B091`, one commit
fcec621716d95069694a707aadf358e7ca2a84e7 on cfd1ad4 (the executor's
ab8319c on `fix/B091-record-a-refused-pass-in-the-status`, rebased, with
the review's fixes amended in; see the log's Review).

## Summary

`SyncState` keeps an `Ending` instead of a bare `PassOutcome`:
`Finished(outcome)` from `record_pass`, or `Refused { is_offline }`
from the new `record_refusal`, which `pass()` and `flush()` call on
their `Err` arm before `refusal()` consumes the error. A refusal is
always a failed attempt; its offline flag is `false` when the server
answered (`Server`, `ServerUnavailable`, `UpgradeRequired`,
`SignedOut`, `AccountFull`) and carried over from the previous ending
for anything raised on this device. `Err(Unreachable)` records an
`Unreachable` ending. The health ladder is untouched, so a refusal
reads `Blocked` / `SyncNow`. No activity is entered.

Defaults taken, as the plan's veto table set them:

```yaml
is_offline after a refusal the server answered: cleared
is_offline after a fault on this device:         unchanged
message / binding change:                        none
health / remedy / loudness:                      Blocked / SyncNow / ADR-0032 §2 unchanged
```

## Changes

```yaml
core/crates/keepclone-core/src/application/sync.rs:
  Ending, SyncState::last_ending, record_refusal, both flag readers,
  flush()'s Err arm, record_pass; an in-crate test for the device fault
core/crates/keepclone-core/src/application.rs:
  pass()'s Err arm records the refusal; its doc comment
core/crates/keepclone-core/tests/application_sync.rs:
  a_refused_pass_leaves_the_last_attempt_as_it_found_it replaced by
  four tests (refused pass, refused flush, the next pass replaces it,
  a server-answered refusal clears offline)
core/doc/architecture/application-api.md:
  "A pass or flush refused with an error is a failed attempt" under
  the status facts; B089's refused-pass paragraph no longer says it
  records no outcome
```

## Tests

`cd core` gate on the shared target, sources touched: fmt and clippy
clean, `cargo test` 987 passed, 0 failed, 39 ignored (baseline 983).
Each load-bearing test went red under its plan mutation (log). B089's
tests unchanged and green. No Flutter gate: nothing in `mobile/` or the
bindings moved.

## Documentation

`application-api.md` updated. `messages.rs`'s `is_offline` doc is still
true and was left alone (no message change allowed).

## Follow-up

None filed. `AccountError` variants that a pass returns as `Ok(outcome)`
today (`ServerUnavailable` and the rest) are classed as server answers
in `record_refusal` and reached by no command; the review pinned their
class in-crate (`sync::tests`).
