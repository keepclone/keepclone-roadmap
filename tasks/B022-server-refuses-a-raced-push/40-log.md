# Log

## The plan held; three things it did not say

**`_holdRejected` had to branch, and `_gate` already cooperated.** The plan
said a refusal becomes `OutboxHold.conflict`. What made that safe without a
second change is that `_gate` skips only `rejectedPermanently` rows when it
assembles a branch — a row held as `conflict` goes through the gate again on
the next pass, which is exactly the re-examination this design wants. Nothing
in the gate needed touching.

**A root does not re-fork after a refusal.** A row with a null parent is not
a fork by `_isFork`, so a record this device believes is new, refused because
the account already had one, is released on the next pass and appended on top
rather than copied. That is the same outcome as before this task and is
correct for a v4 collision, but it is the one refusal that does not resolve
into keep-both. Worth knowing before someone reads "a refusal routes into the
resolution that already exists" as covering every case.

**The race is not testable without staging it.** Two real flushes racing is
flaky, so both the engine fakes and the live test grew a hook that lands a
sibling's version inside `push`, before the request is evaluated. In the live
test that is a decorator around the real transport, so both requests are
still real ones against a real server — only the interleaving is forced.

**A reachable-but-older backend is a third state, and the live file did not
have one.** Its contract was "skips itself when no backend is reachable, so
`fvm flutter test` stays green on a machine that has not started one". Every
case in it until now happened to work against any backend, so nothing had
ever met a stack that was *up* and predated the branch. The new race case
does, and it went red in the default suite against the shared `:8080` stack.

The fix is a probe that asks the server whether it enforces the claim, and
skips with that reason if it does not. It speaks **raw HTTP rather than this
device's transport**, deliberately: a probe that went through the client
would stand the check down when the *client* stopped sending the claim, which
is the one regression this file exists to catch. Server-side, it can only
excuse a server.

## Corrections to the plan

None to its decisions. Two additions inside its boundaries:

- `frontend/doc/architecture/sync-engine.md` was not on the plan's list and
  carried a diagram line naming `SyncTransport.push(snapshots)`, a signature
  that no longer exists. Fixed in the same pass.
- The plan's read-back `grep -rn "F013's job" doc/` does **not** return
  nothing. It hits
  `doc/design-notes/2026-08-20-one-conflict-algorithm.md:171`, which is the
  `adr_revisions_owed` entry *quoting* the sentence this task retires. A
  design note is dated thinking and is not edited, so it was left alone. The
  check the plan meant passes: `grep -rn "F013's job" doc/adr/` is empty.

## The stack the by-hand checks ran against

The shared `:8080` stack belongs to the main checkout and two other
worktrees, and rebuilding it would have replaced their server mid-session.
The smoke test and the live integration test ran against an isolated stack
instead — `BACKEND_PORT=8090 docker compose -p keepclone-b022 up --build -d`
from this worktree's `backend/`. Same compose file, own containers and own
volume. It is still up; `docker compose -p keepclone-b022 down -v` removes
it.
