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

## Review

Fresh reviewer, branch `review/B091`: ab8319c rebased onto cfd1ad4
(mobile only, no conflict), fixes amended in, one commit fcec621.

### Seams

```yaml
record_refusal callers:   pass() Err arm, flush() Err arm; nothing else
errors reaching it:       Server (418, unreadable answer), Storage, Record,
                          RecordDeleted, OutOfBounds (refresh), via
                          From<SyncError> and refresh_after
dead arms today:          Unreachable, ServerUnavailable, UpgradeRequired,
                          SignedOut, AccountFull: a pass answers them as
                          Ok(outcome); no command reaches them
readers:                  last_attempt_failed / is_offline in sync.rs;
                          status.rs attempt_failed / went_offline unchanged,
                          they only ever see Finished(outcome)
health:                   health_of puts Broken above Blocked, so a refusal
                          reads at least Blocked, not always Blocked
```

### Gate (sources touched, shared target)

```text
before fixes: fmt clean, clippy clean, cargo test 987 passed, 0 failed, 39 ignored
after fixes:  fmt clean, clippy clean, cargo test 989 passed, 0 failed, 39 ignored
bindings/flutter, mobile: nothing; "records no outcome": nothing
```

### Mutations (each run, then restored)

```text
1  drop record_refusal in pass()        RED a_refused_pass_after_a_completed_one_reads_as_a_failed_attempt,
                                            a_refusal_the_server_answered_says_the_device_is_not_offline
2  drop record_refusal in flush()       RED a_refused_flush_reads_as_a_failed_attempt
3  refusal outlives record_pass         RED the_next_pass_replaces_what_a_refused_pass_recorded
4  device class clears offline          RED sync::tests::a_fault_on_this_device_leaves_offline_as_it_found_it (only)
5  server class read as device          RED a_refusal_the_server_answered_says_the_device_is_not_offline,
                                            sync::tests::every_answer_from_the_server_says_the_device_is_not_offline
6  record_pass on the Err path          RED a_refused_pass_enters_no_activity (B089)
7  Refused reads as not failed          RED four integration tests and both in-crate ones
8  SignedOut dropped to the device arm  RED sync::tests::every_answer_from_the_server_... (survived before review)
9  Err(Unreachable) to the device arm   RED sync::tests::an_unreachable_server_as_an_error_reads_offline (survived before review)
```

### Changes

- `a_pass_refused_at_its_push` asserts the pass was refused. Every test
  built on it (six callers; test 1 ignored the reply) now fails if
  nothing was owed. `a_refused_pass` drops its own copy of the check.
- Two in-crate tests pin the classes no command reaches: every
  server-answered variant clears offline, and `Err(Unreachable)` reads
  offline. Mutations 8 and 9 survived without them.
- `application-api.md`: "health `Blocked`" became "at least `Blocked`"
  in both paragraphs, since `Broken` outranks it.
- Commit message unchanged: the reasons did not move.
