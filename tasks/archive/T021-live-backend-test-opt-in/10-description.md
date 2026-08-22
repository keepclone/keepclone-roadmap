# Take the live-backend test out of the default suite

# Abstract

A stale stack on `:8080` turns the suite red for reasons unrelated to
the change, and nothing says how to run one that is not shared.

# Context

`test/integration/live_backend_sync_test.dart` drives the real client
sync stack against whatever is listening on `:8080`. Its header promises
one thing only: it skips itself when no backend is reachable. That
leaves three states, not two:

```yaml
nothing listening:        skipped, suite green
a stack matching branch:  the wire is genuinely checked
a stack older than the
branch:                   11 failures that read as "this task is broken"
```

The third state is the one that costs, and it is the common one here:
the compose file fixes `name: keepclone`, so all four worktrees share
one stack, and whichever session started it last decides which revision
everybody's suite runs against.

So `fvm flutter test` is named as a deterministic gate and is not one.
Which containers a developer happens to have running is not visible from
the gate that depends on them — and a green suite has never meant the
wire was checked, because the skip path is silent.

`backend/tool/smoke_test.py` already has the honest shape for this kind
of check: it runs by hand against a running stack, belongs to no test
task, and has its own row in `doc/toolbox.md`.

Options weighed when this was judged:

```yaml
opt-in:            chosen; the suite becomes deterministic by
                   construction, and the live check gets a row of its own
version handshake: the test asks the server its revision and skips on
                   mismatch — needs an endpoint, and leaves the check in
                   a suite that is supposed to be deterministic
stack per worktree: removes the sharing, costs four times the containers
```

## What preparation settled

```yaml
mechanism:      the file moves out of `test/`, to `frontend/test_live/`.
                `flutter test` with no path scans `test/` and only
                `test/`, so the check is uncollectable by construction
                rather than by a name or a flag somebody has to keep
                right — structure over prose (P003). An explicit path
                still runs it, and a second live check added there is
                out of the suite whatever it is called
tags rejected:  `@Tags` plus `exclude_tags` in `dart_test.yaml` cannot
                work here, and the plan records why so nobody tries it
                twice: `flutter test` forwards no `--configuration`, and
                test_core merges `exclude_tags` by *union*, so a tag
                excluded in the file can never be re-included from the
                command line. The check would be unrunnable, not opt-in
stale stack:    fails as well as an absent one. The single case that
                skips against a backend older than the branch does so
                "rather than a red suite for whoever has a stack up from
                last week" — an audience that stops existing once nobody
                runs this check by accident
isolated stack: in scope, which widens this task past what it was
                filed as. It is the other half of B022 and it is cheap
                where it was expected to be expensive: `docker-compose.yml`
                already reads `${BACKEND_PORT:-8080}`, and `-p`
                overrides its `name: keepclone`, so an isolated stack is
                two parameters on the command that already exists —
                no second compose file, no override file. All three
                checks that need a stack already take an address
backend suite:  no equivalent gap. `./gradlew test` reaches `:8080`
                nowhere; its integration half brings up its own Postgres
                through Testcontainers
```

# Goal

`fvm flutter test` gives the same answer regardless of what is running
on the machine; the wire check becomes a named check somebody runs on
purpose; and a session that needs a stack it can trust can bring one up
without replacing the one every other worktree is using.

# Acceptance Criteria

- `fvm flutter test` does not collect `live_backend_sync_test.dart`,
  with or without a backend up, and its result does not depend on any
  running container.
- The live check is runnable by one documented command and fails — not
  skips — both when no stack is reachable and when the stack is
  reachable but older than the branch, so "it did not run" and "it
  passed" cannot be confused.
- `doc/toolbox.md` carries a row for it, beside
  `backend/tool/smoke_test.py`, saying when it has to be run: any change
  that touches the wire contract.
- `doc/toolbox.md` also says how to bring up a stack isolated from the
  machine-wide one and how each check that needs a stack is pointed at
  it. Bringing one up leaves a stack already on `:8080` running and
  serving.
- The test file's own header describes the new arrangement, and the
  sentence promising it "skips itself when no backend is reachable" does
  not survive anywhere: not in the file, and not on the six other pages
  that repeat it.

# Evidence

Three friction reports, three distinct origins, none of them a task that
touches an endpoint:

```yaml
B009 (task-execute):  11 live tests ran against a stack another checkout
                      had left on :8080, built before this change; they
                      failed with 401 on the endpoint the task adds,
                      which reads as the task being wrong
F059 (task-execute):  the same 401s on a task that touches no endpoint
                      at all; establishing it was pre-existing cost a
                      stash, a build_runner, the run, a pop and a second
                      build_runner
B022 (task-execute):  "which containers a developer has running is not
                      visible from the gate that depends on them"; the
                      done gate names `docker compose up --build -d`,
                      which replaces the stack every worktree shares
```
