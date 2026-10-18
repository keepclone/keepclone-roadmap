# F158 plan: after Android kills the app, the job starts the core with no screen

Prepared 2026-10-18 under the v2.1 lead, from main `f27ca811`, on
F156's prepared plan (the port, not yet built), F157's prepared plan
(the Android job, not yet built), RFC029 c and F155's V6. One question
has a signal and is not defaulted ("Signal"); the plan is written on
its recommended answer, and the lines that change under the other
answer are marked **[S1-B]**. Every other open point is closed by a
default in "Open to veto".

Words used below (F156's and F157's, plus three):

```yaml
order, answer, start report, relay, platform mover, the job:
                as in F157's plan, "Words used below"
screenless engine: a Flutter engine the job starts in its own process,
                with no activity and no widgets, running one Dart
                function of the app's (not main)
the start without a screen: what that function does: start the core,
                open the account, send the start report, tell Kotlin
                the report is answered ("settled")
current engine: the engine that registered the app's upload channel
                last; Kotlin talks to it and to no other
```

## Signal

**S1. The start without a screen opens the account as usual, so it
reads the keyring with nobody present and runs a full sync pass in the
background.** `Command.Open` reads the keyring and the token
(`enrolment.rs:578-600`) and bootstraps, which on a bound device is "a
pass" (`account.rs:285-299`): the edits waiting in the outbox go out
too. RFC029 c says "Dart starts the core as usual", so this is what the
maintainer chose, but neither RFC029 nor RFC011 names it, and F157's
V17 writes into ADR-0021 that "a sealed picture needs the token and no
key, so the biometric trade the ADR names does not arise". For the
restart it does arise: ADR-0021 r4 says an unattended start needs the
keyring readable with no user present, and that this pair is decided
together.

From the person's side: a picture was uploading, Android killed the
app, and it comes back on its own. Under A, any note edit they made
just before also reaches their other devices. Nothing changes in what
they see. The cost is on the record: a future platform-enforced
biometric lock on the keyring would make this restart fail, and the
picture would wait for the next open as it does after F157.

| | A (recommended) | B |
|---|---|---|
| What | The restart opens as usual. ADR-0021's revision says so: the restart reads the keyring with nobody present, and its first pass sends waiting edits as well as letting the pictures go; a platform-enforced lock on the keyring would make it fail into "the next open" | A new core command (or an `Open` flag) that opens the account without sending edits; the keyring is still read, because the account cannot open without it |
| Gains | No core change; F156's port as planned; edits get out after a kill too, which ADR-0021 r3 calls the one reason worth background work | Keeps "there is no background sync" literal for edits |
| Costs | ADR-0021 r4's trade is taken for this one path, in writing; F157's V17 sentence must not claim the trade "does not arise" | A core task beside F156 (new `Open` variant, its tests, the bindings regenerated); the keyring is read anyway, so the biometric question stays |

**Recommendation: A.** The keyring read is unavoidable under RFC029 c,
so B buys only the edit half, at the price of a core change. The
restart fails safe under a future strong lock.

