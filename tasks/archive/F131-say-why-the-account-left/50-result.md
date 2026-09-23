# F131 — result

## Commit

```text
feat(auth): tell a device the server signed out why it is back here

PhaseChanged carried only the phase, so a device revoked from another
one, or signed out after 90 idle days, landed on the connect screen
with no word of why, and a shell could only have guessed.

Phase::NoAccount carries a cause, read off what the device holds: a
bound database with its keyring held and its token gone is what the
server's drop leaves, and that state reads as signed out wherever it
is found, so a restart settles the same cause the drop announced. An
own sign-out and a fresh install carry none. The connect screen says
the device was signed out and its notes are still here; the core
names the cause and never words it.

Closes F131, Closes B060
```

## Summary

Shape A, with V1–V10 taken as written. `Phase::NoAccount { cause:
Option<NoAccountCause> }`, one cause `SignedOut`. The session derives
it in one place, `phase_holding(bound, keyring, token)`, which both
`settle` and the server's drop go through (the drop with the state it
leaves), so the live value and a restart cannot disagree. `moved_to`
compares whole phases, so a sign-out after the drop announces
`NoAccount { cause: None }`. The Dart `Phase` is a freezed sealed class
now; `PhaseRoute` hands the cause to `ConnectScreen`, which draws the
sentence above its standing copy for `signedOut` only.

Where to look: `session.rs` (`phase_holding`,
`left_by_the_servers_drop`), `messages.rs` (`Phase`, `NoAccountCause`
docs), `connect_screen.dart` (`_SignedOutNotice`).

## Changes

```yaml
core:
  crates/keepclone-core/src/application/messages.rs: Phase::NoAccount { cause },
    NoAccountCause { SignedOut }, what it means and what it cannot tell
  crates/keepclone-core/src/application/session.rs: phase_holding, the
    drop through it; sign_out and new_with give cause None
  crates/keepclone-core/src/application.rs, src/lib.rs: re-export
  crates/keepclone-core/tests/session.rs: NO_ACCOUNT / SIGNED_OUT, the
    cases below; the lost-token test renamed to what it now claims
  crates/keepclone-core/tests/live_session.rs: cause None (ignored run)
bindings:
  core/bindings/flutter/src/actor.rs: its PhaseChanged tests, cause None
  core/bindings/flutter/src/third_party/.../messages.rs: NoAccountCause stub
  core/bindings/flutter/src/frb_generated.rs: regenerated
  mobile/packages/keepclone_core/lib/src/rust/**: regenerated
mobile:
  lib/main.dart: the switch on Phase_NoAccount / _Enrolled / _Open
  lib/auth/connect_screen.dart: `cause`, and the sentence
  test/phase_route_test.dart: three route tests for the sentence
  test/{core/core_client,auth/no_secret_is_rendered,theme_mode}_test.dart,
  tool/measure/core_bridge_test.dart: Phase.x -> Phase.x()
docs:
  core/doc/architecture/application-api.md: SC diagram, the cause's
    three claims, Start table, "Phase carries one thing"
  core/doc/architecture/account.md: the phases paragraph
  mobile/doc/architecture/auth.md: SC diagram, the signed-out row
  mobile/doc/architecture.md: one clause in the routing paragraph
```

## Tests

```yaml
cd core && cargo fmt --check:                     clean
cd core && cargo clippy --all-targets -D warnings: clean
cd core && cargo test:                            944 passed, 0 failed (on c8a1578)
generate, then generate | collision line:         prints nothing; second
                                                  run moved nothing
cd mobile && fvm dart format .:                   0 changed
cd mobile && fvm flutter analyze:                 No issues found
cd mobile && fvm flutter test:                    1114 passed (on c8a1578)
packages/keepclone_core && fvm flutter analyze:   No issues found
grep NoAccountCause in generated Dart:            37
grep "Phase has no payload" core/doc:             nothing
fixtures diff against c8a1578:                    nothing
```

Load-bearing tests, each seen red under its mutation (40-log.md has
the exact edits): the pass drop, the transfer drop and the bootstrap
path (M1); the restart after the drop (M2); the fresh install and the
restart after an own sign-out (M3); a sign-out after the drop (M4); the
serde form (M5); the sentence after a live drop and at a settled
`signedOut`, and its absence for `None` (W1, W2); a failed join after
the drop keeping its cause (R1); a bound database with neither entry
carrying none (R3); no sentence once a device that joined again signs
out (S2).

Not run: `live_sync`/`live_session` (not in the gate), the measure root
(needs the host library), and no device check. F111's by-hand check 6
(revoke a phone from another device) is the one that would show the
sentence on a phone.

## Documentation

Updated as listed. Left alone: prose that names `Phase.open` as a phase
(`sync.md`, `notes-list.md`), which is still its name.

## Follow-up

- B069: the sync screen can still sit over the connect screen after a
  drop, covering the sentence until it is popped.
- T035: an `Opened { bootstrap: SignedOut }` drops only on the next pass;
  the cause rides that drop, pinned here.
