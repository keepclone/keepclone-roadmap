# Result — F152

## Commit

On branch `feat/F152-key-actions-stop-blocking-others`, rebased onto
`c5a6880a` (B046) with no conflicts and committed as `d4d93c9b`, one
commit, under the lead's permission:

```text
feat(sync): let other actions run while a passphrase or key action waits

The eight account commands on the passphrase, the repair, the recovery
kit and the API keys held the core across their call to the server, so
the scheduled sync and a note opened right after waited a round trip,
10 s and more on a dead route. Each is now parked on its call as the
device list is, and the shell sends them beside its ordered lane. The
Argon2id work between a passphrase change's two calls still runs on
the core's thread; it is measured and recorded.

Closes F152
```

## Steps the lead took over

- No `roady task start` / `roady task review`, and nothing committed in
  the store: the lead commits the log and this file.
- The commit in the worked repository was made here, with the
  permission the lead passed on.
- The phone measurement is a step for the maintainer (below).

## Summary

- **Core.** The eight commands (`Passphrase`, `SetPassphrase`,
  `RemovePassphrase`, `RestoreKeys`, `RecoveryKit`, `ApiKeys`,
  `MintApiKey`, `RevokeApiKey`) answer `Later` and wait at the network.
  `lifecycle.rs` makes each one's first call and turns each answer into
  the reply or a second call; `SetPassphrase` and `RemovePassphrase`
  read the key material, then write it rewrapped under a new ticket, as
  `RevokeDevice` does. The secrets wait as `SecretString`; the opened
  keyring is never parked.
- **One list.** `calls::parks` names every parked command;
  `Session::serve` and `Application::serve` both route by it. The
  lifecycle arm left `dispatch_now`, so a parked command left out of
  the list is refused `Internal` ("dispatched to the wrong half") and
  its reply tests see it.
- **Account.** Request and answer halves beside the async methods, which
  keep their signatures and now drive the halves (V6). `Account::send`
  and the private `revoke` went with their last callers.
- **Shell.** `answeredByItsCall` in `lib/core/core_client.dart` is the
  one list of eleven; `BridgeCoreClient` and the test seam
  `WithholdingCore` both read it.
- **Measurement.** `what_a_command_waits_behind_a_passphrase_change` in
  `keystroke_over_a_session.rs` times the step between a passphrase
  change's calls.
- No message, `api.rs` or binding change; no regeneration; no ADR edit.

Where to look first: `application/lifecycle.rs` (new shape),
`application/calls.rs` (`parks`, `park_command`, the `Lifecycle` arm of
`command_arrived`), `account/keys.rs`.

## Acceptance Criteria

1. **Each of the eight is parked in F151's shape; other commands are
   answered while its call is out; replies and refusals unchanged.**
   - `tests/session.rs`,
     `an_edit_is_answered_while_a_passphrase_or_key_commands_call_is_out`:
     all eight answer `Later` through `Session::serve`; an `Edit` to an
     open note is answered while each call is out; each reply is the
     one it gave before (`Passphrase { set }`, `Done`, `KeysRestored`,
     `RecoveryKit`, `ApiKeys`, `ApiKeyMinted`, `Done`).
   - `setting_or_removing_a_passphrase_lets_an_edit_through_at_each_call`:
     two calls each, an edit through at both, the write reaches the
     server.
   - `two_key_commands_out_at_once_each_answer_under_their_own_id`,
     `a_parked_key_command_refused_for_the_token_signs_this_device_out`
     (a 401 moves the phase to `NoAccount { SignedOut }`, the token
     alone goes), `a_sign_out_while_a_passphrase_is_out_answers_it_and_writes_nothing`
     (V7: `Refused { NoAccount }`, the late read makes no write, key
     material untouched).
   - Refusals unchanged: every existing test in `session.rs`,
     `account_keys.rs`, `live_session.rs` and `live_account.rs` is
     unedited and green, and `session.rs`'s now go through the parked
     path (`SecretRequired`, `WrongSecret`, `NoKeyMaterial`,
     `NoSuchApiKey`, `SignedOut`).
   - Can fail: all five new tests fail at the base source (`src/`
     restored to `ce7a63db`, tests kept): "answered at once, holding the
     core across its call" and the like, 59 passed / 5 failed. Mutation
     A, `parks` without the lifecycle group: 14 fail (the five new and
     nine existing key tests, which meet `not_a_write`). Mutation B, the
     second call dropped (`Next::Call` answered `Done`): the two
     load-bearing tests and three existing passphrase tests fail.
     Mutation C, `refuse_parked` left out of `let_go`: the new sign-out
     test and F151's device-list one fail.
