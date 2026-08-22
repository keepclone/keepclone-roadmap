# Log

## Baseline, before the first edit

```text
cd frontend && fvm flutter analyze     No issues found! (8.6s)
cd frontend && fvm flutter test        All tests passed!  +1403 ~1
cairn arch check                       no findings
```

The grep lines all hit, as they must before the move: the check is in
`frontend/test/`, `frontend/test/integration/` exists, 13
`markTestSkipped` calls in the file, and nine pages carry the promise
that it "skips itself".

**The stack this baseline ran against predates the push claim.** A
`keepclone` stack had been up on `:8080` for 30 hours, healthy, api
version 1 — current enough that all twelve live cases passed, and old
enough that `_backendEnforcesTheClaim` returned false: the one `~1` in
that run is `a note raced between two devices keeps both sides` standing
down. So the very state this task is about was live on the machine while
the baseline was taken, and the suite reported it as green.

That is worth having on the record for the gate: once the skip becomes a
failure, this task's own live run cannot be done against the shared
stack. It needs one built from the branch — which is what the isolated
stack in the gate is for, and an unplanned demonstration that the second
half of this task was not optional.

## The plan's file list was three pages short

The plan named eight documentation pages. Three more carried the same
claim and had to be corrected with them:

```yaml
frontend/doc/slices/README.md:   the slice table called test-support's
                                 owns "the suite's two configs"
frontend/CLAUDE.md (line 29):    `fvm flutter test  # unit + widget +
                                 integration tests`
CLAUDE.md (root):                the same comment, and "Two checks run
                                 by hand against a running stack" — now
                                 three, and the paragraph did not say the
                                 stack is machine-wide
```

None is a scope change: each is a sentence describing the command this
task changes, and leaving it would have left the repository asserting
the arrangement that was just removed. The gate's grep found none of
them — it looks for the promise to *skip*, and these say nothing about
skipping. What found them was reading every page that names the command.

## `cairn arch check` fails on a trap's `binds`, not only on ownership

Worth knowing before moving a directory again. The move made
`frontend/test/integration/**` match nothing, and the check reported it
against the trap in `frontend/doc/architecture/testing.md` — before the
slice registry was touched at all. So the order that works is: move, run
`arch check`, and let it list what the move invalidated; ownership and
traps come back in the same pass.

## Where the `dart_test.yaml` finding went

Preparation established that `@Tags` plus `exclude_tags` cannot express
an opt-in here — `flutter test` exposes no `--configuration` and
`Configuration.merge` unions `excludeTags`, so the exclusion cannot be
lifted from the command line. That is a fact about the framework, not
about this task, and it would have been archived with the task
directory. It is now a trap in `frontend/doc/architecture/testing.md`,
beside the one about the binding's `HttpOverrides`, binding both test
trees — so the next person to reach for tags meets it before spending
the afternoon.
