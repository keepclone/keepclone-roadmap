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

Decided in preparation (each a row under "Open to veto" in
`30-plan.md`):

- **Android starts the job again after a kill.** Read in AOSP's
  JobScheduler source (android14-release and main, 2026-10-18), as
  `F157`'s preparer read it: a job whose process dies while it runs is
  rescheduled, and dropped only after Task Manager's Stop. A low-memory
  kill and a `kill -9` take the same path, so the emulator can show it;
  a vendor build cannot be checked here. No WorkManager is needed.
  Below Android 14 the service does not restart (V1).
- **The core handed over.** The job starts the screenless engine only
  in a process that has had no engine (V2). The engine that registered
  last is the one Kotlin talks to; the other's relay stops, and its
  engine is destroyed once its Dart is done (V7).
- **Plugins without a screen.** Only the keystore, the paths and the
  app's upload channel are used there; none needs an activity.
- **A job Android stops while the process lives** stays as `F157`
  leaves it: the picture goes at the next hand-out point (V9).
- **The cost of a start** is recorded by the device check.

# Open questions

- **The restart opens the account as usual (`Signal` S1 in
  `30-plan.md`).** `Open` reads the keyring with nobody present and
  runs a sync pass, so edits waiting on the phone go out too. That is
  the trade `ADR-0021` r4 says is decided together with a strong
  biometric lock. Recommended: accept it and say so in ADR-0021's
  revision; the other answer is a core change that opens without
  sending edits.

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
- AOSP `frameworks/base`, `apex/jobscheduler/service/.../job/`
  `JobServiceContext.java` and `JobSchedulerService.java`
  (android14-release and main, read 2026-10-18): a job whose process
  dies is rescheduled; a user-visible job without a notification 10 s
  after it starts is stopped with an ANR
- `F156`'s and `F157`'s `30-plan.md`: "What F157 and F158 need from
  this port" and "For F158: does Android start the job again after a
  kill"
- `core/crates/keepclone-core/src/enrolment.rs` (`opening_reads`) and
  `account.rs` (`bootstrap`): `Open` reads the keyring and runs a pass
