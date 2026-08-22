# Plan

# Analysis

## What runs today

`frontend/test/integration/live_backend_sync_test.dart` (881 lines, 12
cases) is an ordinary VM test under `test/`, so `fvm flutter test`
collects it. Each case opens with the same four lines:

```dart
if (!await _backendIsUp(serverUrl)) {
  markTestSkipped('no backend at $serverUrl');
  return;
}
```

`_backendIsUp` (line 305) GETs `/actuator/health` with a 3-second
timeout and reads any throw as "no backend". The address comes from
`String.fromEnvironment('KEEPCLONE_SERVER_URL')` with
`defaultValue: 'http://localhost:8080'` (line 53), so the define is a
redirection and never a switch.

One case carries a second gate. `a note raced between two devices keeps
both sides` (line 799) probes `_backendEnforcesTheClaim` (line 260) and
skips with `the backend at $serverUrl predates the push claim` when the
server does not enforce the push claim — a stack older than the branch.
Its comment says why it skips instead of failing: "rather than a red
suite for whoever has a stack up from last week".

`frontend/test/integration/flutter_test_config.dart` exists only to
*override* `frontend/test/flutter_test_config.dart`. The suite-wide one
initialises the widget binding to set a 30-second timeout, and that
binding installs an `HttpOverrides` answering 400 to everything; under
it `_backendIsUp` reads the 400 as "no backend" and the whole file skips
on a healthy machine (`F011`). The directory-local config initialises
nothing, and the tool takes the nearest config it finds walking up.

## What the tool actually does — checked, not assumed

Against the pinned SDK (`frontend/.fvmrc`: Flutter 3.32.0, Dart 3.8.0)
and `test_core-0.6.17`:

```yaml
default collection:  flutter_tools `TestCommand.verifyThenRunCommand`
                     scans the `test/` directory and only that one when
                     no path is given, taking files ending `_test.dart`
explicit path:       any path inside the package is accepted and passed
                     straight through; test_core applies its `filename`
                     glob when expanding a directory, never to a file
                     named outright
integration_test/:   reserved. Files under it are run as device-driven
                     integration tests, so the new directory must not
                     be called that
flutter_test_config: found by walking up from the test file and stopping
                     at the directory holding `pubspec.yaml`. From
                     `frontend/test_live/` the walk finds none and stops
                     at `frontend/` — no binding, no `HttpOverrides`, and
                     nothing to write to get that
dart_test.yaml:      loaded from the invocation directory, so it would be
                     read. It cannot help: `flutter test` forwards no
                     `--configuration`, and `Configuration.merge` unions
                     `excludeTags`, so a tag excluded in the file is
                     excluded on every invocation
```

## What the registry says

`doc/architecture/slices/schema.yml` declares the frontend registry's
roots — `source_roots: [frontend/lib]`, `test_roots: [frontend/test]` —
and `cairn arch check` reads that file rather than carrying a copy.
Every tracked path under a root must match exactly one slice's `owns`;
paths outside every root are not checked at all. `may_depend_on` governs
the source roots only, so a test importing across slices crosses
nothing.

Two slices name the two files by path today: `sync` owns
`frontend/test/integration/live_backend_sync_test.dart`, `test-support`
owns `frontend/test/integration/flutter_test_config.dart`.

## What the compose file already gives — checked with `compose config`

```sh
$ BACKEND_PORT=8091 docker compose -p keepclone-t021 config
name: keepclone-t021
        published: "8091"
    name: keepclone-t021_default
    name: keepclone-t021_keepclone-db
```

`-p` overrides the file's `name: keepclone`, the published port already
reads `${BACKEND_PORT:-8080}`, and the network and the named volume are
namespaced with the project. So an isolated stack needs no new file and
no edit to `docker-compose.yml`. Both by-hand checks already take an
address: `smoke_test.py --base-url`, `golden_path_check.py --server-url`.

# Implementation Strategy

Move the check out of the tree the runner scans, and make every state
that is not "the wire agrees" red.

**Where it goes.** `frontend/test_live/live_backend_sync_test.dart`, a
new test root registered in the slice schema. The default run cannot
reach it whatever the file is called, which is the property a filename
convention or a tag would not have given: the mistake — a second live
check quietly rejoining the suite — stops being expressible (P003).