What it needs from F157: V17's reason line ("does not arise") is true
for the in-memory job and false for the restart. Either F157 words it
so, or F158 corrects it in its revision (this plan's default, step 9).

## Open to veto

| # | Default | Why | The other choice |
|---|---|---|---|
| V1 | Only the job restarts (Android 14 and later). The data-sync service below 14 stays `START_NOT_STICKY` (F157 V6): after a kill there, the picture goes at the next open. The sync page says so | The job's restart is Android's own (AOSP, below). A sticky service restarted on 12-13 must call `startForeground` from a process Android started in the background, which is not verified, and no API 33 image is installed here (F157 V20) | `START_STICKY` on the service with the same start without a screen, checked on an API 33 image |
| V2 | `PictureUploadJob.onStartJob` starts the screenless engine when nothing is held **and no Flutter engine has registered the channel in this process**. Otherwise F157's V7 stands: nothing held, return `false` | A process the job started after a kill has had no engine; a living process whose queue is empty has nothing owed that its own engine has not already reported | Start it whenever nothing is held and no engine is attached now: a living process whose screen engine went would start a second core client for nothing |
| V3 | A second engine (`FlutterEngine(applicationContext)`, plugins registered automatically) runs a Dart function `@pragma('vm:entry-point')` in `lib/main.dart`, beside `main`. It shares `main`'s setup (logging, library load, directories, the client, the relay) through one function both call, and never calls `runApp` | RFC029 c and F155 V6: "the screen's engine takes the core over". The function is plain Dart over the relay's platform interface, so an iOS relaunch can run the same function in its own headless engine | Cache this engine and let `MainActivity` attach to it (`provideFlutterEngine`): one engine, no takeover, but the UI then runs on a `main` that started without a screen, and `MainActivity` changes how it owns its engine |
| V4 | The library load and the TLS verifier set-up move into one Kotlin object (`CoreLibrary.ensureReady(context)`, once per process, safe to call twice), called from `MainActivity.onCreate` and before the screenless engine runs Dart. The JNI function in `core/bindings/flutter/src/android.rs` is renamed to that object's class, with its doc comment | In a process the job starts, `MainActivity.onCreate` never runs (F157's "For F158"). Without the set-up the verifier panics at the first TLS request ("Expect rustls-platform-verifier to be initialized", rustls-platform-verifier 0.7.0 `src/android.rs:88-90`); `init_with_env` is `get_or_try_init`, so a second call is harmless (`:97-98`). The JNI name binds the class (`android.rs:45`), so the call cannot move off `MainActivity` without the rename | Keep the symbol and declare the function `@JvmStatic external` in `MainActivity`'s companion (no Rust change; the job's path then calls into an activity class it never shows); or an `Application` subclass (runs for every process start, and replaces the manifest's `${applicationName}`) |
| V5 | The notification follows F157's V8 (posted about 2 s after `onStartJob` unless the job has ended). While nothing is held yet it says "Uploading pictures" (a new string, no count); it changes to F157's "Uploading N pictures" when orders arrive. Started with nothing owed and settled within the 2 s, nothing is shown | Android stops a user-initiated job with no notification 10 s after it starts executing, and treats it as not responding: `onSlowAppResponseLocked(..., "required notification not provided", triggerAnr true)` (AOSP `JobServiceContext`, main, `handleOpTimeoutLocked`). The start (engine, Dart, `Start`, `Open` over the network) can take longer than 10 s, and the count is unknown until the report is answered | Post at once in `onStartJob` with the count-less words: a flash on every restart that finds nothing owed |
| V6 | The start without a screen, in `lib/sync/`: `Start`; `Open` when the phase is `Enrolled`; when the phase is `Open`, tell the relay "moved into open" (F157 V12), which sends the start report; once the report is replied, tell Kotlin `settled`. A refused `Start` or `Open`, `NoAccount`, or a stale engine (V7): `settled` with nothing sent. A refusal because the keystore did not answer is sent again after 1 s and 3 s, as the start route and the opening screen do | F156: the orders a command hands out reach the shell before its reply, so after the report's reply "nothing held" means nothing owed. A cold process started by the job is the "phone answers late" case the route's two pauses are for (`main.dart:218-221`, `opening_screen.dart`). No `Lifecycle` is sent and no pass is asked for: nothing in that engine runs a timer, and F156 V4 hands out whatever the lifecycle | No retries: a slow keystore makes the picture wait for the next open |
| V7 | Kotlin keeps one current engine: the last to register the channel. Answers go to it only; a call from any other engine (`held`, `taken`, `handOut`, `cancel`, `settled`) is refused, and a refused relay stops. The screenless relay also stops when its event stream ends (the screen's `start()` re-subscribes and drops the old sink, `actor.rs:199-249`). The screenless engine is destroyed only once its Dart says it is done (settled or stopped), or when the job ends, or at V8's bound | Two engines' commands are not ordered against each other (`core/doc/architecture/bindings.md`, "Two `dispatch` calls are not ordered by frb"). Refusing a stale `taken` keeps the answer held, so the screen's report carries it and no answer is lost; a stale `handOut` refused leaves a picture owed and not held, which the screen's report hands out again. Destroying the engine at once could leave the core waiting on a keystore callback into a dead isolate in the middle of `Open`, and every later `start()` waits behind it (`actor.rs:234-249` holds the slot while the re-subscribe waits) | Destroy the screenless engine as soon as the screen's engine registers |
| V8 | Kotlin ends a screenless start that has neither settled nor received an order within a bound (the executor picks: longer than an `Open` over a slow link, at most 5 minutes), destroys its engine and ends the job | A Dart throw before `settled` must not hold the process and the notification for ever ("never fail silently": the job logs it under the tag `keepclone`) | No bound: a stuck start is ended only by Android |
| V9 | A job Android stops while the process lives (the network goes) is not restarted: F157's V6 stands, and the picture goes at the next hand-out point | Covering it means a second start report inside one opening, which F156 does not define, or a background hand-out the core does not have; both are F156's scope, not this task's | `onStopJob` returns `true` and the restarted job asks the relay for a new report (a change to F156's port) |
| V10 | The screenless engine logs as `main` does: `logcat` and the log on the phone, at the level the person chose | The person's log should show what happened while the app was away. Two engines append to the same file only during a takeover; a trim in that window may drop the other's lines (Risks) | `logcat` only |
| V11 | ADR-0021: F158 edits `built_note` only (the restart leaves the "not built" list; F040's outbox job stays), and, under S1-A, adds a dated revision with S1's sentences and corrects the "does not arise" line if F157 landed it. `built` stays `partial`. The executor drafts it and names it in `50-result.md` for the maintainer | Records state the target; F157's V17 already names the restart as the target. ADR-0021's claims are all `logical`, so an agent re-derives and proposes (`doc/adr/00-RULES.md`, "What an agent may change") | — |
| V12 | No Kotlin unit tests (F157 V13); the Dart claims run against the shared fake core and a fake platform mover; the Kotlin is checked on the emulator | `doc/toolbox.md` has no row for Android JVM tests | A `./gradlew test` row |

## Analysis

What the tree does today (main `f27ca811`); F156's and F157's parts
are their plans', not yet in the tree:

```yaml
mobile/lib/main.dart:
  65-111 main: logging, loadCoreLibrary (80), support directory, the
    client (87-91), forwardCoreLines (92), startOver, runApp
  217-369 PhaseRoute: Start with two retries (218-265), _settle sees
    each move into open once (360-369)
mobile/lib/auth/opening_screen.dart: sends Open by itself, with the
  same two retries for a keystore that did not answer
mobile/lib/core/bridge_core_client.dart:
  43-48 events: a broadcast stream over start()'s stream; it ends when
    the core drops the sink
  59-73 starting
mobile/android/app/src/main/kotlin/dev/keepclone/keepclone/MainActivity.kt:
  18 external initRustlsVerifier on the activity; 20-25 onCreate loads
  the library and sets up the verifier; 31-36 two channels registered
mobile/android/app/src/main/AndroidManifest.xml: 14
  android:name="${applicationName}" (no Application subclass)
core/bindings/flutter/src/android.rs: 45
  Java_dev_keepclone_keepclone_MainActivity_initRustlsVerifier; the
  doc comment (35-37) says Kotlin declares it on MainActivity
core/bindings/flutter/src/actor.rs:
  197 ACTOR, one per process; 216-249 start: a live thread
    re-subscribes (new sink, new store closures), else spawns
core/bindings/flutter/src/api.rs: 104 start
core/crates/keepclone-core/src/application/session.rs:
  240-252 phase rules: Open while Open is AccountAlreadyOpen; 264
  start; 422 open: bootstrap inside the command
core/crates/keepclone-core/src/enrolment.rs: 578-600 opening_reads:
  the keyring and the token from the store
core/crates/keepclone-core/src/account.rs: 285-299 bootstrap: on a
  bound device, a pass ("what is due goes out")
doc/adr/0021-foreground-sync-and-best-effort-delivery.md: built partial,
  built_note "platform-scheduled background delivery is deferred"
```

After F156 and F157, as their plans say:

```yaml
F156 ("What F157 and F158 need from this port"):
  - a fresh process: start(), Start, Open, then UploadsHeld with
    nothing held hands out every owed picture whatever the lifecycle;
    the orders arrive before the report's reply
  - a second engine in the same process: Start clears the out set and
    the next report rebuilds it from what Kotlin holds
F157:
  - V7: PictureUploadJob.onStartJob with nothing held returns false;
    "the one place F158 replaces"
  - V12: one relay per client, built in main; PhaseRoute tells it at
    each move into open; it sends the report, then answers
  - the queue is one process-wide Kotlin object; the channel is
    registered per engine in configureFlutterEngine
  - V8: the running notice after about 2 s; V11: the file copies in
    noBackupFilesDir/outgoing, asked of Kotlin over the app's channel
  - V17: ADR-0021 revised to the target, the restart named not built
```

What is true of the platform, and from where:

```yaml
read by this preparer, AOSP frameworks/base,
  apex/jobscheduler/service/java/com/android/server/job/, branches
  android14-release and main, fetched 2026-10-18:
  - JobServiceContext.onServiceDisconnected and onBindingDied call
    closeAndCleanupJobLocked(needsReschedule = true) (main 1057-1090;
    android14-release 990-1023)
  - JobSchedulerService.getRescheduleJobForFailureLocked drops the job
    only for INTERNAL_STOP_REASON_USER_UI_STOP on a user-visible job
    (main 3006-3017; android14-release 2781-2792); a death counts as a
    system stop, and the first two give no delay
    (numSystemStops / SYSTEM_STOP_TO_FAILURE_RATIO)
  - a user-visible job must set its notification within 10 s of
    executing (NOTIFICATION_TIMEOUT_MILLIS; mAwaitingNotification set
    when the job starts, main 390), else a stop with an ANR and a
    reschedule
  - onStartJob must return within 8 s (OP_TIMEOUT_MILLIS); a binding
    (the process start included) within 18 s (OP_BIND_TIMEOUT_MILLIS)
  This agrees with F157's "For F158": on stock Android 14 to 16, a job
  running when its process dies is started again in a new process,
  with no visible app needed.
an LMK kill and a kill -9 reach JobScheduler the same way: the binder
  dies and onServiceDisconnected runs. So the emulator's kill -9 under
  adb root exercises the same path as a low-memory kill.
not verified anywhere here:
  - what a vendor build (Samsung, Xiaomi, ...) does; its battery saver
    may kill and not restart
  - that the restart is quick on a real phone under memory pressure
read by this preparer in the pinned sources:
  - Flutter 3.41.9: FlutterEngine(Context) (embedding/engine/
    FlutterEngine.java:185) and DartExecutor.DartEntrypoint (355)
  - flutter_secure_storage 11.2.0 needs only the application context
    (FlutterSecureStoragePlugin.java:34, 49)
  - jni_flutter 1.0.3 (under path_provider_android 2.3.1) keeps its
    plugins per engine id and the context in a static
    (JniFlutterPlugin.java:19-29)
  - the plugins registered on Android: flutter_plugin_android_lifecycle,
    flutter_secure_storage, image_picker_android, jni, jni_flutter,
    path_provider_android (mobile/.flutter-plugins-dependencies); none
    is called without an activity except the keystore and the paths
```

## Implementation Strategy

```text
SD  after a kill, the app not opened (Android 14+)

Android        PictureUploadJob     screenless engine (Dart)        core
  | restarts      |                     |                             |
  |-------------->| onStartJob: nothing held, no engine yet           |
  |               | return true; post to main looper:                 |
  |               |  CoreLibrary.ensureReady; new engine;             |
  |               |  register channel (current); run Dart fn          |
  |               |------------------->| setup as main (no runApp)    |
  |               | (2 s) "Uploading   | Start ---------------------->| sweep
  |               |  pictures"         | Open ----------------------->| keyring,
  |               |                    |                              | token, pass
  |               |                    | relay: report [] ----------->| out set
  |               |<-- handOut [A] ----|<----- UploadsOrdered [A] ----|
  |               |<-- settled --------|<----- Done ------------------|
  |               | "Uploading 1 picture"; PUT ... (F157's sender)    |
  |               |-- answer --------->|-- UploadAnswered ----------->|
  |               |<-- taken ----------|<-- Done ---------------------|
  |               | queue empty, settled: jobFinished; destroy engine |
```

```text
SD  the person opens the app while the screenless engine runs

MainActivity     Kotlin              screen engine        screenless   core
  | onCreate: CoreLibrary.ensureReady (already done)          |          |
  | configureFlutterEngine ----> channel registered: current  |          |
  |                  | tell the old one: not current -------->| stops    |
  |                  |                    | main: start() ----------------> re-subscribe
  |                  |                    |                   | stream   | (old sink
  |                  |                    |                   | ends     |  dropped)
  |                  |                    | Start ----------------------> out set cleared
  |                  |                    | report [held] --------------> rebuilt
  |                  |<-- answers to the screen engine only ...           |
  |                  | screenless says done (or job ends): destroy it      |
```

**Kotlin** (beside F157's classes):

- `CoreLibrary` (new): `ensureReady(context)` loads the library and sets
  up the verifier once per process (V4). `MainActivity.onCreate` calls
  it instead of its own two lines.
- `ScreenlessUploadEngine` (new; the name is the executor's): creates
  the engine on the main thread, registers F157's channel on it, runs
  the Dart function, destroys it when told (V7, V8). Only the app's
  upload channel is registered on it; `SensitiveClipboard` and
  `LogShare` need an activity and stay `MainActivity`'s.
- `PictureUploadJob.onStartJob`: V2's branch. It returns at once and
  starts the engine from a posted message, so the 8 s start limit is
  not spent on the engine.
- `PictureUploads` (F157's queue): the current engine (V7); `settled`;
  the job's end condition gains "and, for a screenless start, settled";
  "has any engine registered in this process" for V2.
- `PictureUploadNotification`: the count-less words (V5).

**Dart:**

- `lib/main.dart`: the shared setup factored out of `main`; the
  entrypoint function, `@pragma('vm:entry-point')`, which runs the
  setup and the start without a screen, and no `runApp`.
- `lib/sync/` (new file, e.g. `uploads_without_screen.dart`): V6's
  sequence over `CoreClient` and the relay; injectable, so the fake
  core drives it. It is the piece an iOS relaunch calls.
- F157's platform interface and relay: `settled`, the refusal of a
  stale engine (the relay stops), the stream's end (the relay stops).
  The failure notice (F157 V9) works in the screenless engine: it is
  never "resumed".

**Shapes rejected on the way.** One engine that the activity attaches
to (V3). A saved queue or a token copy (RFC029 b, not chosen).
WorkManager (F155's boundary; not needed, since the job restarts by
itself). Starting the engine from an `Application` subclass for every
process start (V4). Destroying the screenless engine at once at
takeover (V7).

## Files to Modify

```yaml
mobile/android/app/src/main/kotlin/dev/keepclone/keepclone/:
  CoreLibrary.kt (new): ensureReady (V4)
  ScreenlessUploadEngine.kt (new): the engine's start and end
  MainActivity.kt: onCreate calls CoreLibrary; the external goes
  PictureUploadJob.kt (F157): V2's branch, V8's bound
  PictureUploads.kt (F157): the current engine, settled, the end rule
  PictureUploadChannel.kt (F157): settled; refusals for a stale engine
  PictureUploadNotification.kt (F157): the count-less words
mobile/android/app/src/main/res/values/strings.xml (F157's): the
  count-less string
core/bindings/flutter/src/android.rs: the JNI name on CoreLibrary,
  the doc comment (V4)
mobile/lib/main.dart: the shared setup; the entrypoint function
mobile/lib/sync/uploads_without_screen.dart (new): V6
mobile/lib/sync/picture_uploads.dart (F157): stop on refusal or on
  the stream's end
mobile/lib/sync/picture_upload_channel.dart (F157): settled; the
  refusal as a typed outcome
mobile/test/sync/uploads_without_screen_test.dart (new), with a fake
  platform mover in the file
mobile/test/sync/picture_uploads_test.dart (F157): the stop claims
mobile/doc/slices/app/meta.yml: app reaches sync through the new file
mobile/doc/slices/app/app.md: the second entrypoint
mobile/doc/slices/sync/sync.md: the new file
mobile/doc/architecture/sync.md: "After a kill": how the job restarts
  (and below 14 does not), the start without a screen, the takeover,
  what an iOS relaunch calls; traps for what surprised (the 10 s
  notification limit on a restart, a callback into a destroyed
  isolate)
mobile/doc/architecture/android-build.md: the verifier trap says the
  set-up runs from CoreLibrary, before any engine's Dart, in every
  process
mobile/doc/architecture.md: the second entrypoint and CoreLibrary in
  the shape
core/doc/architecture/bindings.md: only where it names MainActivity as
  the caller of the verifier set-up
doc/adr/0021-foreground-sync-and-best-effort-delivery.md: built_note;
  under S1-A, a dated revision (V11)  [S1-B: built_note only]
```

## Task Checklist

1. Check that F156 and F157 are done, and the assumptions below
   against the tree; read both `50-result.md` files for the names they
   landed (the job, the queue, the channel, the relay).
2. `CoreLibrary` and the JNI rename; `MainActivity` calls it. Rebuild
   the library with `cargo ndk`; the app still starts as before.
3. The shared setup in `main.dart`; the entrypoint function.
4. The start without a screen in `lib/sync/`; the relay's stop; the
   platform interface's `settled`; tests for the Dart claims below.
5. Kotlin: the engine, V2's branch, the current engine, `settled`, the
   end rule, V8's bound, the count-less notification.
6. Build the debug and release APKs; install; the device check.
7. Slices, the sync page, the build page, the shape page.
8. ADR-0021 (V11; S1 decides how much); name it in `50-result.md`.

Claims the tests must prove (the executor picks how):

```yaml
dart (fvm flutter test, the shared fake core, a fake platform mover):
  - the start without a screen sends Start, then Open when Enrolled,
    then the report through the relay, and tells the platform settled
    only after the report's reply; the orders the report raised reach
    the platform mover before settled
  - over a phase already Open (the screen opened it first; Open refused
    AccountAlreadyOpen), it sends the report without a second Open
  - NoAccount, a refused Start or Open, or a throw anywhere before the
    report: settled with no report and no order; the log names a case
  - a keystore that did not answer is tried again twice, and settled
    after the third refusal
  - a relay whose platform call is refused as stale, or whose event
    stream ended, sends no answer, no report and no taken after it
  - an answer taken in the screenless engine that leaves the account
    full asks for the failure words (it is never resumed)
  - no log line carries an order's headers, token or path (F157's claim,
    in the new file too)
the screen engine's relay: F157's claims, unchanged
```

Device check, on the emulator (`doc/toolbox.md`, "The shell on the
emulator, against the packed release library" and "Driving the
emulator by hand"; F157's device check and B167's commands are the
template). The release build for criterion 1 (it shows the entrypoint
survives the AOT build), the debug build where a check reads the app's
files:

```yaml
emulator, API 36 (installed), can run here:
  - criterion 1: a slow shaped uplink, a picture attached, Home, then
    kill -9 of the app's process under adb root during the upload; the
    app is not opened again; the picture is on the account. Record:
    dumpsys jobscheduler before and after, the job's and the screenless
    engine's log lines, the time from onStartJob to the first PUT byte
    and to the core's Open answer (the cost of a start), and the tc
    byte count (about one picture after the kill)
  - criterion 2: a restart that finds nothing owed (for example the
    note deleted from another client while the job waits for a
    network, so Open's pull removes the picture's claim): the job ends
    at once, its notification goes, and the engine is destroyed
  - criterion 3: the app opened while the screenless engine uploads,
    and once while it is still opening (before Open answered): the
    notes list shows, not a refusal; one core thread
    (/proc/<pid>/task names keepclone-core once); no crash; the upload
    finishes or goes again once (probe or tc count); the screenless
    engine is destroyed after it says it is done
  - criterion 4: after the restart, a search of the app's data finds
    the token nowhere but the keystore's own entry (F157's method)
  - a second kill during the restarted upload: Android starts it again
    (record the delay); a kill with Task Manager's Stop: no restart
  - a kill while the job waits for a network (airplane mode): it runs
    in a new process when the network comes back
cannot run here:
  - a vendor build's battery saver or swipe-away (only a phone shows)
  - a real low-memory kill on a phone while the job runs (the emulator's
    kill -9 takes the same JobScheduler path; how often a phone kills
    is not measured)
  - Android 13 and below: nothing restarts by design (V1)
  - iOS: no shell; the sync page names what it would call
```

## Boundaries

- **No saved queue and no token copy.** Nothing the shell writes holds
  the device token, an order's headers or the list of orders: no file,
  preference, `JobInfo` extra, log line or `toString`. ADR-0008 is not
  revised.
- **No new dependency.** JobScheduler, the Flutter embedding's
  `FlutterEngine` and `androidx.core` only; no WorkManager, no
  `pub.dev` package. A new package is a stop and a question.
- **F156's port as built.** No change to the vocabulary or to the
  session under `core/`; the one Rust change is the JNI name in
  `android.rs` (V4). Where the port does not fit, stop and say so.
- **The core is one per process.** `actor.rs`'s re-subscribe and slot
  do not change; the takeover is the shell's (V7).
- **No answer is read in Kotlin or Dart**, and no retry is added outside
  the core: `onStopJob` keeps returning `false` (V9); the service stays
  not sticky (V1).
- **The screen's path does not change**: `PhaseRoute`, the opening
  screen, `SyncRunning` and `SyncClock` keep their behaviour; `main`
  only shares its setup.
- **The screenless engine shows nothing and asks for nothing**: no
  widget, no activity, no permission prompt.
- **No wire or server change**; `backend/` and `frontend/` untouched.
- **[S1-B]** under B, stop after step 1: the core change is its own
  task, and this plan waits for it.

## Definition of done

Product checks the paths imply (`doc/toolbox.md`, `mobile/CLAUDE.md`,
`core/CLAUDE.md` for the one Rust file):

```sh
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cd mobile && fvm flutter test tool/measure
grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l
cd core && cargo fmt --check
cd core && cargo ndk -t x86_64 clippy -p keepclone-flutter -- -D warnings
cd core && cargo build --release -p keepclone-flutter --lib --examples
cd core && cargo ndk -t arm64-v8a -t x86_64 -o <jniLibs> build --release -p keepclone-flutter
cd mobile && fvm flutter build apk --debug
cd mobile && fvm flutter build apk --release
cairn arch check
cairn adr check
```

Then the device check above.

Assumptions about the tree, to check before the first edit:

- F156 is done as its plan says ("What F157 and F158 need from this
  port"): after `start()`, `Start` and `Open`, an `UploadsHeld` with
  nothing held hands out every owed picture whatever the lifecycle,
  and the orders come before its reply; a `Start` over an open account
  clears the out set and waits for a report (F156 plan, V4, V5, and
  "Changed from F155's design" on RFC029).
- F157 is done as its plan says: `PictureUploadJob.onStartJob` returns
  `false` with nothing held (V7); the queue is one process-wide object
  (V5); the channel is registered per engine in `configureFlutterEngine`;
  the relay is built per client in `main` and told by `PhaseRoute` (V12);
  the notice waits about 2 s (V8); `CoreBindings.start` takes the mover
  and `main` passes the no-backup directory (V11); ADR-0021 carries
  V17's revision.
- `main` (`main.dart:65-111`) is the one Dart entrypoint, and calls
  `loadCoreLibrary` (80) before `BridgeCoreClient.starting` (87).
- `MainActivity.onCreate` (`MainActivity.kt:20-25`) is the only place
  that loads the library and sets up the verifier, through the JNI
  function `Java_dev_keepclone_keepclone_MainActivity_initRustlsVerifier`
  (`android.rs:45`), the only `#[no_mangle]` JNI function in that file.
- The manifest has no `Application` subclass (`AndroidManifest.xml:14`).
- `actor.rs` holds one actor per process (197) and a `start()` over a
  live thread re-subscribes, dropping the old sink and replacing the
  store closures (216-249).
- `Open` reads the keyring and the token (`enrolment.rs:578-600`) and
  bootstraps inside the command (`session.rs:422`, `account.rs:291`);
  `Open` over an open account is refused `AccountAlreadyOpen`
  (`session.rs:246`).
- `BridgeCoreClient.events` ends when the core drops its sink
  (`bridge_core_client.dart:43-48`, a broadcast stream over `start()`'s).
- rustls-platform-verifier 0.7.0's `init_with_env` is
  `get_or_try_init` (`src/android.rs:97-98`); Flutter 3.41.9 has
  `FlutterEngine(Context)` and `DartExecutor.DartEntrypoint`.
- The Android plugins are the six in `mobile/.flutter-plugins-dependencies`
  listed under Analysis.
- `app` reaches `sync` through `sync_running.dart` only today, and F157
  adds `picture_uploads.dart` (`mobile/doc/slices/app/meta.yml`).

## Risks

- **A restart that never comes** on a vendor build: the picture waits
  for the next open, as after F157. Only a phone shows it. If phones
  show it often, F155's "no WorkManager" boundary is the question to
  bring back, not a change to make here.
- **A restart loop under memory pressure**: each start costs an engine,
  Dart, the core's sweep and a pass, right after a kill for memory.
  Android backs off after two system stops (30 s, then doubling); the
  device check records the cost of one start.
- **The 10 s notification limit** if the 2 s timer is delayed by a busy
  main thread during the engine's start: a stop with an ANR. The engine
  is started from a posted message after `onStartJob` returns.
- **A keystore callback into a destroyed isolate** would leave the core
  waiting inside a command, and every `start()` behind it. V7 destroys
  the engine only when its Dart is done; the device check's takeover
  during `Open` shows it.
- **The release build drops the entrypoint** without
  `@pragma('vm:entry-point')`: the engine starts and nothing runs.
  Criterion 1 on the release build shows it.
- **Two log writers** during a takeover may lose lines at a trim (V10).
- **Overlap**: F157 lands the files this task changes; `T112` and
  `B239` touch `main.dart`'s neighbours. Whichever lands second rebases.
