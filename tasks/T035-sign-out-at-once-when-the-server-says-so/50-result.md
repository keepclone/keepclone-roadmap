# Result — T035

## Commit

Committed as `118a59ad` (rebased onto 100a68b7 by the lead), with the
review round 1 doc fix `4afd7c60` on top, on
`fix/T035-sign-out-at-once-when-the-server-says-so` (the
lead's brief gave permission; see "Steps the lead took over"):

```text
fix(auth): sign the app out at once when the server says so

A phone removed from the account while the app was closed opened onto
its notes as if nothing had happened: the first sync's 401 was only
reported in Opened, the phase moved to Open, no pass was scheduled,
and the status read "Everything is synced". A drop whose token
removal or note seal was refused raised nothing and left the account
open too.

An Open whose first sync ends signed out now drops from Enrolled to
NoAccount { SignedOut } in the same answer, and the server's drop
always lands; a sign-out the person asked for keeps its refusal.

Closes T035
```

## Steps the lead took over

- **Status changes**: the lead ran `roady task start T035`; no `roady
  task` command was run here and nothing was committed in the store.
  The lead commits this file and `40-log.md`.
- **Commit**: committed on the task branch in the repository, no push,
  no proposed message.
- **Escalation**: to the lead. Nothing was escalated; ADR-0003 and
  ADR-0032 are untouched.

## Summary

Two paths met the server's sign-out without the drop, so no
`PhaseChanged` came and the app (B069) had nothing to follow:

- `Session::open` announced `Open` whatever the first sync answered. It
  now hands a `SignedOut` bootstrap to the server's drop: the phase
  goes `Enrolled` → `NoAccount { cause: SignedOut }` with one
  `PhaseChanged`, `Open` is never announced, and the reply stays
  `Opened { bootstrap: SignedOut }` (V1, V2). This also covers a launch
  whose engine already recorded the refusal: it answers from the record
  without the network.
- `the_server_signed_this_device_out` returned nothing when the
  keychain refused to remove the token or the store refused an open
  note's seal. It now always lands (V3, V4). `closing` takes a
  `Leaving` — `Asked` for the sign-out and the joins, `Dropped` for the
  server's drop — and that is the only difference: a refused
  `close_every_editor` keeps the account open only when `Asked` (V5).

No message shape, no `status.rs`, no engine and no mobile code changed
(V6, V7). Where to look: `session.rs` `open`, the drop and `closing`.

## Acceptance Criteria

| Criterion | Evidence |
| --- | --- |
| An `Open` whose first sync ends signed out: `NoAccount { SignedOut }`, one `PhaseChanged`, none for `Open`, reply `Opened { SignedOut }`, token gone, keyring and records stay | `a_bootstrap_that_ended_signed_out_drops_with_the_cause_at_once` asserts each. Red on 26e11664: `left: [PhaseChanged { phase: Open }]` (40-log.md). |
| The same over a recorded signed_out, server not asked, and after a restart | `an_open_over_a_recorded_refusal_drops_without_asking_the_server`: reply `Opened { SignedOut }`, `server.requests()` empty (a pass that asked would complete), one `PhaseChanged` to `SIGNED_OUT`, a relaunch's `Start` settles `SIGNED_OUT`, only the keyring left. Red on 26e11664: `Status` was answered `Healthy`/`Calm` with `account_state: SignedOut`. |
| A drop whose token removal is refused still ends in `NoAccount { SignedOut }` with one `PhaseChanged`; the next `Open` after a restart lands there again | `the_servers_drop_lands_although_the_keychain_keeps_the_token`: one `PhaseChanged`, the token still in the store, a restart settles `Enrolled`, its `Open` drops with one `PhaseChanged` and removes the token. Red on 26e11664: `Status` answered `Blocked`/`SyncNow`. |
| A drop while an open note's seal is refused still ends there with one `PhaseChanged`, and the typed text stays in the records | `the_servers_drop_lands_although_an_open_note_will_not_seal`: the events are exactly `[PhaseChanged { SIGNED_OUT }]`; after joining again the note reads with the last keystroke. Red on 26e11664: `Status` answered, `has_undelivered_work: true`. |
| A refused `SignOut` still refuses and leaves the account open | T033's `a_sign_out_refused_by_one_seal_still_closes_every_note` and `a_refused_sign_out_leaves_the_transfer_in_flight` pass unchanged. |
| After each path, `Status` is refused `NoAccount` | Each of the four tests asserts `status_refusal(..) == Failure::NoAccount`; three of them failed exactly there on 26e11664. |
| Docs say every path drops in the same answer; none says the first sync waits | `session.rs` docs on `open`, the drop, `closing`, `Leaving`, `says_signed_out`; `messages.rs` `Reply::Opened`, `AccountState::SignedOut`; `application-api.md` the SC "the phases" (the `Open` edge and the drop's edge), two new paragraphs ("So does the first sync of `Open`…", "The server's drop always lands"), the schedule's `None`, the Status section on `account_state`, "Open bootstraps"; `account.md` the drop paragraph. `grep -rn T035` over the repository (frontend and target aside) finds nothing; on 26e11664 it found the old test's "(T035)". |
| Product checks clean; regenerating changes nothing after the task's own regeneration | See Tests. A second `flutter_rust_bridge_codegen generate` left the md5 of all nine generated files the same. |

## Changes

```yaml
core/crates/keepclone-core/src/application/session.rs:
  open: a SignedOut bootstrap goes to the server's drop; Open is not
    announced
  the_server_signed_this_device_out: goes on past a refused removal
    and closes as Leaving::Dropped
  closing(leaving): a refused close keeps the account open only when
    Asked; sign_out and closed pass Asked
  Leaving: new private enum, Asked | Dropped
core/crates/keepclone-core/src/application/messages.rs:
  doc comments on Reply::Opened and AccountState::SignedOut only
core/crates/keepclone-core/tests/session.rs:
  the old "drops on the next pass" test rewritten to "at once"; three
  new tests beside it and one beside T033's seal tests; helpers
  open_watched, status_refusal, OPENED_SIGNED_OUT
core/doc/architecture/application-api.md:
  the SC "the phases", two paragraphs after "Both passes carry the
  token", the schedule's None, the Status section, "Open bootstraps"
core/doc/architecture/account.md:
  the drop paragraph
mobile/lib/auth/opening_screen.dart:
  the class doc only
mobile/packages/keepclone_core/lib/src/rust/third_party/keepclone_core/application/messages.dart:
  regenerated: the two doc comments; AccountState laid out one variant
  per line because its last variant now carries a doc
```

## Tests

```yaml
core:
  cargo fmt --check:                               clean
  cargo clippy --all-targets -- -D warnings:       clean
  cargo test:                                      1719 passed, 0 failed,
                                                   57 ignored (the live
                                                   tests)
mobile:
  fvm dart format .:                               234 files, 0 changed
  fvm flutter analyze:                             No issues found
  fvm flutter test:                                +2021, all passed
  packages/keepclone_core fvm flutter test:        +19, all passed
root:
  cairn arch check:                                no findings
binding:
  flutter_rust_bridge_codegen generate, twice:     md5 of all nine
                                                   files unchanged
```

No device or live run: the plan names none.

## Documentation

Updated as listed under Changes. Left alone on purpose: T033's doc on
`closed` (still true: `closed` closes as `Asked`), T033's "Leaving an
open account cancels its passes" (still true; the new paragraph above
it says the drop is not refused by a seal), the `Command::Start` row
(T031's S19), every ADR.

## Follow-up

None filed.

# Noticed
- application-api.md line about 2853 is 89 characters after a rewrap; the page already has many long lines (reviewer, nit).

Tip after the lead's rebase onto 8ce89dee: `630c580d` (two commits, the same change as 4afd7c60).
