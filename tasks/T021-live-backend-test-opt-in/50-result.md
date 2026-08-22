# Result

## Commit

```text
test(sync): run the live backend check on purpose, not by accident

`fvm flutter test` was named as a deterministic gate and was not one.
The live backend check sat in `test/integration/`, so the suite
collected it and its answer followed whatever stack happened to be
listening on :8080 — green when nothing was, green when the wire was
genuinely checked, and eleven failures reading as "this task is broken"
when the stack was older than the branch. The skip path was silent, so
a green suite never meant the wire had been checked either.

It moves to `frontend/test_live/`, a test root of its own outside the
only directory `flutter test` collects. The exclusion is now structural:
nothing there can rejoin the suite by being named the ordinary way. In
exchange it stops standing down — a missing stack fails in setUpAll and
a stack predating the branch fails in the case that needs it, both
naming the command that fixes them, because a skip and a pass are told
apart by nobody.

The stack was the other half. It is machine-wide, so rebuilding it to
suit one branch replaces every worktree's; the compose file already
reads ${BACKEND_PORT:-8080} and `-p` overrides its name, so a stack of
your own is two parameters rather than a second file.

Closes T021
```

## Summary

Three things, in one change because they are one problem:

```yaml
the suite is deterministic:  the live check left `frontend/test/`, which
                             is the only tree `flutter test` scans. Its
                             result no longer depends on any container
the check is honest:         every state that is not "the wire agrees"
                             is red — a missing stack, and a stack that
                             answers but predates the branch. Thirteen
                             `markTestSkipped` calls are gone
the stack can be yours:      `-p` plus `BACKEND_PORT`, documented where
                             the shared stack is documented, so a check
                             needing this branch's server no longer has
                             to replace everybody else's
```

## Changes

```yaml
frontend/test_live/live_backend_sync_test.dart:
  moved from frontend/test/integration/. Twelve per-case
  `_backendIsUp` skips replaced by one `setUpAll` that fails, naming the
  address it tried and both commands that produce a stack; the
  push-claim skip now fails the same way. `_backendEnforcesTheClaim`
  stays — it is what turns "the client kept both sides and should not
  have" into "your stack is older than the branch" — with its rationale
  rewritten, since the one it carried was "this file runs in the default
  suite". Header rewritten: what runs it, that it fails rather than
  skips, and why the directory holds no `flutter_test_config.dart`
frontend/test/integration/flutter_test_config.dart:
  deleted with its directory. It existed only to override the
  suite-wide config; outside `test/` the tool's walk reaches
  `pubspec.yaml` without finding one, so there is nothing left to
  override and a no-op file would be cargo

doc/architecture/slices/schema.yml:
  the frontend registry has two test roots. The prose says why a second
  one exists and that the root a file sits under says nothing about
  which slice owns it
frontend/doc/slices/sync/meta.yml:
  owns frontend/test_live/**
frontend/doc/slices/test-support/meta.yml, its page, doc/slices/README.md:
  the deleted config, and the title that called them "two configs"

doc/toolbox.md:
  `fvm flutter test` is now described as the one gate whose answer
  depends on nothing but the tree. Two rows added: the live check, with
  when it has to be run, and a stack of your own. The shared-stack row
  says it is machine-wide and links to the alternative
frontend/README.md, frontend/CLAUDE.md, CLAUDE.md,
frontend/doc/slices/README.md:
  three pages beyond the plan's list, each carrying a sentence about the
  command this task changes: the comments claiming `fvm flutter test`
  runs integration tests, the root page counting two by-hand checks
  against a running stack rather than three and not saying the stack is
  machine-wide, and the slice table calling test-support's owns "the
  suite's two configs"
frontend/doc/architecture/testing.md:
  the paragraph naming the check; the `HttpOverrides` trap, whose
  `binds` named a directory that no longer exists — re-aimed at both
  test trees, and rewritten to say that the shield is now the address
  rather than a file, with the two ways to undo it; and a new trap, "A
  tag excluded in `dart_test.yaml` cannot be run from the command line",
  which is what preparation established and would otherwise have been
  archived with the task
frontend/doc/slices/sync/sync.md, backend/doc/architecture/testing.md:
  both promised the check "skips itself"
backend/README.md:
  "A stack of your own" — the two parameters, what they isolate, the
  flag each check takes to reach it, and taking it down with `-v`
```

## Tests

```text
                        baseline                  after
fvm dart format .       --                        275 files, 0 changed
fvm flutter analyze     No issues found!          No issues found!
fvm flutter test        All tests passed! +1403 ~1  All tests passed! +1392
cairn arch check        no findings               no findings
cairn adr check         --                        no findings
roady task check        --                        no findings
```

**The suite lost twelve cases and its only skip.** 1403 passing plus one
skipped, against 1392 passing and no `~` at all: the twelve live cases
are the difference, and nothing in the default suite stands down any
more. The run's output does not contain the string `live_backend`.

The `~1` in the baseline is the finding worth keeping. A `keepclone`
stack had been up on `:8080` for 30 hours, healthy — and it predated the
push claim, so `a note raced between two devices keeps both sides` stood
down while the suite reported green. The defect this task is about was
live on the machine at the moment the baseline was taken.

The live check was run in both directions, and the second is the half
that had to be seen rather than argued:

```text
against a stack built from this branch (:8091)
  fvm flutter test test_live/ --dart-define=...:8091
  +12: All tests passed!                                  exit 0

against nothing at all (:9)
  fvm flutter test test_live/ --dart-define=...:9
  +0 -1: Some tests failed.                               exit 1
  Bad state: no keepclone backend at http://localhost:9
    (ClientException with SocketException: Connection refused ...)
    Start one:      cd backend && docker compose up --build -d
    Or your own:    cd backend && BACKEND_PORT=8091 docker compose
                    -p keepclone-mine up --build -d
```

The twelve include the push-claim case, which had been skipping against
the shared stack: given a stack built from this branch it passes, which
is the first time that case has actually run here.

**The isolated stack left the shared one alone**, which was checked the
only way that means anything — the shared containers were up 30 hours
before `docker compose -p keepclone-t021 up --build -d`, and still
reported `Up 30 hours (healthy)` on `:8080` after it and after
`down -v`. Its volume and network were namespaced (`keepclone-t021_*`)
and removed with it.

## Documentation

Everything that described the old arrangement was corrected in the same
pass — eleven pages, plus the registry and the schema. Nothing was left
saying the check "skips itself"; a grep for that sentence and its
wrapped halves is part of the gate, because it is wrapped across a line
break on two of the pages and a single-phrase search misses them. It
does not find a page that describes the command without making that
promise, which is how the three pages beyond the plan's list were
missed until every page naming the command had been read.

Deliberately left alone: `backend/docker-compose.yml`, which already
parameterised everything the isolated stack needs;
`backend/tool/smoke_test.py` and `frontend/tool/golden_path_check.py`,
which already take an address; and `frontend/test/flutter_test_config.dart`,
whose binding and timeout are unchanged — the live check stops meeting
them because of where it now lives.

## Follow-up

None required. One thing a reader may notice: `test_live/` holds one
file, and the plural in "cross-boundary tests" is aspirational. That is
the intended shape — the directory is the boundary, so a second live
check is added by putting it there and needs no further decision.
