# Test that a command refused in the wrong state changes nothing

# Abstract

The core refuses a command that does not fit its current state (no
account, device set up, account open), and the refusal must leave
nothing behind, yet only one test checks that nothing changed on disk or
in the phone's secure storage; the others check only the error. The
guard runs before any work today, so these tests should pass, but they
are what would catch the guard moving. Separately, creating an account
is accepted while an account is open, which the state chart on the
core's API page does not show, so either the chart or the code is wrong.

# Context

`T026` made the session refuse a command that does not fit the phase, and
the property behind that refusal is that it leaves nothing behind.

```yaml
tests/session.rs:286
  an_account_command_on_an_enrolled_device_is_refused_and_moves_nothing
  — the one test that checks disk and the SecureStore

not checked the same way:
  Enrol and RestoreKeysAndEnrol while the phase is Open
  the NoAccount cases — Failure asserted, nothing else
```

Structurally it holds: `session.rs:117` runs `out_of_phase` before any
work, so a refusal cannot have written. That is a reason to expect the
tests to pass, not a reason to leave them unwritten — the guard is one
edit away from moving.

Separately, `CreateAccount` is accepted in the `Open` phase, and the SC
chart on `application-api.md` does not list it there. Either the chart
is short one edge or the dispatch is one command too permissive.

# Goal

"A refused command changes nothing" is a tested property in every phase,
and the phase chart and the dispatch agree on `CreateAccount`.

# Acceptance Criteria

- Every out-of-phase refusal the session can answer is covered by a test
  that asserts nothing moved on disk and nothing moved in the
  `SecureStore`, not only the `Failure`.
- `CreateAccount` in the `Open` phase is either refused, or the SC chart
  on `application-api.md` lists it — whichever is decided, both the code
  and the page say the same thing.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- `T026`'s `50-result.md` — the review that found it
- `core/crates/keepclone-core/tests/session.rs:286` — the one test that
  asserts nothing moved
- `core/crates/keepclone-core/src/application/session.rs:117`, `:152` —
  `out_of_phase` and where it runs
- `core/doc/architecture/application-api.md` — the SC chart of the
  phases
