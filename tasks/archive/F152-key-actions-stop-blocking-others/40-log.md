
# Log — F152

- 2026-10-13 prepared from main 0119513b under a lead. The lead took V4 (an edit to ADR-0038's list of parked commands) out: an ADR changes only on the maintainer's word, and the sentence states a rule the key calls fall under, so it stays true unedited. components set to core, mobile (the shell's off-lane list changes).

## Execution (branch feat/F152-key-actions-stop-blocking-others, from ce7a63db)

- Under a lead: the lead took over the status changes (no `roady task
  start` or `review`), the store commit, and gave the commit permission
  for the worked repository. The device step is left to the maintainer
  (no phone this session; the emulator held by another task).
- Assumptions, checked at ce7a63db before the first edit:
  - A1 held: `session.rs` `parks()` named the three, every other command
    went to `dispatch_now`.
  - A2 held: `account_request` and `answered` at `keys.rs:247-270`.
  - A3 held, with one more place than listed: besides
    `_answeredByItsCall` and `_besideTheOrder`, the test
    `withholding_core_test.dart` ("nothing waits for an answer beside the
    order") named the three in its own `withholds` predicate. It now
    reads the shared predicate.
  - A4 held: every caller awaits the reply first (`passphrase_screen`
    `_load`/`_save`/`_remove`, `account_screen` `_load` and the repair,
    `devices_screen` `_load`/`_revokeKey`/`_keyForANewDevice`,
    `offer_recovery_kit`, `show_recovery_kit`). `CoreAccount.mintApiKey`
    has no caller in `lib/`.
  - A5 held: only `session.rs`, `live_session.rs` (and `lifecycle.rs`)
    send the eight as a `Command`.
  - A6 did not hold as written: the fixture's fake server holds key
    material, but `TwoDevices`' devices carry a token (`device-token`)
    the fake server never enrolled, so every account call answers 401.
    The measurement enrols an account of its own on a fresh fake server
    (an in-file in-memory secret store and `Enrolment`) and times the
    step through the application, as the plan's main line asks. A first
    try declared `mod support;` for its `FakeSecureStore`; clippy's
    `duplicate_mod` refuses it, because `two_devices.rs` and
    `support/mod.rs` both load the same `temporary_database.rs`.
- D2 taken further than the plan's wording: `Application::serve` reads
  `parks` too (it answers `dispatch_now` for whatever `parks` does not
  name), so there is no second list of parked arms to drift. A
  lifecycle command routed past it now meets `not_a_write`'s refusal,
  not a silent hold, and its reply tests see it; since review round 1
  the trap in `application-api.md` and the doc on `parks` say so.
- `lifecycle_call` first returned `Result<(Request, Step), Reply>`;
  clippy's `result_large_err` refuses a `Reply` in an `Err`. It answers
  the same `Next` the answers do instead.
- `Account::send` and devices.rs's `revoke` went: every caller now
  builds the request and reads the answer through the halves. The key
  revocation reuses `revoke_answered` (a 404 is `false`, as before).
- The clippy line was not run on the base before the first edit (only
  fmt, test, analyze and flutter test were); the final run is clean.
- 2026-10-13 review round 1 at 170031f0: exit back, 1 finding (application-api.md trap and the parks doc in calls.rs describe a silent hold that the code no longer has: a command left out of parks is refused Internal "wrong half" since Application::serve routes by the list too; fix: reword to the real case, a network command written as an awaiting arm inside dispatch_now), 1 nit (a 127-column line about application-api.md:2981), no RFC; the reviewer ran its own probes (every mutation caught; the five new tests red at the base). The changes beyond the plan judged good; A6's in-file Keychain unavoidable (duplicate_mod).

## Review round 1

- Finding: the trap (now "A command whose work is a call goes in
  `parks`, never in `dispatch_now`"), the paragraph that names `parks`
  in "What this module does not own", and the doc on `parks` in
  `calls.rs` now state the real case: a network command written as an
  awaiting `dispatch_now` arm holds the core unseen; a parked command
  left out of `parks` is refused `Internal` and its tests see it. The
  shell half is unchanged. `cairn context` lists the trap for
  `calls.rs`, `session.rs` and `core_client.dart`. The execution entry's
  line about the trap is corrected in place, at the lead's word.
- Nit: the 127-column line rewrapped.
- Rebased onto c5a6880a (B046), no conflicts; folded into one commit,
  d4d93c9b. Main changed `session.rs`, so the live rows ran again.
- Counts after the rebase: cargo test 1894 passed / 0 failed / 61
  ignored; flutter test 2282 passed; clippy, fmt, analyze, dart format,
  adr check, arch check clean; measurement row 17 passed (93 / 184 /
  94 ms); live_account 6, live_session 2.
- 2026-10-13 review round 2 at d4d93c9b: exit accept, 0 findings, no RFC; the reviewer read the reworded trap against the code, range-diffed the rebase and ran the gates itself (1894 passed, 0 failed, 61 ignored; flutter 2282). The phone measurement stays a step for the maintainer in 50-result.md.
