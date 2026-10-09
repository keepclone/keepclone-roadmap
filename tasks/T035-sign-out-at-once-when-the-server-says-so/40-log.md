# Log

- 2026-10-09 lead: prepared with no signal, readied. V1 (drop in the same answer, "document the delay" rejected) is the lead's decision, open to veto. Depends on T033; core slot after T033 and T031 (shared session.rs, tests/session.rs, application-api.md, the generated binding).

- 2026-10-09 lead: started in agent3 from 26e11664 while T031 executes in agent2; whichever lands second rebases and regenerates the binding.

## Execution (agent3, branch fix/T035-sign-out-at-once-when-the-server-says-so from 26e11664)

Assumptions, checked against 26e11664 before the first edit:

```yaml
T033 landed:            held — Account::close_open_notes loops every
                        open note and returns the first refusal after
                        (account/notes.rs:422-430)
Opened built once:      held — session.rs `open` is the only builder;
                        bindings/flutter/examples/second_device.rs only
                        matches it
only Open sends the token among the session's own commands:
                        held — dispatch_now: SignOut goes through
                        closing + enrolment.sign_out, no call
Lifecycle delegated:    held — the `other =>` arm of dispatch_now
FakeSecureStore:        held — refuse_with refuses every call, removal
                        included; refuse_writing counts a removal as a
                        read
mobile tests:           held — no fake answers PhaseChanged { Open }
                        after Opened { signedOut };
                        opening_screen_test "a bootstrap that ended
                        signed out is still not a failure" passes
Opened's doc in Dart:   held — third_party/.../application/messages.dart
```

Red on the unchanged tree (the four new claims, `cargo test -p
keepclone-core --test session`, before the session.rs change):

```text
a_bootstrap_that_ended_signed_out_drops_with_the_cause_at_once
  assertion `left == right` failed: one move, and none to Open
    left: [PhaseChanged { phase: Open }]
   right: [PhaseChanged { phase: NoAccount { cause: Some(SignedOut) } }]
an_open_over_a_recorded_refusal_drops_without_asking_the_server
  Status was answered: health Healthy, loudness Calm, remedy None,
  account_state SignedOut — the "Everything is synced" of the abstract
the_servers_drop_lands_although_the_keychain_keeps_the_token
  Status was answered: health Blocked, remedy SyncNow,
  account_state SignedOut
the_servers_drop_lands_although_an_open_note_will_not_seal
  Status was answered: account_state Ok, has_undelivered_work true
test result: FAILED. 49 passed; 4 failed
```

Each of the last three fails at its `Status` read, which comes before
its asserts: the old code answered a status there, so the phase had
not moved.

- The test of an `Open` over an engine record of the refusal arranges
  the record by putting the token back after a pass's drop: with the
  drop now removing the token, that is the state a refused removal
  leaves, and a test that needs no broken keychain for it. "Not
  asked" is `server.requests()` empty after `clear_requests()`, with
  the server answering normally — a pass that asked would complete.
- The seal test drives the drop by a refused account call
  (`Passphrase` over a revoked token), not a pass: a pass writes the
  open note's row too, and the trigger that refuses the seal would end
  the pass with an error before its 401. It sits beside T033's
  refused-sign-out test, which it is the counterpart of, rather than
  among the drop's tests: its helpers live there.
- The drop and the sign-out share `closing`, which takes a `Leaving`
  (`Asked`, `Dropped`); the one difference is whether a refused
  `close_every_editor` keeps the account open. T033's doc on `closed`
  stays as written: `closed` only ever closes as `Asked`.
- Regenerated binding: the two doc comments, and `AccountState` in
  Dart laid out one variant per line because its last variant now has
  a doc. A second run left all nine generated files' md5 the same.

- 2026-10-09 lead: executor tip fb6d6899, one commit over 26e11664; no signal. Waits for T031 (in review in agent2) to land, then rebases (shared messages.rs doc comments, tests/session.rs, application-api.md, the generated Dart) and is reviewed.

- 2026-10-09 lead: rebased onto 100a68b7 (main after T031) with no textual conflict, tip 118a59ad; the generated Dart was merged textually, so the review regenerates the binding and treats a difference as a finding. Reviewed at 118a59ad in agent3, detached at the tip (agent2 takes T038; the branch ref stays).

- 2026-10-09 lead, review round 1: exit accept, 0 blocking, 1 non-blocking finding (three passages say the next Open drops "from the engine's record"; that holds only when a pass met the 401, not an account call), no RFC; the reviewer ran every probe itself, the binding regenerates clean after the rebase. The lead sends the finding back as a doc fold-in for a re-check.

## Review round 1

- Finding (three passages say the next `Open` drops "from the engine's
  record"): reworded in `application-api.md` ("The server's drop always
  lands"), `account.md` and the doc on
  `the_server_signed_this_device_out`. Each now says a pass records the
  refusal and an account call does not (`account/keys.rs` turns its 401
  into `AccountError::SignedOut`), so after an account call the next
  `Open` drops on the server's 401 online and opens the account offline.
  `account.md` now says the refused seal in its own sentence, since a
  refused seal leaves no token behind.
- The same claim stood in two more places, reworded too: the
  `account_state` paragraph of the Status section listed "a refused
  call" among the answers that record the state, and the doc on
  `AccountState::SignedOut` said the record ends an open over any token
  that outlived the drop. That doc reaches the Dart, so the binding was
  regenerated: one comment changed, and a second run left the md5 of
  every generated file the same. The inline comment in the drop said
  "the next open removes it", which is now "the next drop removes it".
- Commit 4afd7c60 over 118a59ad. Checks: `cargo fmt --check` clean,
  `cargo clippy --all-targets -- -D warnings` clean, `cargo test -p
  keepclone-core --test session` 53 passed, `cairn arch check` no
  findings, `fvm flutter analyze` no issues.

- 2026-10-09 lead, review round 2: exit accept, 0 findings, 1 nit (in the result under Noticed), no RFC; the reviewer regenerated the binding clean and re-ran the session tests, analyze and the arch check. Tip 4afd7c60, two commits over 100a68b7.

- 2026-10-09 lead: rebased onto 8ce89dee (main after T038) with no conflict; tip 630c580d. After the rebase: cargo fmt clean, clippy clean, cargo test 1725 passed 0 failed, the binding regenerates with no change, dart format 0 changed, flutter analyze clean, flutter test +2043 all passed, cairn arch check no findings. Accepted.
