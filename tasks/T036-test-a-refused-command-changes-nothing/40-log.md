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
