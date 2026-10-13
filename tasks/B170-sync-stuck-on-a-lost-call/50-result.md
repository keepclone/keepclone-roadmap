# B170 result

## Commit

`fee46e69` on `fix/B170-sync-stuck-on-a-lost-call`, cut from `d7080225`
(committed under the lead's permission; the store is the lead's to
commit).

```text
fix(sync): end a sync whose network call crashes, not wait for ever

A call that panicked where the binding polled it ended its own task
and posted nothing. What waited on it waited until the app was left:
the record pass stayed in flight, every Sync now was coalesced into
it, a transfer moved nothing, and a device list or a picture's
download never answered.

The binding now catches the panic on each poll and hands the core the
lost ticket. A pass ends refused, a failed attempt on this device and
not offline, its unsent work still owed; a parked command is answered
refused, and a lost download frees its place. The panic's message is
dropped.

Closes B170
```

Steps the lead's brief took over: `roady task start` and
`roady task review` were not run, the store is not committed, and the
commit above was made by the executor with the maintainer's permission
passed on by the lead.

## Summary

- The binding (`actor.rs`) wraps each poll of a spawned call in
  `catch_unwind` (`caught`, std only, no new dependency). A call that
  panics posts `Envelope::Lost(ticket)` in place of its answer; the
  loop hands it to `Session::call_lost` and then does what it does
  after an answer: follows the calls, pushes the events, answers the
  parked. An aborted call is still dropped and posts nothing.
