# Say how an operator sets when the server's maintenance pass runs

# Abstract

The backend's nightly maintenance pass (seed device cursors, drop
orphaned ones, collect delivered tombstones) runs on
`keepclone.sync.maintenance-cron`, 04:00 by default. Its environment
form, `KEEPCLONE_SYNC_MAINTENANCECRON` under Spring's relaxed binding,
is written nowhere, and Compose would not pass it to the container
anyway: `.env.example` says Compose reads exactly seven variables, and
this is not one. Someone who needs the pass to run often — a live test
of tombstone collection, as `B158`'s is — has to find the property in
`application.yml` and work out both facts alone.

# Context

Found in `B158`'s preparation, 2026-09-26: its live convergence case
needs "a backend whose maintenance runs every few seconds
(`keepclone.sync.maintenance-cron`, whose environment form under
Spring's relaxed binding is `KEEPCLONE_SYNC_MAINTENANCECRON`; the
executor confirms the name against the stack it starts, and says how
in `doc/toolbox.md`'s live-test row or `sync.md`'s "The live tests")".

## Where it is, at 2ad2b39b

```yaml
backend/src/main/resources/application.yml:84-89:
  keepclone.sync.maintenance-cron: "0 0 4 * * *", with a comment on
  what the pass does and why 04:00
backend/src/main/kotlin/com/keepclone/backend/sync/SyncMaintenance.kt:29:
  @Scheduled(cron = "${keepclone.sync.maintenance-cron:0 0 4 * * *}")
backend/doc/architecture/authentication.md:49:
  names the property and its 04:00, beside the sign-out's schedule
```

## Where it is not

```yaml
grep MAINTENANCECRON / maintenance-cron over backend/, doc/,
  docker-compose.yml, .env.example: only the three lines above
backend/README.md:
  "Bounding what an account stores" (75-101) is the one place a
  backend setting is documented for an operator, with its Compose
  variable and a note that Compose passes it only when the shell sets
  it; "A stack of your own" (103-141) is where a test stack is
  started
doc/architecture/deployment.md:
  "The two variables, and why there are two" lists
  KEEPCLONE_BACKEND_URL and KEEPCLONE_WEB_URL only
docker-compose.yml:40-52:
  the backend's environment names KEEPCLONE_WEB_URL and
  KEEPCLONE_ACCOUNT_STORAGE_DEFAULT_BYTES; nothing else reaches it
.env.example: "Compose reads exactly these seven"
doc/toolbox.md: KEEPCLONE_* rows for the tests' own variables, none
  for the backend's schedule
```

## Overlap with B158

`B158`'s executor is told to confirm the name and write how to use it
into `doc/toolbox.md`'s live-test row or the live-tests section. If
that lands first, this task is the operator's half: the backend's own
README, and whatever the toolbox row then points at.

## Open questions

- Documentation alone cannot make the variable reach a Compose stack.
  Either the page says how to set it without Compose passing it (a
  Compose override file, or the backend run by hand), or
  `docker-compose.yml` passes it the way it passes the storage bound —
  a configuration change, which takes this out of docs-only. The
  lead's filing says docs-only; the executor asks before touching
  Compose.
- The neighbouring `keepclone.sync.*` settings in `application.yml`
  (the pass's batch size and look-back, the pull page size) are just
  as undocumented for an operator. In scope, or only the one a test
  needs?

## Milestone

v2.1. Nothing a person using the app meets; it is for whoever runs a
stack of their own or a live test, and `B158`'s executor records the
name for that test either way.

# Goal

Someone running the backend can find, in the backend's own docs, that
the maintenance pass's schedule is a setting, what its environment
variable is, and how to hand it to the stack they start.

# Acceptance Criteria

- `backend/README.md` names `keepclone.sync.maintenance-cron`, its
  default, what the pass does, and the environment form
  `KEEPCLONE_SYNC_MAINTENANCECRON`, confirmed against a running
  backend (the result says how).
- It says how the variable reaches a Compose stack, or that Compose
  does not pass it and what to do instead.
- `doc/toolbox.md`'s live-test row points at it rather than repeating
  it, if `B158` wrote the name there.
- No code or configuration changes unless the open question above was
  answered otherwise.

# Evidence

- `B158`'s `30-plan.md`, the live convergence case ("By hand, and
  recorded in the result").
- The grep and the lines above, at 2ad2b39b.
