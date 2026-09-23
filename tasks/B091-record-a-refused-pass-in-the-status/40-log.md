# Log — B091

## Plan against 09c7c8f

Cut from 09c7c8f, not the plan's c79ead4. The plan holds; only line
references drifted:

```yaml
application.rs pass():              247-270 → 238-271 (record on Ok only, as planned)
application/sync.rs flush():        230-241 → unchanged
application/sync.rs both flags:     77-85   → 76-85
application/status.rs predicates:   345-352 → 361-368 (attempt_failed, went_offline)
application/status.rs health:       59-70   → unchanged
tests/application_sync.rs old test: 1037    → 1114
```

F139's changes to status.rs did not touch the predicates or
`status_over`'s reading of the two flags, so `status.rs` needed no edit.

## Baseline (09c7c8f, sources touched, shared target)

```text
cargo fmt --check                         clean
cargo clippy --all-targets -D warnings    clean
cargo test                                983 passed, 0 failed, 39 ignored
git status --porcelain bindings, mobile   nothing
grep "records no outcome"                 application.rs:245, application-api.md:1165
```

## During

- The first draft of test 5 and of the second pass in test 3 had
  nothing owed, so the 418 push never happened, the pass completed, and
  the test read the wrong reason. Each refused pass now creates a note
  first and asserts `Refused` (`a_refused_pass`).
- `ServerUnavailable` / `UpgradeRequired` / `SignedOut` / `AccountFull`
  as `Err` count as the server answering, as the plan's class said; in
  practice a pass returns them as `Ok(outcome)`, so only `Server(_)`
  is exercised by a test.

## Mutations (each red, then restored)

```text
1 drop record_refusal in pass()          → a_refused_pass_after_a_completed_one_reads_as_a_failed_attempt,
                                           a_refusal_the_server_answered_says_the_device_is_not_offline
2 drop record_refusal in flush()         → a_refused_flush_reads_as_a_failed_attempt
3 refusal outlives record_pass           → the_next_pass_replaces_what_a_refused_pass_recorded
4 device class clears offline            → sync::tests::a_fault_on_this_device_leaves_offline_as_it_found_it
5 server class read as device            → a_refusal_the_server_answered_says_the_device_is_not_offline
6 record_pass on the Err path            → a_refused_pass_enters_no_activity
```

## Gate after

```text
cargo fmt --check                         clean
cargo clippy --all-targets -D warnings    clean
cargo test                                987 passed, 0 failed, 39 ignored (+3 integration, +1 lib)
git status --porcelain bindings, mobile   nothing
grep "records no outcome"                 nothing
```

Status left as the lead set it: this session ran no roady write, so
`roady task review B091` is the lead's step.
