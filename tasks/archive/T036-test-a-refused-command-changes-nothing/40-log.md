# Log

- 2026-10-09 lead: prepared with no signal, readied. V1 (an open account refuses CreateAccount with AccountAlreadyOpen; the phone never sends it from there) is the lead's decision, open to veto. Core slot after T035 (shared session.rs, messages.rs doc comments, the binding, tests/session.rs).

## Execution, 2026-10-09

Branch `test/T036-test-a-refused-command-changes-nothing`, cut from
`630c580d` by the lead's brief (not from `main`); tip `ae32cfc7`. The
lead's brief took over `roady task start`/`review` and the store commit.

Assumptions:

- `out_of_phase` is the only phase check and `serve` calls it first:
  held (`session.rs`, `serve`, first statement).
- No test or shell sends `CreateAccount` while open: held.
  `golden_path.rs`, `live_session.rs` and `tests/session.rs` send it
  only from a session with no account; `main.dart` shows `ConnectScreen` only
  under `Phase_NoAccount`.
- `FakeSecureStore::names()` and `peek()` are public: held.
- A second `rusqlite::Connection` reads the database beside the
  session's: held (native storage takes no exclusive lock; the
  exclusive one is wasm only).
- `FakeServer::requests()` logs every request: held (it logs before the
  unreachable check).
- The generator is installed at 2.13.0: held.
- T035 landed before this branch (`a6fde91b`): the SC chart lines the
  plan names had moved by about 25 lines; the symbols were the same.

What the plan could not know:

- In both no-account phases a gate bypassed for the scratch check moves
  nothing on disk, in the store or on the wire: an account command finds
  no account and answers `Internal`, and `Open` fails on the missing
  token before any request (it does leave the session holding nothing).
  So those two tests fail on the answer, not the state. The plan's Risk
  said to say so rather than drop the case.
- With the open gate bypassed, the join test failed on all three parts
  of the state: the note's record and the cursor rows, the token's
  value (same name, `device-token-1` to `device-token-2`), and the
  requests. The value change is the one a names-only check misses.
- The open-account `Open` test, bypassed, fails on the answer only:
  `open` swaps the held account out and answers `Internal` before
  writing anything.

Folded in: `account.md`'s phase yaml left the repair-and-enrol out of
`Enrolled`, which the code, the routing yaml and the SC chart (after
this change) take. One line added. The SC chart's `Enrolled` refusal
line now says "every other command" where it said "an account command",
since `CreateAccount` is refused there and is not an account command.

## Review, 2026-10-09

Fresh reviewer, detached at `ae32cfc7`, base `630c580d`. Exit: accept.

Mutations of `out_of_phase`, each run on the refusal tests and reverted:

```yaml
NoAccount arm -> None:     both no-account tests fail at :462, the
                           answer (Internal); the state holds
Enrolled arm -> None:      enrolled test fails at :458, the state;
                           only CreateAccount moves it (Post /accounts)
Open, joins -> None:       join test fails at :458: rows (sync_cursor,
                           sync_records), device_token value 1 -> 2,
                           requests
Open, Open -> None:        opening test fails at :462, the answer only
Open, CreateAccount -> None (the base gate): join test fails at :458,
                           Post /accounts; the other 53 session tests pass
```

Checks: fmt clean; clippy clean; cargo test 1726 passed, 0 failed,
57 ignored over 98 binaries; codegen re-run gave a 0-line diff;
flutter analyze "No issues found!"; flutter test "+2043: All tests
passed!".

Noticed, none blocking:

- With `Open` let through while open, the session holds no database,
  the phase still reads `Open`, and the unsealed edit is gone with
  nothing written. Only the answer catches it; the result says so.
- The enrolled test's state claim rests on `CreateAccount` alone; every
  account command there fails on the answer.
- `tests/session.rs:580` says the signed-out device holds "the work it
  had not synced"; `dropped_by_the_server` writes no note first, so it
  holds the keyring and the bound rows only.
- `account.md:367`: `Open` omits sign-out, which it takes (older line).

- 2026-10-09 lead: review round 1, exit accept, 0 blocking findings, 3 nits (two moved to the result's Noticed), no RFC; the reviewer ran every probe itself. Reviewed in slot agent2 detached at the tip ae32cfc7 (both slots held core work). Accepted at ae32cfc7; main at 630c580d, no rebase needed.