2. **The shell sends the eight beside its lane.**
   `test/core/core_client_test.dart`: the three loops ("it waits for the
   commands before it", "nothing after it waits for its answer", "a
   command answered by its own call waits for it as well") run over all
   eleven commands. `test/core/withholding_core_test.dart` ("nothing
   waits for an answer beside the order") holds by the shared predicate
   and includes `Passphrase` and `RevokeApiKey`. Can fail: with the
   predicate cut back to the three, "nothing after it waits for its
   answer" fails (`Command.passphrase() holds nothing`: dispatched
   `[1]`, expected `[1, 2]`) and so does the withholding test.
3. **A session-level test holds one key command's call and shows an
   `Edit` answered meanwhile, red before the change.** Criterion 1's
   first test; red at the base as above.
4. **The Argon2id work is out of scope, with figures from the host and a
   phone.** Recorded in `core/doc/architecture/application-api.md`,
   "What a passphrase's stretch holds". Host, release, median of 3:
   setting the first passphrase 94 ms (1 stretch), replacing one
   179 ms (2), removing one 90 ms (1). **Phone: not measured** (no
   device this session). The binary cross-builds through the `cargo ndk`
   row (below); the run is the maintainer's step under "Device check",
   and its figure goes into the same yaml block.
5. **`application-api.md` names the key commands among the parked
   ones; ADR-0038 not edited.** "What this module does not own": the
   key commands left the list of commands held to their end and joined
   the parked list; `git diff ce7a63db -- doc/adr` is empty.
6. **Gates clean; no message change.** All lines below pass;
   `git diff c5a6880a --stat` touches no `messages.rs`, `api.rs`,
   `frb_generated` or package file.

## Changes

```yaml
core/crates/keepclone-core/src/account/keys.rs:
  key material read, passphrase set/removed requests, the write's
  answer, the repair's request and answer, the kit around a mint;
  the async methods drive them; Account::send removed
core/crates/keepclone-core/src/account/devices.rs:
  API key list, mint and revoke halves; the key revoke reads its answer
  through revoke_answered; the private revoke removed
core/crates/keepclone-core/src/application/lifecycle.rs:
  Step (where a parked lifecycle command is), Next, lifecycle_call,
  lifecycle_arrived; the refusal mapping kept; no async arm
core/crates/keepclone-core/src/application/calls.rs:
  parks (the one list), serve routes by it, park_command,
  Waiting::Lifecycle and its arm in command_arrived (repark for the
  write)
core/crates/keepclone-core/src/application/session.rs:
  reads calls::parks; its own list removed
core/crates/keepclone-core/src/application.rs:
  dispatch_now without the lifecycle arm; its doc and the module index
core/bindings/flutter/src/actor.rs: module doc only
core/crates/keepclone-core/tests/session.rs: five tests appended
core/crates/keepclone-core/tests/keystroke_over_a_session.rs:
  the measurement, with an in-file secret store and an enrolled account
mobile/lib/core/core_client.dart: answeredByItsCall, and send's doc
mobile/lib/core/bridge_core_client.dart: reads it; docs
mobile/test/support/withholding_core.dart: reads it; doc
mobile/test/core/core_client_test.dart: the loops over all eleven
mobile/test/core/withholding_core_test.dart: holds by the predicate
```

## Tests

At `d4d93c9b`, after the rebase onto `c5a6880a`:

```yaml
cd core && cargo fmt --check:             clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test --no-fail-fast:     1894 passed, 0 failed, 61 ignored
                                          (before the rebase: 1886 / 0 / 61;
                                          base ce7a63db: 1881 / 0 / 60)
measurement row (release, --ignored):     see "Measurement row" below
cd mobile && fvm dart format .:           0 changed
cd mobile && fvm flutter analyze:         No issues found
cd mobile && fvm flutter test:            2282 passed (2275 before the
                                          rebase, as at ce7a63db; the
                                          changed tests loop inside)
cairn adr check:                          no findings
cairn arch check:                         no findings (with the trap)
live (own stack keepclone-f152 on :8152, torn down after; run again
  after the rebase, which brought B046's session.rs change):
  KEEPCLONE_SERVER_URL=http://localhost:8152 cargo test -p keepclone-core
    --test live_account --test live_session -- --ignored
                                          6 passed + 2 passed
cargo ndk -t arm64-v8a test --release -p keepclone-core
  --test keystroke_over_a_session --no-run: builds
  (target/aarch64-linux-android/release/deps/keystroke_over_a_session-b9c043a5bc5208c9)
```

The clippy line was not run on the base before the first edit; the
other baselines were.

### Measurement row

`cd core && cargo test --release -p keepclone-core --test
keystroke_over_a_session -- --ignored --nocapture --test-threads=1`:
17 passed (the three guards included), 329 s after the rebase. The
new measurement in that run: 93 / 184 / 94 ms (before the rebase
96 / 192 / 95 ms; run alone, 94 / 179 / 90 ms, the figures recorded in
the doc). The other
measurements' figures were not compared or recorded: this task changes
nothing they time.

## Device check

For the maintainer, on a phone (`adb devices` gives the serial). From
the repository root, with `ANDROID_NDK_HOME` set to the NDK
`flutter.ndkVersion` names:

```sh
cd core && cargo ndk -t arm64-v8a test --release -p keepclone-core --test keystroke_over_a_session --no-run
ls -t target/aarch64-linux-android/release/deps/keystroke_over_a_session-*
adb -s <serial> push target/aarch64-linux-android/release/deps/keystroke_over_a_session-<hash> /data/local/tmp/keystroke_over_a_session
adb -s <serial> shell chmod 755 /data/local/tmp/keystroke_over_a_session
adb -s <serial> shell env TMPDIR=/data/local/tmp /data/local/tmp/keystroke_over_a_session what_a_command_waits_behind_a_passphrase_change --ignored --exact --nocapture --test-threads=1
adb -s <serial> shell rm /data/local/tmp/keystroke_over_a_session
```

It prints three lines (first, replace, remove, ms). They go into the
`phone` entry of the yaml block under "What a passphrase's stretch
holds" in `core/doc/architecture/application-api.md`. If the
replacing line is past a second or so, the lead decides whether moving
the stretch off the core's thread (V1's alternative) becomes a task.

## Documentation

- `core/doc/architecture/application-api.md`: the parked list and the
  held list in "What this module does not own"; the two calls and the
  sign-out between them; a trap, "A command whose work is a call goes
  in `parks`, never in `dispatch_now`" (binds `calls.rs`, `session.rs`,
  `core_client.dart`): an awaiting `dispatch_now` arm holds the core
  unseen, a parked command left out of `parks` is refused `Internal`;
  "What a passphrase's stretch holds" with the
  host figures; the Devices section; the `lifecycle.rs` code row.
- `core/doc/architecture/bindings.md`: the loop's parked list, the
  shell's off-lane list, "the three beside the lane" (twice).
- `core/doc/architecture/attachments.md`: the other parked commands.
- `core/doc/slices/application/application.md`: the `calls.rs` and
  `lifecycle.rs` rows.
- `doc/toolbox.md`: the measurement row names the new measurement.
- Left alone: ADR-0038 (V4), the design note, and `doc/encryption.md`'s
  "no phone has measured" sentence (no phone figure yet).

## Follow-up

- The phone figure (Device check above).

## Noticed

- `CoreAccount.mintApiKey` in `mobile/lib/core/core_account.dart` has
  no caller in `lib/`.
