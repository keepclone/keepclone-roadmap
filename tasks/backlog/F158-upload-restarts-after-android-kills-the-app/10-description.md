# Finish a picture upload after Android kills the app, without opening it

# Abstract

After F157, an upload Android stops by killing the app, mostly when the
phone is short of memory, waits until the person opens the app again;
until then their other devices do not get the picture. RFC011 d
promised it would finish on its own. Android starts the job again, the
job starts the core with no screen, and the core orders every owed
picture again; the start without a screen is also what iOS needs when
it relaunches the app.

# Context

Part C of `F155`, split on 2026-10-18; it builds on `F157`'s job.
`RFC029` (accepted, c) chose this shape over a saved queue with a
token copy:

```text
SD — after a kill

Android        job (Kotlin)      Flutter engine, no screen   core
  | restarts     |                    |                        |
  |------------->| start engine ----->| start core ----------->| token read
  |              |                    |                        | through the
  |              |<-- order ----------|<-- owed pictures ------| plugin
  |              |-- PUT ...          |                        |
  |              |-- answer --------->|-- answered ----------->|
  |              | nothing owed: stop |                        |
```

The core's owed marks are the queue, so nothing else is saved and the
token stays where `ADR-0008` puts it. A repeated upload is harmless: a
PUT of stored bytes answers 200 and writes nothing. Immich does the
same on Android: a WorkManager worker starts a headless Flutter engine
and runs its Dart upload code (`RFC011`'s Background).

Open for the preparation:

- **Whether Android starts the job again after a low-memory kill.**
  Android's user-initiated job page asks an app to restore its state
  when `onStartJob` is called again, but no page says the job is
  rescheduled after the process dies; RFC029's review left it
  unverified. If it is not, the mechanism that restarts it is this
  task's question, against `F155`'s boundary "no WorkManager, no new
  dependency".
- **The core handed over.** The core is one per process
  (`core/bindings/flutter/src/actor.rs`, `ACTOR`); a second `start`
  re-subscribes and drops the previous sink. When the person opens the
  app while the screenless engine runs, the screen's engine takes the
  core over, and the background relay hands over or stops cleanly.
- **Plugins without a screen.** One that needs an Activity fails in a
  screenless engine; the secure-storage plugin needs only the app
  context.
- **A job Android stops while the process lives** (`F155`'s V7: the
  network goes, the picture waits for the next open). Its reason, that
  the core does not run in the background, is weaker once it can;
  whether the same restart covers it is this task's call.
- **The cost of a start**: the engine, Dart, the core and its first
  sweep (about 0.4 s at 10,000 notes on the host,
  `core/doc/architecture/application-api.md`), right after a kill for
  memory.

# Goal

After Android kills the app during an upload, the owed pictures go up
without the person opening the app, through a start of the core with
no screen that is written so an iOS relaunch can use it too. Nothing
new is written to hold the token or the queue.

# Acceptance Criteria

- On the emulator, a kill during an upload with the app not opened
  again: the picture lands on the account.
- Started again with nothing owed, the job ends at once and its
  notification goes.
- Opening the app while the screenless engine runs leaves one core, no
  lost answer and no crash; the upload finishes, or goes again once.
- Nothing the shell writes holds the device token or the queue;
  `ADR-0008` is unchanged.
- The shell's sync page says how the job restarts, how the core starts
  without a screen and how the screen takes it over; what an iOS
  relaunch would call is named there.
- The mobile gate in `mobile/CLAUDE.md` is clean.

# Evidence

- `RFC029` (accepted, c) and its engineering review: the Android pages
  on process lifecycle and user-initiated data transfer, and what they
  do not say
- `RFC011`'s Background: Immich's `BackgroundWorker.kt` and its
  headless engine
- `core/bindings/flutter/src/actor.rs`: one session per process, and a
  second `start` re-subscribes
