# Take the live-backend test out of the default suite

# Abstract

A stale stack on `:8080` turns the suite red for reasons unrelated to
the change.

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

# Goal

`fvm flutter test` gives the same answer regardless of what is running
on the machine, and the wire check becomes a named check somebody runs
on purpose.

# Acceptance Criteria

- `fvm flutter test` does not run `live_backend_sync_test.dart`, with or
  without a backend up, and its result does not depend on any running
  container.
- The live check is runnable by one documented command and fails — not
  skips — when the stack it needs is absent, so "it did not run" and "it
  passed" cannot be confused.
- `doc/toolbox.md` carries a row for it, beside
  `backend/tool/smoke_test.py`, saying when it has to be run: any change
  that touches the wire contract.
- The test file's own header describes the new arrangement; the sentence
  promising it "skips itself when no backend is reachable" does not
  survive if that is no longer what it does.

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

# Open Questions

- Which opt-in mechanism: a `@Tags` annotation with the tag excluded by
  `dart_test.yaml`, a directory outside the default test glob, or the
  existing `--dart-define=KEEPCLONE_SERVER_URL` guard inverted so an
  absent define skips at collection time?
- Does the backend suite have the same gap? `./gradlew test` needs a
  Docker daemon but brings up its own containers, so probably not — but
  it has not been checked.
- B022 also found no rule for whether a task may rebuild the shared
  stack. `doc/toolbox.md` now says the stack is machine-wide; is a
  documented way to stand up an isolated one (`-p` plus a port
  override) part of this task or its own?
