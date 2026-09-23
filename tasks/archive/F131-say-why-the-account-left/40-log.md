# F131 — log

## Setup

- Branch `feat/F131-say-why-the-account-left`, cut at 43350c6 (main at
  the time), not at d9e5509 the plan was written against. The rebase
  notes held: `messages.rs` already carried B068's, F125's and F128's
  additions, and none of them touches `Phase`.
- V1–V10 taken as written (the orchestrator's instruction for this run):
  shape A, one cause `SignedOut`, none for an own sign-out, the cause
  derived from state, the shell's sentence in scope, B060 closed here,
  T035 and B069 not folded in.

## Baseline (untouched tree, 43350c6)

```yaml
cargo fmt --check:                  clean
cargo clippy --all-targets -D warnings: clean
cargo test:                         930 passed, 0 failed
fvm dart format .:                  172 files, 0 changed
fvm flutter analyze:                No issues found
fvm flutter test:                   1078 passed ("All tests passed!")
packages/keepclone_core analyze:    No issues found
```

## Core: red first, against a stub

`Phase::NoAccount { cause }` and `NoAccountCause` went in with every
`NoAccount` the session builds set to `cause: None`, so the new and
re-pointed tests compiled and ran against a core that knew no cause.
8 went red, every one a `SignedOut` claim (the pass drop, the transfer
drop, the bootstrap path, the refused account call, the revocation that
seals an editor, the restart, the lost token, the sign-out after the
drop). The bootstrap test failed at its phase-event assertion, past the
`Opened { bootstrap: SignedOut }` one, so it does reach T035's path.

## Mutations, each run against `cargo test -p keepclone-core --test session`

| # | mutation | red |
| --- | --- | --- |
| M1 | the drop: `self.moved_to(left_by_the_servers_drop())` → `self.moved_to(Phase::NoAccount { cause: None })` | 7: `a_server_side_sign_out_drops_the_token_and_keeps_the_keyring`, `a_transfer_pass_that_ends_signed_out_reaches_the_same_place`, `a_bootstrap_that_ended_signed_out_drops_with_the_cause_on_the_next_pass`, `a_refused_account_call_reaches_the_same_place_as_a_refused_pass`, `a_revocation_seals_what_an_editor_holds_open_before_the_account_closes`, `a_restart_after_the_server_signed_this_device_out_still_says_so`, `a_sign_out_on_a_device_the_server_dropped_announces_no_cause` |
| M2 | `settle`: `Ok(phase_holding(..))` → any `NoAccount` mapped to `NoAccount { cause: None }` | 2: `a_restart_after_the_server_signed_this_device_out_still_says_so`, `a_device_whose_keychain_lost_the_token_reads_as_signed_out` |
| M3 | `phase_holding`: `(bound && keyring).then_some(..)` → `(!token).then_some(..)` | 2: `a_device_with_nothing_on_it_is_in_the_no_account_phase` (fresh install), `a_restart_after_an_own_sign_out_carries_no_cause` |
| M4 | `moved_to`: `self.phase == phase` → `mem::discriminant(&self.phase) == mem::discriminant(&phase)` | 3: `a_sign_out_on_a_device_the_server_dropped_announces_no_cause`, `a_restart_after_the_server_signed_this_device_out_still_says_so`, `a_device_whose_keychain_lost_the_token_reads_as_signed_out` |
| M5 | `NoAccountCause`: `#[serde(tag = "type", rename_all = "camelCase")]` → `#[serde(rename_all = "camelCase")]` | 1: `a_drop_to_no_account_reads_on_the_wire_with_its_cause` |

Each was reverted with a checkout of the WIP commit before the next.

The own sign-out's live announcement (`NoAccount { cause: None }` from
open) is pinned by
`every_transition_announces_its_phase_once_and_a_still_command_none`,
whose `leaving` assertion now names `cause: None`; `sign_out` builds it
literally, as the plan says, so M3 does not reach it — M3 reaches the
restart after it.

## Shell: mutations, each run against `fvm flutter test test/phase_route_test.dart`

| # | mutation in `connect_screen.dart` | red |
| --- | --- | --- |
| W1 | `if (widget.cause == NoAccountCause.signedOut)` → `if (false)` | `a device the server signed out is told so`, `an open account the server drops lands on the sentence` |
| W2 | the same condition → `if (true)` | `a device with no cause on its phase is told nothing` |

The widget tests drive the connect screen through `PhaseRoute` (the
plan's risk about a fake keeping a unit-enum habit). The live-drop test
starts at the route root with nothing pushed over the list; the sync
screen left over the connect screen after a drop is B069's and is not
exercised here.

## Things a reader could not get from the diff

- The isolation guard refuses a Python heredoc and a chained
  `sed … && git checkout`; mutations were applied with plain `sed` and
  reverted with a separate `git checkout -- core` against a WIP commit.
- `a_device_whose_keychain_lost_the_token_is_not_enrolled` became
  `…_reads_as_signed_out`: under V5 that state is the drop's and says so.
- `tool/measure/core_bridge_test.dart` guarded its arrangement with
  `phase() != Phase.noAccount`; it is `is! Phase_NoAccount` now, since a
  dropped device is also a device that can enrol.
- `mobile/doc/architecture.md`'s routing paragraph named the phases the
  switch routes on; one clause added. Not in the plan's file list.
- `account.md`'s phase paragraph opened with a "used to … now" sentence;
  rewritten as the target while the paragraph was being edited.
- The generator's first run reinstalled Flutter through fvm (minutes);
  the second run moved nothing: `git status --porcelain` and the hash of
  the working diff were identical before and after it, and the
  collision line printed nothing.

## Review round 1 (verdict: fix first — tests and wording, no code)

Rebased onto c8a1578 (B082 in the core, F129 in the shell) with no
conflicts, and squashed back to one commit.

| # | new test | mutation | red |
| --- | --- | --- | --- |
| R1 | `a_join_that_fails_after_the_drop_keeps_the_cause` (Enrol offline from `NoAccount{SignedOut}`) | the `enrolled` Err arm only (session.rs:319): `(refused(..), Vec::new())` → `let events = self.moved_to(Phase::NoAccount { cause: None }); (refused(..), events)` | that test alone |
| R3 | `a_bound_database_with_neither_entry_carries_no_cause` (a backup restored without keystore secrets) | `phase_holding`: `(bound && keyring)` → `(bound && !token)` | that test alone |
| S2 | `a device that joined again and then signed out is told nothing` (`NoAccount{SignedOut}` → `Enrolled` → `NoAccount{None}`) | `PhaseRoute` keeps the first cause it saw: a `_firstCause` field and `cause: _firstCause ??= cause` | that test alone |

A first try at R1 with a pattern `sed` hit all three identical Err arms
(`enrolled`, `open`, `sign_out`); it was reverted before running and
redone on line 319 alone.

Wording: the claim that only the server's drop leaves "bound, keyring,
no token" was false — a join cut off in `Enrolment::bind` between
`hold` removing the token and the token being written leaves it too.
`NoAccountCause::SignedOut`'s doc, `phase_holding`'s,
`application-api.md` and `account.md` now say the state reads as signed
out wherever it is found, and name that case. `auth.md` says the
sentence lasts until the person joins again: the connect screen offers
no sign-out. The doc change reached the generated `messages.dart`
(comment only); a second generator run moved nothing.
