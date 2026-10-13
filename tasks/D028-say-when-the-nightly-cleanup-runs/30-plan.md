# Plan: D028

## Open to veto

The maintainer was away during preparation. Each row was closed with
the default named; any can be vetoed before `ready`.

| # | Question | Default taken | Why | The other way |
|---|---|---|---|---|
| 1 | Does `docker-compose.yml` pass the variable? | Yes: `KEEPCLONE_SYNC_MAINTENANCECRON:` with no value, beside the two bounds, so it reaches the backend only when the shell sets it | The README teaches its neighbours this way; one line, and an unset shell changes nothing | Docs only: the README says Compose does not pass it and gives the second compose file `B158` used. No config change, but an operator writes a file to move one time |
| 2 | Which settings are in scope? | The clean-up's schedule only | It is the one somebody needs moved (the live tests, an operator choosing a quiet hour); the rest have no asker | Also document the sign-out's schedule and 90 days, the batch size, look-back, pull page size, checkpoints kept |
| 3 | The variable's spelling | `KEEPCLONE_SYNC_MAINTENANCECRON`, as the task, `B158`'s result and `sync.md` already have it | Confirmed on a running backend; changing it rewrites a confirmed doc | `KEEPCLONE_SYNC_MAINTENANCE_CRON`, matching how the two neighbours spell a dash; needs its own confirmation that Spring binds it to a `@Scheduled` placeholder |
| 4 | Where the operator reads it | A new `backend/README.md` section, "When the nightly clean-up runs", after "Bounding one blob" | The README's "Run it" is where every operator setting is | `doc/architecture/deployment.md`, whose table is about addresses, not server settings |
| 5 | The live-test docs | `sync.md`'s "The live tests" keeps why the case needs the clean-up and the log line, drops the second-compose-file recipe for a shell variable, and links the README; `doc/toolbox.md`'s live-test row gains one paragraph saying the stack is started with the variable or that case fails | With Compose passing it, the recipe is a workaround for a gap that no longer exists; the toolbox row today leads a reader into a failing case | Leave both: they would then describe a gap that is closed |
| 6 | Show the time zone | The README says which clock the hour is read on (I expect UTC: nothing in the image or compose sets one); no `TZ` pass-through | An operator choosing "a quiet hour" needs to know whose hour | Pass `TZ` through Compose too |
| 7 | A start-up log line naming the schedule | Not added: no code change | The lead's scope is docs and the compose file; the live case already shows the pass ran | Add an INFO line in `SyncMaintenance` at start-up; a code change and a backend test |

## Analysis

```yaml
the setting:
  application.yml:89        keepclone.sync.maintenance-cron "0 0 4 * * *"
  SyncMaintenance.kt:29     @Scheduled(cron = "${...:0 0 4 * * *}"),
                            a placeholder, not a @ConfigurationProperties
                            field
  SyncMaintenance.kt:31-38  logs a line only when a step did something:
                            "seeded N device cursor(s)", "dropped N
                            orphaned cursor(s)", "collected N delivered
                            tombstone(s)"
the stack:
  docker-compose.yml:52-62  two settings passed by name only, each with
                            a comment on what it is and why it has no
                            value
  backend/Dockerfile        sets no TZ; the base image is
                            eclipse-temurin:25-jre
the docs:
  backend/README.md:79-121  the two settings' sections, the shape to copy
  core/doc/architecture/sync.md:1783-1803
                            the variable, "the compose file does not pass
                            it", a maintenance.yml and its up command
  doc/toolbox.md:1270-1326  the live-test row; no word on the variable
  backend/doc/architecture/authentication.md:48-49
                            the sign-out at 03:30, half an hour before
                            the clean-up; stays true
  backend/doc/architecture/tombstone-collection.md
                            what the pass does: seed, sweep, collect
```

No message, binding or core change is expected: the change is one
Compose line and three pages of prose.

## Implementation Strategy

1. Add the pass-through to `docker-compose.yml`, after
   `KEEPCLONE_ATTACHMENT_MAX_BLOB_SIZE`, with a comment in the
   neighbours' shape: the property it sets, passed only when the shell
   sets it, unset means the server's own 04:00.
2. Confirm on a stack of your own, before writing the README, the facts
   the README states: the variable reaches the container and Spring
   reads it (the pass runs on the given schedule); which clock the hour
   is read on; and what the backend does with a five-field crontab
   value, which is the mistake an operator is likely to make. Write only
   what was seen.
3. Write the README section. A draft, to be corrected by step 2:

   ```markdown
   ### When the nightly clean-up runs

   Once a day, at 04:00 by default, the backend drops what no device
   needs any more: the deleted notes' tombstones every device has
   already pulled, and the place it kept for devices that are gone
   ([`doc/architecture/tombstone-collection.md`](doc/architecture/tombstone-collection.md)).
   It only frees storage; nothing a device does waits for it.
   `keepclone.sync.maintenance-cron` moves it -- through Compose,
   `KEEPCLONE_SYNC_MAINTENANCECRON`, passed on the same way:

       KEEPCLONE_SYNC_MAINTENANCECRON="0 0 2 * * *" docker compose up -d   # at the root

   The value is a Spring cron expression: six fields, seconds first, so
   the default is `0 0 4 * * *`. <What a five-field value does, as
   seen.> The hour is read on the container's clock, which is <UTC, as
   seen>. Devices silent for 90 days are signed out at 03:30, so a
   device signed out today is usually gone by tonight's clean-up;
   running it earlier than that delays a collection by a day and loses
   nothing.

   The backend logs a line only when the pass did something --
   `collected 2 delivered tombstone(s)`, for one -- so a quiet log on a
   server where nothing was deleted does not mean it did not run.
   ```