- The core gains `Application::call_lost(ticket)` and
  `Session::call_lost(ticket)`, routed by ticket as `arrived` is:
  - record pass: `record_cancel`, then the pass ends through the same
    path as a step that failed, with the new `AccountError::CallLost`:
    attempt recorded as this device's fault (offline left as it was),
    log line "Notes sync: failed (lost call): a call to the server
    ended without an answer" at error level, status restated,
    `PassFinished { Refused { Internal } }` last;
  - transfer: the same in the transfer's slot ("Pictures sync: …");
  - parked command (device list, revocation, picture download, and
    F152's eight key commands): entry removed, `lost_call()` reply, no
    event. A lost download frees its drawing place and puts no wait on
    the picture;
  - anything else (a cancelled pass's ticket): nothing.
- The panic's payload is dropped unread in `caught`; `call_lost` takes
  only a `u64`.

## Acceptance Criteria

```yaml
1 a record pass or transfer whose call panics ends refused at once;
  the next one starts as a new pass:
  binding: actor.rs a_record_pass_whose_call_panics_ends_refused_and_the_next_one_runs.
    Red at d7080225 (test-only change applied there first): the sink
    stayed [] for A_WHILE (5 s). Green after.
  core: application_record.rs
    a_record_pass_whose_call_is_lost_ends_refused_and_the_next_one_starts
    (one PassFinished, Refused Internal, under its own id, StatusChanged
    right before it; nothing in flight; next_pass_at = start + 5 s; the
    next SyncPass hands out a call of its own).
    application_transfer.rs
    a_transfer_whose_upload_is_lost_ends_refused_and_the_next_sends_it
    (refused, next_transfer_at named, the next transfer uploads 1 and
    the server holds the blob).
  session: tests/session.rs
    a_lost_call_ends_its_pass_and_answers_its_parked_command_refused,
    over device.session() (enrolled, opened): the link the app goes
    through (actor -> Session::call_lost -> Application::call_lost). A
    SyncPass's page and a parked Devices, both taken and reported lost:
    the pass ends Refused Internal, the list is answered Refused
    Internal through take_answers.
  mutations: record routing off in call_lost -> 3 record tests fail;
    transfer routing off -> the transfer test fails; Session::call_lost's
    Held::Open arm returning Vec::new() without the call (the
    reviewer's) -> the session test fails (no events).
  a call whose drop panics too: actor.rs
    a_call_whose_drop_panics_still_hands_back_its_answer_or_its_loss
    (caught driven directly: Some(answer) for one that answered, None
    for one that panicked). Mutation: the drop moved out of the catch
    -> the test fails (the panic escapes and the test process aborts).
2 a parked command whose call panics is answered refused; a lost
  download frees its slot:
  binding: a_parked_command_whose_call_panics_is_refused_and_the_loop_serves_on
    (Devices answered Refused Internal within A_WHILE, a keystroke after
    it answered Done). Red at d7080225 (no answer within 5 s).
  core: a_parked_command_whose_call_is_lost_is_answered_refused, over
    Devices, RevokeDevice, Passphrase and ApiKeys (the last two are F152
    parked key commands); lost_downloads_are_refused_and_free_their_places_for_the_next_picture
    (both places held, each ask refused with no event, the third
    picture's download handed out, the lost picture asked again parks
    and downloads its bytes: not put off).
  mutation: parked entry not removed -> both tests fail (calls still in
    flight; no third download handed out).
3 what the lost pass had not sent stays owed, goes on the next pass,
  stored once:
  a_push_lost_after_the_server_stored_it_is_sent_again_and_stored_once:
    the push is polled (the fake server stores it), its answer dropped,
    the ticket reported lost. queued > 0 after; the next pass completes,
    rows_of(note) has the same count as after the lost push, queued 0,
    a second device holds the note id once. Does not use
    lose_next_push_answer (as the plan asked).
  mutation: record_lost without record_cancel -> this test and the
    "next one starts" test fail.
4 a lost call reads as a failed attempt on this device, not offline,
  in the status and the log:
  a_lost_call_reads_as_a_failed_attempt_on_this_device_and_not_offline:
    last_attempt_failed, !is_offline, health Blocked; one log line,
    Error level, starting "Notes sync: failed (lost call)".
  mutations: CallLost read as Unreachable in sync.rs refused() -> fails
    on !is_offline; kind word removed from pass_log.rs -> fails, line
    read "failed (other)".
5 messages, generated binding, mobile shell unchanged:
  git diff --stat d7080225 -- application/messages.rs bindings/flutter/src/api.rs
    bindings/flutter/src/frb_generated.rs mobile keepclone-sync every
    Cargo.toml Cargo.lock sync.md: empty.
6 bindings.md says what a panicking call ends as, and why a never-ending
  call needs nothing more:
  core/doc/architecture/bindings.md, new heading "A call that panics
  ends what waits on it, refused", trap binding actor.rs and calls.rs;
  `cairn context core/bindings/flutter/src/actor.rs` lists it;
  `cairn arch check`: no findings.
7 the core gate is clean: see Tests.
```

The panic's message reaches no reply, event or log line:

- by type: `Session::call_lost(&mut self, ticket: u64)` and
  `Application::call_lost(&mut self, ticket: u64)`; the binding's only
  route into the core for a lost call carries a ticket and nothing else;
- by grep: the only handling of the payload in the diff is
  `Err(_) => Poll::Ready(None)` in `caught`; no `downcast` or payload
  read anywhere in actor.rs or keepclone-core/src;
- by test: the binding's record-pass test asserts no sink event contains
  the address the stand-in's call panics with
  (`https://notes.example.org`). This guards the binding only; the
  stand-in writes its own refusal.
- Not covered: Rust's default panic hook still prints the message to
  the process's standard error, as for every panic (see Follow-up).

The "nothing waits on it" case: a_lost_call_nothing_waits_on_writes_and_raises_nothing
(a cancelled pass's ticket: no event, status unchanged). Mutation: a
failure recorded for an unknown ticket -> fails.

## Changes

```yaml
core/bindings/flutter/src/actor.rs:
  Envelope::Lost(u64); Served::call_lost; Session's impl; after_a_call
  shared by Arrived and Lost; follow_the_calls posts Lost when caught
  answers None; caught(call) = catch_unwind per poll, and the call
  dropped inside a second catch once it resolved or panicked; Box::pin
  (not pin!, which the frb generator cannot parse); module doc; tests:
  the stand-in's held call can fall over (Release::FallOver), its
  call_lost, three new tests
core/crates/keepclone-core/src/account.rs: AccountError::CallLost
core/crates/keepclone-core/src/application/calls.rs:
  Application::call_lost; module table line; lost_call's doc
core/crates/keepclone-core/src/application/record.rs: record_lost
core/crates/keepclone-core/src/application/transfer.rs: transfer_lost
core/crates/keepclone-core/src/application/session.rs: Session::call_lost
core/crates/keepclone-core/src/application/pass_log.rs: "lost call" kind
core/crates/keepclone-core/tests/application_record.rs: 5 tests
core/crates/keepclone-core/tests/application_transfer.rs: 2 tests
core/crates/keepclone-core/tests/session.rs: 1 test
core/doc/architecture/bindings.md: the new section
core/doc/architecture/application-api.md: one paragraph under "Nor does
  it send any call", linking it
```

## Tests

```yaml
cd core && cargo fmt --check:                       clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test --no-fail-fast:  1907 passed, 0 failed,
                                        61 ignored, 107 test binaries
cairn context core/bindings/flutter/src/actor.rs:   lists the new trap
cairn arch check:                                    no findings
```

All mutations were applied one at a time, run, and reverted; the final
diff holds none of them. No device step and no codegen (as planned and
as the brief said).

## Documentation

- bindings.md: the new section (claim, routing, why not offline, payload
  dropped, needs unwinding, why no outer time limit, a panic inside a
  command is the thread's case, shared-pool risk, F099 needs the same).
- application-api.md: `call_lost` beside `arrived`.
- sync.md left alone: re-read after B162 landed; nothing in it became
  false (see the log).

## Follow-up

- Noticed: the default panic hook prints a panic's message to standard
  error. On Android that is not logcat by default and not the person's
  log, so no rule is broken today; a shell that ever routes standard
  error into a shared log would carry it. Not filed.
- The browser's worker (F099) needs the same catch; the trap says so.
