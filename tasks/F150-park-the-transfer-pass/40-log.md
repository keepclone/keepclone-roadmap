# F150 log

## Baseline (2026-09-26, branch `feat/F150-park-the-transfer-pass` at `2ad2b39b`)

`main` is `2ad2b39b`; B144, T027 and D022 have landed (ADR-0038 carries
the 2026-09-26 revision with r8 and r9). Every cargo line ran with the
shared target and every source touched first.

```yaml
cargo fmt --check:                        clean
cargo clippy --all-targets -D warnings:   clean
cargo test --no-fail-fast:                1297 passed, 0 failed, 49 ignored
git diff main -- keepclone-sync/tests/attachments.rs:  empty
grep TransferFinished (core/crates, api.rs, mobile/lib, mobile/test):
  10 hits: application/sync.rs:385, messages.rs:595, session.rs:471,
  core_sync.dart:22, tests application_sync.rs (220, 2018, 2151),
  application_index.rs:145, session.rs:854,
  keystroke_over_a_session.rs:660
grep "block_on(dispatched)" actor.rs:      1 hit (237)
grep PassEnded::Cancelled application/:    nothing
codegen, then git status --porcelain core/bindings/flutter mobile/packages:
                                          0 lines
fvm dart format . (mobile):               nothing changed
fvm flutter analyze (mobile):             No issues found
fvm flutter test (mobile):                +1592, all passed
cairn context application/sync.rs:        the activity trap is titled
                                          "The activity is reported after
                                          the pass, not during it"
cairn adr check:                          no findings
cairn arch check:                         10 notices (unused may_depend_on),
                                          no errors
live_attachments:                         not run at the base (needs the
                                          task's own backend; run in C)
```

`application_index.rs:145` is a `TransferFinished` reader the plan's
file list does not name; it is a test and changes with the others.

## Decisions taken before the first edit

```yaml
maintainer (2026-09-26):
  D1: option (2), the transfer as sans-IO steps; the request a 'static
      future owning a clone of the Http port and the Request; the
      session a plain &mut on the actor loop
  D2-D6: the plan's defaults stand, message change as planned
  ADR-0038: this task writes the Revisions entry settling "Not settled
      here", on the maintainer's word; no other ADR changes
```

## Phase A handoff (tip `fa6d34f6`)

```yaml
green:
  cargo clippy --all-targets -D warnings: clean
  cargo test -p keepclone-sync:  every binary green; tests/attachments.rs
                                 45 passed, unedited; request_bounds 8
  cargo test (whole core):       1300 passed, 0 failed, 49 ignored; the
                                 keepclone-core doctest target failed to
                                 build only because phase B's new module
                                 was being written while it compiled —
                                 the commit holds the sync crate alone
decided_here (me):
  - the answer step uses the clock reading taken when the request was
    built (Out::Upload/Download sent_at) for a 410's remembered_at, a
    stored download and a wait's start, as the held pass did with its
    `now` before the await; only the stall's put-off reads the clock
    after the call, as before
  - transfer_answer with no pass waiting is a new
    SyncError::NoTransferInFlight rather than a silent Ok
  - RequestBounds gains slowest_upload_bytes_per_second; headers_for
    takes the body length; a rate of 0 grows nothing (the request_bounds
    test uses that for the fixed-bound contrast)
  - the storage read after a 507 is its own call: 507 marks the cursor
    in the answer step, and the pass's budget and the account-full
    check run after the storage read's answer, as they did after
    record_account_full returned
```

## Phase B handoff (tip `82c459b6`)