4. Rewrite `sync.md`'s paragraph from "**The collected purge needs…**"
   through the two code blocks: keep why the case needs the clean-up
   and the log line that shows it took; replace the second compose file
   with the variable set in the shell that starts the stack of your
   own, and link the README section for what the value means.
5. Add one paragraph to `doc/toolbox.md`'s live-test row: the rejoin
   after a collected purge needs the clean-up running every few
   seconds, so the stack of your own is started with
   `KEEPCLONE_SYNC_MAINTENANCECRON="*/2 * * * * *"`, linking the README
   section; without it that case fails after a minute.
6. Run the live tests on a stack started as the toolbox row now says.

Rejected on the way: a second compose file checked into the repository
(two files to keep in step for one variable); an `.env.example` line
(the two bounds are not there either, and the file's header counts
what it holds).

## Files to Modify

```yaml
docker-compose.yml:                 one pass-through and its comment
backend/README.md:                  the new section under "Run it"
core/doc/architecture/sync.md:      "The live tests": the shell
                                    variable instead of the second
                                    compose file, a link to the README
doc/toolbox.md:                     the live-test row's one paragraph
```

## Task Checklist

- [ ] Assumptions below checked against the tree.
- [ ] Pass-through added to `docker-compose.yml`.
- [ ] On a stack of your own started without the variable: the backend
      comes up and its container has no `KEEPCLONE_SYNC_MAINTENANCECRON`.
- [ ] On a stack of your own started with it: the pass runs on the
      schedule given.
- [ ] The clock the hour is read on, and what a five-field value does,
      seen on a stack of your own.
- [ ] README section written from what was seen.
- [ ] `sync.md`'s "The live tests" and the toolbox's live-test row
      updated; neither mentions a second compose file.
- [ ] The live-test row run as written, on a stack started as it now
      says, including the rejoin after a collected purge.
- [ ] Stacks torn down with `down -v`.

## Boundaries

- **No code change.** `SyncMaintenance.kt`, `InactiveDeviceSignOut.kt`
  and every other file under `backend/src/` stay as they are; no log
  line is added (veto row 7). So `./gradlew test` is not part of this
  task.
- **`application.yml` and `application-docker.yml` do not change.** The
  default stays `0 0 4 * * *` and the sign-out stays `0 30 3 * * *`.
- **`docker-compose.yml` gains one variable and its comment, nothing
  else.** No `TZ`, no other setting, no default value in the
  interpolation (`${VAR:-…}` would hand an empty or fixed value to
  Spring and override the server's own default).
- **`.env.example` does not change.** Its header counts what it holds,
  and the two bounds are not in it either.
- **`doc/architecture/deployment.md` does not change.** Its table and
  diagram are about addresses a browser uses.
- **`backend/doc/architecture/authentication.md` and
  `tombstone-collection.md` do not change**; the README links them.
- **The toolbox row's heading and its command block do not change**:
  the heading is the row's anchor. Only one paragraph is added.
- **The shared stack is never rebuilt or restarted.** Every run is on a
  stack of your own (`-p`, both ports moved), torn down with `-v`.
- **`frontend/` is not touched**, nor any message, binding or core
  source.

## Definition of done

Product checks, each a row of `doc/toolbox.md`:

```sh
WEB_PORT=<port> BACKEND_PORT=<port> docker compose -p <project> up --build -d
KEEPCLONE_SYNC_MAINTENANCECRON="*/2 * * * * *" WEB_PORT=<port> BACKEND_PORT=<port> docker compose -p <project> up --build -d
cd core && KEEPCLONE_SERVER_URL=<url> cargo test -p keepclone-core --test live_sync --test live_convergence --test live_account --test live_session --test live_attachments -- --ignored
docker compose -p <project> down -v
```

The commit passes the repository's pre-commit hook.

Assumptions about the tree at d4d93c9b, for the executor to check
before the first edit:

- `KEEPCLONE_SYNC_MAINTENANCECRON` and `maintenance-cron` appear only in
  `application.yml`, `SyncMaintenance.kt`, `authentication.md` and
  `core/doc/architecture/sync.md` (outside `frontend/`).
- `docker-compose.yml`'s backend environment ends with
  `KEEPCLONE_ATTACHMENT_MAX_BLOB_SIZE:` and passes nothing else from
  the backend's configuration.
- Nothing in `backend/Dockerfile` or `docker-compose.yml` sets `TZ`.
- `doc/toolbox.md` names the variable nowhere; `sync.md`'s "The live
  tests" is the only page with the second compose file.
- Nothing links into `doc/toolbox.md`'s live-test row by anchor.

## Risks

- **A quiet log proves nothing.** The pass logs only when a step did
  something, so a fresh stack shows no line at any schedule. The claim
  "the pass runs on the given schedule" needs something for it to do;
  the live case that waits for a collection is one that fails when it
  does not.
- **An unquoted `*/2 * * * * *` is expanded by the shell.** Every
  example quotes it.
- **The two spellings may both bind** (Spring reads a placeholder from
  the environment in more than one form). Only the documented one has
  to be shown; the other is not written down.
- **`backend/README.md` is also named by `D042`, `B194`, `B195` and
  `B163`**, in other sections. A merge conflict there is textual, not
  a disagreement.
