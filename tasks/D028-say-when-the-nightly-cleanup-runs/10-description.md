# Say how to change when the server's nightly clean-up runs

# Abstract

The server's nightly clean-up (04:00 by default) can be moved by a
setting, but its environment variable, `KEEPCLONE_SYNC_MAINTENANCECRON`,
is not in the backend's README, where an operator looks, and Docker
Compose does not pass it to the server. The one place that names it is
the core's live-test notes, which work around Compose with a second
compose file; an operator, or a developer running those tests, has to
find both facts there or in the server's configuration file.

# Context

Found in `B158`'s preparation, 2026-09-26: its live convergence case
needs a backend whose maintenance runs every few seconds. `B158` landed
and recorded how, for that test only.

## Where it is, at d4d93c9b

```yaml
backend/src/main/resources/application.yml:85-89:
  keepclone.sync.maintenance-cron: "0 0 4 * * *", with a comment on
  what the pass does and why 04:00
backend/src/main/kotlin/com/keepclone/backend/sync/SyncMaintenance.kt:29:
  @Scheduled(cron = "${keepclone.sync.maintenance-cron:0 0 4 * * *}")
backend/doc/architecture/authentication.md:48-49:
  names the property and its 04:00, beside the sign-out's 03:30
core/doc/architecture/sync.md, "The live tests" (1783-1803):
  names the property and KEEPCLONE_SYNC_MAINTENANCECRON, says the
  compose file does not pass it, and gives a second compose file
  outside the repository as the way in (B158's)
```

## Where it is not

```yaml
backend/README.md:
  "Bounding what an account stores" (79-105) and "Bounding one blob"
  (107-121) document a backend setting for an operator, each with its
  Compose variable passed only when the shell sets it; nothing on the
  clean-up
docker-compose.yml:41-62:
  the backend's environment names KEEPCLONE_WEB_URL,
  KEEPCLONE_ACCOUNT_STORAGE_DEFAULT_BYTES and
  KEEPCLONE_ATTACHMENT_MAX_BLOB_SIZE; nothing else reaches it
doc/toolbox.md, the live-test row (1270-1326):
  runs every live test, but does not say that one of them, the rejoin
  after a collected purge, fails unless the stack was started with the
  clean-up running often
```

## Decided (by default, open to veto; `30-plan.md` lists each)

- **Compose passes the variable**, the way it passes the two bounds:
  named without a value, so it reaches the backend only when the shell
  sets it. A setting an operator can move should be movable the way
  the README already teaches for its neighbours. This is the one
  configuration change; the server's own configuration does not change.
- **Only the clean-up's schedule.** The other `keepclone.sync.*` and
  `keepclone.auth.device.*` settings (batch size, look-back, pull page
  size, checkpoints kept, the sign-out's schedule and its 90 days) stay
  undocumented for an operator; nothing needs them moved today.
- **The name stays `KEEPCLONE_SYNC_MAINTENANCECRON`**, the form `B158`
  confirmed on a running backend and wrote down, though the two
  neighbours spell a dash as an underscore.
- **The live-test notes point at the README** instead of carrying their
  own recipe, and the toolbox's live-test row says the stack for it is
  started with the variable.

## Milestone

v2.1, "docs and tests that say what the code does". Nothing a person
using the app meets; it is for whoever runs a server of their own or
the live tests.

# Goal

Someone running the backend can find, in the backend's own README, that
the clean-up's schedule is a setting, what its environment variable is,
how to write a value and how to hand it to a Compose stack; and the
live tests' docs send a developer there instead of to a workaround.

# Acceptance Criteria

- `backend/README.md` names `keepclone.sync.maintenance-cron`, its
  default, the form of a value, which clock the time is read on, what
  the pass does, and the environment form
  `KEEPCLONE_SYNC_MAINTENANCECRON`, confirmed against a running backend
  (the result says how).
- A Compose stack started with the variable set in the shell runs the
  clean-up on the schedule it names; one started without it runs at the
  server's default, and the backend container is not handed the
  variable at all.
- `core/doc/architecture/sync.md`'s "The live tests" and
  `doc/toolbox.md`'s live-test row say the stack for the live tests is
  started with the variable, point at the README for what it is, and no
  longer describe a second compose file.
- No change to code, to `application.yml`, to a message, a binding or
  the core.

# Evidence

- `B158`'s result: the live case, and the variable confirmed by
  `printenv` in the container and by the backend logging "collected 2
  delivered tombstone(s)" seconds into the test.
- The grep and the lines above, at d4d93c9b.