```yaml
green:
  cargo fmt --check / clippy --all-targets -D warnings: clean
  cargo test (whole core):  1317 passed, 0 failed, 49 ignored
                            (+3 request_bounds, +13 application_transfer,
                             +1 session, +3 actor)
  codegen: regenerated; the bare-name collision check prints nothing
  mobile: dart format no change, analyze clean (the app and the
          package), flutter test +1593 all passed
decided_here (me):
  - the parked-path API: Application/Session take_call() -> Call (a
    'static future owning a clone of the Http port and the Request),
    arrived(Arrival) -> events, call_in_flight() -> ticket. Tickets
    come from one process-wide counter, so a call sent before a
    sign-out cannot be taken for the next account's
  - application/transfer.rs is a new module (the parked pass); the
    slice page lists it (phase C)
  - the actor's loop is generic over a Served trait so the loop is
    proved over a stand-in whose call the test holds (the plan's
    accepted split, risk actor_test_needs_an_account); the session's
    held tests are at the Application over TwoDevices, and the
    Session-only claims (signed out at a step, sign-out cancelling)
    in tests/session.rs
  - the cancelled pass's PassFinished is the last event of the
    lifecycle command, after the flush's status; on sign-out it comes
    before PhaseChanged
  - activity per step (D6): a step that stored an upload latches
    Uploading, one that landed a picture Downloading; an upload out is
    Uploading. application_sync's "a refused transfer ... enters no
    activity" test contradicted D6 and now pins the per-step rule
  - two application_sync tests counted one StatusChanged / found the
    first StatusChanged after the view and note events; per-step events
    (D6) give one per step, so they now find the status after the
    step's own events
  - the Dart seam change (core_sync.dart, the clock test, the clock's
    doc comment) rides in this commit: the regenerated vocabulary has
    no Reply_TransferFinished, so the shell does not compile without it
shown_red:
  - the actor's load-bearing test run once against a stand-in whose
    TransferPass awaited its call inside dispatch (the held shape):
    the Accepted never came within the bound, left None. Reverted
found_by_existing_guard:
  - tests/vocabulary_stubs.rs failed until PassEnded had its
    #[frb(non_opaque)] stub in src/third_party/.../messages.rs
```

## Phase C handoff (tip `cfc748cc`)

```yaml
green:
  cargo fmt --check / clippy -D warnings: clean
  cargo test (whole core): 1317 passed, 0 failed, 51 ignored
  mobile: format no change, analyze clean, flutter test +1593
  codegen after the last commit: 0 lines moved
  the four greps, cairn adr check, cairn arch check (the 10 base
  notices), cairn context sync.rs (the trap names the record pass)
  live against keepclone-f150 on :8150: live_attachments 4/4, the
  parked path included; live_sync, live_convergence, live_account,
  live_session all green; torn down with -v
  tool/measure (release, :8150): 4 passed
decided_here (me):
  - live_attachments' parked test drives two Sessions (Start, Open,
    TransferPass, take_call, arrived) with each call spawned on a
    LocalSet, so the request is on the wire while the keystroke is
    served
  - the measurement's "before" is the same work on this branch (the
    whole pass with its calls), not a build of 2b5d1bd; the bridge's
    "before" is the upload's own Accepted -> PassFinished time, which
    a held pass made every keystroke behind it wait
  - to run tool/measure as the toolbox spells it, a symlink
    core/target -> the shared target stood in this worktree for the
    run (the second device's path is fixed relative to the worktree);
    removed after
  - the ADR-0038 Revisions entry records the settled question and the
    rejected cell, and the cell is added to alternatives, since the
    prose now argues against it; no rationale claim changed
deviations:
  - the dead pooled connection's pool_idle_timeout (optional in the
    description) was not shortened; the longer wait is said in
    sync.md and filed as a finding
  - one heredoc ran by mistake for the first commit's message; the
    commit was reworded with --amend -F before anything else
```

Tip at the end of execution: `cfc748cc`.

## Rebase onto `d4517683` (B155), at the coordinator's word

```yaml
rebase: git rebase d4517683, no conflicts; the series is now
  653c1b47 refactor, 92d18c9a feat, 0afa75b0 doc (tip)
seam_check:
  application-api.md: B155 edited the editor section (hunks at 734 and
    803); this task's edits are in the vocabulary, the schedule, the
    status, the tick, the events, "not own", the tests and the session.
    Disjoint; no conflict markers; both sets present
  editor.rs floor: the transfer path reaches it only through
    changed_notes -> forget_reset_views, which now renews a reset note's
    log at the floor. A transfer step pulls nothing, so it resets no
    note; the call is safe whatever it drains. Sign-out's cancel runs
    before closed() -> close_every_editor (now retire_all); the two do
    not meet. Nothing to change
  keepclone-sync: untouched by B155, so the live check was not rerun
gate after the rebase (agent2 target, every source touched):
  fmt --check, clippy -D warnings: clean
  cargo test: 1322 passed, 0 failed, 51 ignored (1317 + B155's 5)
  attachments.rs diff against d4517683: empty; the three greps as before
  codegen: 0 lines moved, tree clean
  mobile: format no change, analyze clean, +1593 all passed
  cairn adr check no findings; arch check the 10 base notices; the
    activity trap names the record pass
```

Tip: `0afa75b0`, base `d4517683`.