**What the directory does not get.** No `flutter_test_config.dart`.
Outside `test/` the suite-wide one is already out of reach, so the
override that exists today has nothing left to override. The reason it
existed is worth keeping and moves into the file header and the trap in
`frontend/doc/architecture/testing.md`, which has to be re-aimed anyway.

**How it fails.** One `setUpAll` probe replaces twelve copies of the
skip: it asks `/actuator/health` once and throws a message naming the
command that starts a stack. The stale-stack probe stays where it is but
stops skipping — same message shape, naming the rebuild instead. Both
say the address they tried, because the address is a `--dart-define`
and a wrong one is the likeliest way to see the failure.

**The isolated stack is documentation.** `BACKEND_PORT=<port> docker
compose -p <project> up --build -d`, and each of the three checks
pointed at that port through the flag it already has. Nothing in
`backend/` changes except prose.

Shapes rejected on the way:

```yaml
`@Tags` + dart_test.yaml:  cannot be re-included from the command line
                           (see Analysis). Unrunnable, not opt-in
renaming off `_test.dart`: works — flutter's directory scan takes only
                           that suffix — and is the smallest diff, but
                           the exclusion then lives in a filename and
                           the next live check rejoins the suite by
                           being named the ordinary way
inverting the define:      the file stays collected, compiled and
                           reported on every run; closest to the silent
                           skip this task exists to end
a compose override file:   `-p` and `BACKEND_PORT` already do it
```

# Files to Modify

```yaml
frontend/test/integration/live_backend_sync_test.dart:
  git mv to frontend/test_live/live_backend_sync_test.dart; header,
  import path, and both gates change (below)
frontend/test/integration/flutter_test_config.dart:
  deleted with its directory — outside `test/` there is nothing to
  override, and a no-op config left behind is cargo

doc/architecture/slices/schema.yml:
  frontend registry: test_roots gains `frontend/test_live`, so the moved
  file is still owned by exactly one slice and `arch check` still reads
  it
frontend/doc/slices/sync/meta.yml:
  `owns` repointed to frontend/test_live/**
frontend/doc/slices/test-support/meta.yml:
  `owns` drops the deleted integration config
frontend/doc/slices/test-support/test-support.md:
  the file table and the closing paragraph both name that config

doc/toolbox.md:
  the `fvm flutter test` row loses the live-test paragraphs and becomes
  a plain deterministic gate; a row for the live check joins
  smoke_test.py under "Does the running stack actually work?"; a row
  for the isolated stack says how to get one and how each check is
  pointed at it
frontend/README.md:
  the testing section says it runs as part of the suite; it does not
frontend/CLAUDE.md:
  the "Cross-boundary tests live in test/integration/ ... and skip
  themselves" bullet
frontend/doc/architecture/testing.md:
  the paragraph naming the file and its skip; and the trap "The
  binding's HttpOverrides reaches every file in the suite" — its
  `binds` and its closing claim about where the shield is
frontend/doc/slices/sync/sync.md:
  "The live backend test is this slice's, and it skips itself" — still
  the slice's, no longer skipping, and no longer in the suite
backend/doc/architecture/testing.md:
  the paragraph repeating "It skips itself when no backend is reachable"
backend/README.md:
  the isolated stack, beside the shared one it does not replace
```

# Task Checklist

1. Establish the baseline before the first edit: `fvm flutter analyze`,
   `fvm flutter test`, `cairn arch check`. A failure that is already
   there is not this task's.
2. `git mv` the check to `frontend/test_live/`; delete
   `frontend/test/integration/` and the config in it.
3. Repoint the relative import to `../test/support/test_services.dart`.
4. Replace the twelve `_backendIsUp` gates with one `setUpAll` probe
   that fails, naming the address it tried and the command that starts
   a stack.
5. Turn the stale-stack skip into a failure of the same shape, naming
   the rebuild.
6. Rewrite the file header: what the check is, the one command that
   runs it, that it fails rather than skips, and why the directory
   holds no `flutter_test_config.dart`.
7. Registry, in one pass: the schema's test root, then both `owns`
   lists. They have to land together — a moved file under a root no
   slice claims is exactly what `arch check` reports.
8. Documentation, in one pass: the eight pages above. The promise
   "skips itself" is gone from all of them — it is wrapped across a
   line break on two of them, which is why the gate greps for the
   sentence's other halves as well.
9. Run the done gate, including the two live runs.

# Boundaries

