# Result — D028

## Commit

Committed on `doc/D028-say-when-the-nightly-cleanup-runs` as `4a0acbfe`,
cut from main `fee46e69` and rebased onto main `cac8f57f` without
conflicts, with the maintainer's permission passed on by the lead. The
pre-commit hook ran on the commit before the rebase: "no findings" three
times. After the rebase, `cairn arch check`, `cairn adr check` and
`roady task check` each said "no findings".

```text
doc(backend): say how to move the server's nightly clean-up

The clean-up's schedule is a setting, but nothing an operator reads
named it, and Compose did not pass its variable on, so the live-test
notes sent a developer to a second compose file of their own.

Compose now passes KEEPCLONE_SYNC_MAINTENANCECRON when the shell sets
it, like the two size bounds. The backend's README says what the pass
does, the six-field value, that a five-field one stops the backend
from starting, and that the hour is UTC, each seen on a running stack.
The live-test notes and the toolbox's live-test row start the stack
with the variable and point at the README.

Closes D028
```

Steps the lead took over (task-execute, "Under a lead"): `roady task
start`, `roady task review` and the store commit. This file and the log
are left uncommitted in the store for the lead.

## Summary

One Compose line and three pages of prose. Compose passes
`KEEPCLONE_SYNC_MAINTENANCECRON` to the backend only when the shell sets
it. `backend/README.md` gains "When the nightly clean-up runs". The
live-test notes in `sync.md` and the toolbox's live-test row now start
the stack with the variable and link the README; the second compose file
is gone from both. Every fact the README states was seen on a stack of
this branch.

## Acceptance Criteria

```yaml
- criterion: backend/README.md names the property, its default, the
    form of a value, the clock, what the pass does and the environment
    form, confirmed against a running backend
  evidence:
    README: "### When the nightly clean-up runs" (backend/README.md
      123-152) names keepclone.sync.maintenance-cron, 04:00 /
      `0 0 4 * * *`, six fields seconds first, UTC, the tombstones and
      the record of how far each signed-out or revoked device had
      pulled, and
      KEEPCLONE_SYNC_MAINTENANCECRON. The base has no such section.
    environment form: stack started with
      KEEPCLONE_SYNC_MAINTENANCECRON="*/2 * * * * *"; `docker exec
      keepclone-d028-backend-1 printenv KEEPCLONE_SYNC_MAINTENANCECRON`
      printed `*/2 * * * * *`, and the backend logged "collected 2
      delivered tombstone(s)" at 17:56:42Z during the live run
    clock: stack started with "0 53 17 * * *", one device enrolled and
      never pulled; the backend logged "seeded 1 device cursor(s)" at
      2026-10-13T17:53:00.037Z, while the host's `date` read 19:53 CEST.
      Read on the host's zone it would not have run until 17:53 CEST,
      two hours later. The container's /etc/localtime is Etc/UTC
    five-field value: stack started with "0 4 * * *"; the backend never
      answered /actuator/health, logged "Encountered invalid @Scheduled
      method 'run': Cron expression must consist of 6 fields (found 5
      in "0 4 * * *")" nine times, and `docker compose ps` showed
      "Restarting (1)" after 3 restarts

- criterion: with the variable set the clean-up runs on its schedule;
    without it the server's default stands and the container is not
    handed the variable
  evidence:
    with: the line above, and the live case that waits for a collection
      (a_rejoin_after_a_collected_purge_forgets_it_and_keeps_the_edit)
      passed in the full live row
    without: two stacks started with no variable; `printenv` in the
      backend container lists no KEEPCLONE_SYNC_MAINTENANCECRON (exit 1
      for the name alone). A device enrolled and never pulled got no
      "seeded" line in 77 s, and the collected-purge case run alone
      failed with "no tombstone collected in 60 s" (67.4 s, exit 101)
    compose rendering (can fail on the base): with the variable set in
      the shell, `docker compose config` on the base file at fee46e69
      shows no KEEPCLONE_SYNC_MAINTENANCECRON; on the branch's file it
      shows `'*/2 * * * * *'`, and `null` (not passed) when unset

- criterion: sync.md's "The live tests" and toolbox.md's live-test row
    say the stack is started with the variable, point at the README and
    no longer describe a second compose file
  evidence:
    `git grep -e maintenance.yml -e "second compose" -e MAINTENANCECRON`
    over the four files: on fee46e69 it finds the second compose file
    in sync.md (1786-1800) and nothing in toolbox.md; on the branch,
    sync.md 1827-1835 (the shell variable and the up command) and
    toolbox.md 1339 (the new paragraph), at 4a0acbfe, no maintenance.yml. Both link
    backend/README.md#when-the-nightly-clean-up-runs

- criterion: no change to code, application.yml, a message, a binding
    or the core
  evidence:
    `git diff --stat cac8f57f 4a0acbfe`: backend/README.md,
    core/doc/architecture/sync.md, doc/toolbox.md, docker-compose.yml
    and nothing else
```

## Changes

```yaml
docker-compose.yml: KEEPCLONE_SYNC_MAINTENANCECRON with no value after
  the two size bounds, with a comment in their shape
backend/README.md: "When the nightly clean-up runs", after "Bounding
  one blob": what the pass does, the variable, a quoted example, six
  fields, what five fields do, UTC, the 03:30 sign-out, and that a
  quiet log proves nothing
core/doc/architecture/sync.md: "The live tests" starts the stack of
  your own with the variable in the shell and links the README; the
  second compose file and its up command are gone; why the case needs
  the clean-up and the log line that shows it are kept
doc/toolbox.md: one paragraph in the live-test row, before its command
  block; heading and command block unchanged
```

## Tests

```yaml
stacks (all `-p keepclone-d028`, WEB_PORT=9028 BACKEND_PORT=8028,
  each torn down with `down -v`; nothing of the project left after):
  without the variable: up, healthy, variable absent, no pass in 77 s
  "0 53 17 * * *": pass ran at 17:53:00Z (UTC)
  "0 4 * * *": backend restarts in a loop, never healthy
  "*/2 * * * * *": variable present; full live row run against it
  without the variable, again: the collected-purge case alone fails
  after the rebase onto cac8f57f, "*/2 * * * * *": the collected-purge
    case alone passed (1 passed, 3.50 s), "collected 2 delivered
    tombstone(s)" in the backend's log
live row, as doc/toolbox.md now says, KEEPCLONE_SERVER_URL=http://localhost:8028:
  live_account: 6 passed
  live_attachments: 4 passed
  live_convergence: 20 passed (including the collected-purge rejoin)
  live_session: 2 passed
  live_sync: 5 passed
  total: 37 passed, 0 failed
cargo test (the whole suite, run to warm the build): all ok
pre-commit hook: ran on the commit, "no findings"
not run: ./gradlew test (no backend code changed; the plan's Boundaries
  leave it out)
```

## Documentation

Updated: `backend/README.md`, `core/doc/architecture/sync.md`,
`doc/toolbox.md`. Left alone, as the Boundaries say:
`backend/doc/architecture/authentication.md`,
`tombstone-collection.md` (both linked from the README),
`doc/architecture/deployment.md`, `.env.example`, `application.yml`.

## Follow-up

None filed.

Noticed: `backend/doc/architecture/authentication.md:49-50` says "The two
used to run inline", a history sentence; the Boundaries kept the page
unchanged.