- **Do not change what any of the twelve cases assert.** Their gates
  are this task's — the twelve `_backendIsUp` blocks and the
  stale-stack skip — and everything below them is not. Running them
  ungated for the first time may surface a case that has been skipping
  quietly; that is a finding to report, not a licence to edit the
  assertion.
- **Do not touch `frontend/test/flutter_test_config.dart`.** The
  30-second timeout and the binding it installs stay exactly as they
  are; the live check stops meeting them because of where it now
  lives, and nothing about the widget suite may change to achieve
  that.
- **Do not name the new directory `integration_test/`.** flutter_tools
  treats that name as device-driven integration tests and would try to
  run them on a device.
- **Do not add a `dart_test.yaml`.** It is a checked dead end for this
  problem (Analysis), and one added for any other reason would change
  how the whole suite is configured.
- **Do not edit `backend/docker-compose.yml`,** and do not add an
  override file. It already parameterises the port and the project
  name; the isolated stack is prose over the command that exists.
- **Do not change what `docker compose up --build -d` means.** The
  shared stack on `:8080` stays the default everywhere it is
  documented; the isolated one is the opt-in beside it.
- **Do not edit `backend/tool/smoke_test.py` or
  `frontend/tool/golden_path_check.py`.** Both already take an
  address; only the pages pointing them at one change.
- **Do not add a `may_depend_on` edge or an `approved_exceptions`
  entry.** The move crosses no source boundary — the dependency rule
  governs the source roots, and the test roots are exempt
  (`doc/architecture/slices/schema.yml`).
- **Do not touch the other tasks' files or the board.** The isolated
  stack answers B022's second half here; nothing about the done gates
  written into other tasks changes in this one.

# Definition of done

The suite, and the registry that now has a root more:

```sh
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze                    # no issues
cd frontend && fvm flutter test                       # green
cairn arch check                                      # no unowned path
```

Nothing of the check is left in the tree the runner scans, and nothing
in it skips any more:

```sh
grep -rn "live_backend_sync" frontend/test/           # nothing
test ! -d frontend/test/integration                    # gone
grep -rn "markTestSkipped" frontend/test_live/        # nothing
grep -rn "skips itself\|skip themselves\|backend is reachable\|\
no backend is up\|part of the suite" doc/ frontend/ backend/ \
    --include=*.md --include=*.dart                   # nothing
```

The default run never mentions it, with a stack up and with none:

```sh
cd frontend && fvm flutter test 2>&1 | grep -c live_backend   # prints 0
```

The check itself, against a stack that is nobody else's — and the two
failing directions, which are the half that has to be seen rather than
argued:

```sh
cd backend && BACKEND_PORT=8091 \
    docker compose -p keepclone-t021 up --build -d
cd frontend && fvm flutter test test_live/ \
    --dart-define=KEEPCLONE_SERVER_URL=http://localhost:8091   # 12 pass
cd frontend && fvm flutter test test_live/ \
    --dart-define=KEEPCLONE_SERVER_URL=http://localhost:9      # red, and
                                                               # says why
cd backend && docker compose -p keepclone-t021 down -v
```

The isolated stack left the shared one alone. If a stack was on `:8080`
before that sequence, it is still answering after it:

```sh
curl -fsS localhost:8080/actuator/health
```

# Risks

```yaml
a case that was skipping quietly now fails:
  the twelve have never run ungated against a current stack. The live
  run in the gate is what shows it; a red case there is reported, not
  edited (see Boundaries)

the registry edits land apart:
  `frontend/test_live` under no root, or under a root no slice claims,
  are different failures of the same edit. `cairn arch check` is what
  shows either, and the pre-commit hook runs it

`@visibleForTesting` outside `test/`:
  the analyzer treats a file outside the test tree as ordinary code, so
  reaching such a member from `test_live/` is an analyze error. The
  check reaches none today — the only two are in
  `frontend/lib/sync/sync_module.dart` and neither the check nor
  `test/support/test_services.dart` calls them — and `flutter analyze`
  in the gate is what would show it if that changed

two isolated stacks at once:
  the project name isolates the containers, the network and the volume,
  but the published port is the host's. A second isolated stack needs a
  second `BACKEND_PORT`, and the failure is a bind error at `up`

a worktree whose `lib/_gen/` is stale:
  analyzer errors about columns nothing here touches are codegen that
  has not run, not this change (`doc/toolbox.md`). Regenerating first
  costs nothing and enters no diff
```
