# F157 plan: on Android, a job of the app's own sends a picture after the person leaves

Prepared 2026-10-18 under the v2.1 lead, from main `89a03e26`, on
F155's prepared plan (part B of its Split), F156's prepared plan (the
port, as it states it, not yet built), RFC011 d, RFC028 h1 with its two
corrections, and RFC029 c (the in-memory half; the restart is F158).
No question with a signal is left open. Every other open point is
closed by a default in "Open to veto". "Changed from F155's design"
says what moved and why.

Words used below:

```yaml
order:          one picture upload the core hands out (F156): the PUT as
                the core builds it, without its body, plus the path of a
                file holding the body, its length and its bounds
answer:         what came back for one order, unread: a status and up
                to 64 KiB of body, or which kind of no answer
                (NotConnected, BeforeHeaders, AfterHeaders)
start report:   Command::UploadsHeld, the orders the shell still holds,
                each with its answer if one came (F156)
relay:          the Dart class in lib/sync/ that passes orders from the
                core to Kotlin and answers from Kotlin to the core,
                reading neither
platform mover: the Kotlin side: a queue in memory, a sender, and the
                job (Android 14 and later) or the foreground service
                (below 14) that keeps the process and its network
the job:        a user-initiated data transfer job (JobScheduler,
                Android 14+). "The service": a data-sync foreground
                service (Android 7 to 13)
```

## Open to veto

| # | Default | Why | The other choice |
|---|---|---|---|
| V1 | Android 14 and later: the job (`RUN_USER_INITIATED_JOBS`, `setUserInitiated(true)`). Android 7 to 13 (`minSdk` 24): the service (`foregroundServiceType="dataSync"`). One code path above them: the queue and the sender are the same | F155 V3 and RFC011 d. The job has no time cap and no package; WorkManager is out by the boundary | An expedited WorkManager job: a new dependency, about ten minutes at most |
| V2 | The platform mover starts the job (or the service) when an order reaches it and none is running. Every hand-out point F156 has runs while the app is visible (the report, an attach, a pass in front). A start Android refuses (`RESULT_FAILURE`, an exception) answers every order it held `NotConnected` at once | F155 V4: Android lets both start only while the app is visible. A refused start must not leave an order out for ever, and `NotConnected` keeps the picture owed (F156) | Start the job from `onPause` only: no notification in front, but `onPause` visibility is not proven |
| V3 | One job id. While the job runs, a new order joins the queue and `schedule()` is not called again. A job scheduled and not yet started (waiting for a network) may be scheduled again | `JobScheduler.schedule()` stops a running job with the same id (its documentation), which would abort a send in progress | One job per order: Android runs several at once, but one at a time in order is F155's rule and keeps one notification |
| V4 | The job's constraints: any network (`NETWORK_TYPE_ANY`) and the upload bytes estimated (`setEstimatedNetworkBytes`, updated as orders join). Not persisted, no battery or charging constraint. The manifest declares `ACCESS_NETWORK_STATE` | A user-initiated job must carry a network constraint, and from target SDK 34 a job with one needs `ACCESS_NETWORK_STATE` or `schedule()` throws (AOSP `JobSchedulerService`, change `REQUIRE_NETWORK_PERMISSIONS_FOR_CONNECTIVITY_JOBS`). Persisting needs boot permission and would outlive the in-memory queue | An unmetered-only constraint: pictures would wait on mobile data, which Keep does not do |
| V5 | The queue lives in one process-wide Kotlin object; the token rides in the order in memory. Nothing of an order is written: no file, preference, `JobInfo` extra, log line or `toString` holds its headers | RFC029 c (its first half) and F155 V6; ADR-0008 unchanged. The object outlives a Flutter engine, so answers wait there when Dart is gone | — (RFC029 b, a saved queue and a token copy, was not chosen) |
| V6 | A failure is not retried by the job. `onStopJob` aborts the send, answers the order (`NotConnected` if not connected, else `BeforeHeaders` or `AfterHeaders`) and returns `false`. The service answers `START_NOT_STICKY` | F155 V7: the core decides every retry; the picture goes again at the next hand-out point. A sticky or rescheduled restart is F158's | Return `true` from `onStopJob` so Android retries when the network is back (F158 weighs it) |
| V7 | Started by Android with nothing held (a new process after a kill; see "For F158"), `onStartJob` returns `false` at once: no notification, no reschedule. This is the one place F158 replaces with the start without a screen | AOSP reschedules a job whose process died while it ran. Without this, a restarted job would wait 10 s for a notification and be stopped as not responding ("required notification not provided") | — (F158's restart) |
| V8 | The running notification: "Uploading 1 picture" / "Uploading N pictures" (N = orders held), a progress bar over their bytes, on a low-importance channel, silent; a tap opens the app; removed when the job ends (`JOB_END_NOTIFICATION_POLICY_REMOVE`). The words are Kotlin's (`res/values/strings.xml`, a plural). The job posts it about 2 s after it starts unless it has already ended | F155 V8. Kotlin alone knows N while Dart may be gone. The delay keeps a send that ends at once — a fast link, a server that refuses — from flashing a notification every 5 s pass; Android stops a job with none after 10 s (`NOTIFICATION_TIMEOUT_MILLIS`). Below 12 the service shows it at once; from 12 Android defers a service's for 10 s itself | Post at once (F155 as written): a flash on every short upload, and on every pass while the server refuses |
| V9 | The failure notice: after an answer is taken while the app is not resumed, the relay reads `Status`; if the account turned full, or a note joined the too-large list, since before that answer, it asks Kotlin for one notice, replaced not stacked, on a channel of its own at default importance. Words from `sync_words.dart`: full, "Your account is out of storage." (the headline for `Remedy.freeSpace`); too large, `picturesTooLargeFor(n)`. Nothing for offline, a 5xx or a refusal | F155 V9. The trigger is the core's status, not the answer (no answer is read in Dart). "Waiting for space on your account." is the pictures slice's caption, which `sync` may not reach. A note already too large does not raise it again | Words in Kotlin; or no failure notice at all |
| V10 | No notification permission prompt. `POST_NOTIFICATIONS` is declared, so the person can allow it in Settings and the device check can grant it with `pm grant` | F155 V10. Undeclared, the permission cannot be granted at all on Android 13+, and the job runs either way | Ask the first time a picture is handed out |
| V11 | The file-copy directory is `outgoing/` under Android's `noBackupFilesDir`, asked of Kotlin over the app's channel in `main` before the binding's `start()`. No backup rule file | Android never backs up or transfers that directory (Context documentation), so no rule can be written wrong. `getApplicationSupportDirectory()` is `filesDir` (`path_provider_android` 2.3.1), which auto backup includes | F155 V11: `outgoing/` beside the database, excluded by `fullBackupContent` (Android 11 and below) and `dataExtractionRules` (12+) |
| V12 | One relay per core client, built in `main.dart` before the first `Start` (beside `forwardCoreLines`, for the first client and the one a start over answers), listening for the whole process. `PhaseRoute` tells its client's relay at each move into open, in `_settle` beside the kit offer; the relay then sends the start report | F155 V12: a sign-out's cancel comes in the command that ends the open phase. A `Start` over an open account (a new engine, the core alive) raises no `PhaseChanged`, so the relay cannot learn it from events. `_settle` is where the app already counts one move per opening | The report from `SyncRunning.initState`: also once per opening, but its disposal ends with the phase |
| V13 | No Kotlin unit tests; the Kotlin is checked on the emulator, the relay in Dart against a fake platform mover | F155 V13: `doc/toolbox.md` has no row for Android JVM tests | A `./gradlew test` row and Kotlin tests of the queue |
| V14 | The relay reveals an order's `Authorization` through `core_secrets.dart`'s `plaintextOf`, injected so `fvm flutter test` runs without the library, at the call that hands the order to Kotlin and nowhere else. `plaintextOf`'s comment and `core.md`'s section on secrets name this second caller | F156's "What F157 needs". The gate line counts files naming `revealSecret`, which stays one | A third named crossing in `core_secrets.dart` for orders |
| V15 | The sender: `HttpURLConnection` on the job's thread, `instanceFollowRedirects = false`, fixed-length streaming of the file, the order's headers as given. Connect bound: `connectTimeout`. Headers bound: a timer from the request's start to the status, which disconnects and answers `BeforeHeaders` (`NotConnected` if no connection was made). Body bound: a timer over the body read, `AfterHeaders`. At most 64 KiB of body read, from `errorStream` for a status of 400 and above | F156's contract: no redirect, no retry, the order's bounds, at most 64 KiB (its V14). `readTimeout` alone bounds a gap, not a phase | Only `connectTimeout` and `readTimeout`: an upload that crawls would never end |
| V16 | `res/xml/network_security_config.xml` holds one `base-config` with `cleartextTrafficPermitted="true"` and trust anchors `system` and `user`; no `domain-config`, no `debug-overrides` | RFC028 h1 with its correction: a config is built into the APK and cannot follow an address typed later, so cleartext is app-wide; the anchors mirror what the core trusts (ADR-0042 r5) | — (RFC028) |
| V17 | ADR-0021's revision states the target of RFC011 d and RFC029 c: a picture handed to the platform's own job keeps going after the app leaves, and after a kill the job starts the core with no screen. `built` stays `partial`; `built_note` names the restart as not built (F158) beside the outbox job it already names (F040) | ADRs record the target, not the transition. A sealed picture needs the token and no key, so the biometric trade the ADR names does not arise (RFC011 d's own line) | Record only the job; F158 adds the restart |
| V18 | ADR-0044 gets a dated revision: the upload job sends to the address the core chose and follows no redirect, so its rule holds for the job too (RFC028) | ADR-0044's r4 holds "only while the core never moves an https:// request to http://", and the job carries the token beside the core's client. "Never change a record in isolation" (`doc/adr/00-RULES.md`) | `doc/security.md` alone, as RFC028's review allowed |
| V19 | `mobile/CLAUDE.md`'s "nothing in this tree opens a socket" is not edited; the exception is in ADR-0042's revision and in a comment on the sender citing RFC028 | A decided exception goes in the ADR and at the point of use, not in CLAUDE.md (the maintainer's standing rule) | Edit the Testing section's network line |
| V20 | The service path (Android 13 and below) is checked on an API 33 emulator if the executor can install that image with `sdkmanager`; otherwise the result names it unchecked, for the maintainer | Only an API 36 image is installed on this machine (`~/Android/Sdk/system-images/android-36`) | Leave it to the maintainer outright |

## Changed from F155's design

On F156's plan (prepared, not built):

- The mover is given at the binding's `start()`, not on `Command::Start`
  (F156 V1). `CoreBindings.start` gains the parameter here; F156 leaves
  the interface alone and passes the core's own mover.
- The start report is sent once per `Start` that finds the account
  open, and after an `Open` that opens it; no order goes out before it,
  and an answer sent before it is replied `Done` and written nowhere
  (F156 V5, V10). So the relay holds every answer until its report for
  the current opening is replied (V12).
- The token is a `SecretString` holding the whole `Authorization` value
  (F156 V8); Dart reveals it at the channel (V14).

On RFC028: the network security config (V16), the sender's redirect
refusal (V15), ADR-0042's revision, ADR-0044's line (V18), the trap
rewritten, `doc/security.md`'s two sections.

On RFC029 c: this part is its in-memory half. A kill sends the picture
at the next open; Android's own restart of the job is ended at once
(V7), and F158 replaces that. "For F158" below records what Android
does.

From this preparation: V3 (no `schedule()` over a running job), V4
(`ACCESS_NETWORK_STATE`), V7, V8's delay, V11 (`noBackupFilesDir`),
V14, V15's timers, V17 to V20.

## Analysis

What the code does today (main `89a03e26`); what F156 adds is its plan's,
not yet in the tree:

```yaml
mobile/lib/main.dart:
  69: getApplicationSupportDirectory(), 86: the database path beside it
  87-91: BridgeCoreClient.starting(bindings, databasePath, store)
  92: forwardCoreLines(core.events), before any Start
  93-101: startOver builds a second client the same way
  360-369: PhaseRoute._settle, "opens" once per move into open; the kit
    offer is started there (420-432)
mobile/lib/core/core_bindings.dart:
  34-40: CoreBindings.start(databasePath, read, write, remove)
  86-98: GeneratedCoreBindings.start, the one caller of generated.start
mobile/lib/core/bridge_core_client.dart:
  59-73 starting, 84-100 startingOver; commands go one at a time on a
  lane, those answeredByItsCall beside it
mobile/lib/core/core_secrets.dart: 19 plaintextOf, "Nothing else calls
  this" (16-18)
mobile/lib/core/core_client.dart: CoreCall.doing/reading (138-166)
mobile/lib/sync/sync_running.dart: the timer and the lifecycle feed;
  disposed when the phase leaves open
mobile/lib/sync/sync_words.dart: 51 Remedy.freeSpace headline; 369-372
  picturesTooLargeFor
mobile/test/support/fake_core_client.dart: answers Done to any command
  it is not told about (plainly, about 229-236); raise() for events
mobile/test/core/core_client_test.dart: _RecordingBindings (705) and
  _HeldBindings (795) implement CoreBindings; _starting (782)
mobile/tool/measure/core_bridge_test.dart, start_over_test.dart: call
  BridgeCoreClient.starting / startingOver over the real library
mobile/android/app/src/main/AndroidManifest.xml: INTERNET only; a
  comment (2-10) saying a trust declaration would be a false claim; no
  networkSecurityConfig, no backup attribute (auto backup is on)
mobile/android/app/src/main/kotlin/dev/keepclone/keepclone/:
  MainActivity.kt loads the library and inits the TLS verifier in
  onCreate (20-25), registers SensitiveClipboard and LogShare in
  configureFlutterEngine (31-36); LogShare.kt is the channel pattern
mobile/android/app/build.gradle.kts: minSdk/targetSdk are Flutter's,
  24 and 36 on the pinned 3.41.9 (FlutterExtension.kt:26,34)
mobile/doc/architecture/android-build.md 244-264: the trap
  "rustls-platform-verifier ignores network_security_config"
doc/security.md 317-375: plain http says Android's cleartext policy
  does not stop it "because the core opens its own sockets"; 377-387
  the CA section names the core only
```

What is true of the platform (documentation and AOSP source; device
check where noted):

```yaml
the job:     Android 14+, RUN_USER_INITIATED_JOBS (install time), a
             network constraint, scheduled while the app is visible or
             it answers RESULT_FAILURE; setNotification within 10 s of
             onStartJob or the job is stopped as not responding; Task
             Manager's Stop kills the process, calls no onStopJob and
             drops the job (developer.android.com UIDT page, read
             2026-10-18; AOSP JobServiceContext NOTIFICATION_TIMEOUT)
the service: startForegroundService while visible (Android 12+ refuses
             it from the background); startForeground within seconds;
             type dataSync, FOREGROUND_SERVICE (+ _DATA_SYNC from 14)
both:        keep the process out of the background network block and
             the freezer B167 measured (documentation; the device check
             shows it for the job)
classpath:   androidx.core 1.13.1 at compile scope through the pinned
             engine's flutter_embedding pom (NotificationCompat,
             ServiceCompat, ContextCompat); no new dependency
```

## Implementation Strategy

The core keeps every rule; the relay and Kotlin carry bytes and bring
back what came, unread.

```text
SD  a picture attached, then Home (Android 14+)

 person  PhaseRoute  relay (Dart)          core            Kotlin               server
   |        | opens -> report: held() ------------------> []
   |        |          UploadsHeld [] ----> out set: none owed
   | attach ------------------------------> seal; hand out
   |        |          <- UploadsOrdered [A] (file in no_backup/outgoing)
   |        |          reveal token; handOut([A]) ---> queue A; schedule job
   | Home ------------------------------------------------ onStartJob
   |        |                                             (2 s) notification
   |        |                                             PUT file ----------->
   |        |                                             ... minutes ...
   |        |                                             <---------- 201 -----
   |        |          <- answered(A, 201, body) -------
   |        |          UploadAnswered ---> confirm row; file gone; status
   |        |          <- Done
   |        |          taken(A) ------------------------> queue empty: job
   |        |                                             ends, notification off
```

**The relay** (`mobile/lib/sync/picture_uploads.dart`, V12):

- Listens to its client's events from before the first `Start`.
  `UploadsOrdered`: reveal each order's token (V14), hand the orders to
  the platform mover in order. `UploadsCancelled`: pass the cancel
  (some addresses, or every order).
- At each move into open (told by `PhaseRoute`): asks the platform
  mover what it holds, sends `UploadsHeld` with it, and only after its
  reply sends answers. An answer already in the report is not sent
  again.
- An answer from Kotlin: `UploadAnswered`; on `Done`, tells Kotlin
  `taken(address)`; on a refusal, keeps nothing (Kotlin still holds it
  for the next report).
- After a taken answer while the app is not resumed: V9.
- Logs no order field but the address; never an order or an answer
  whole.

**The platform interface** (`mobile/lib/sync/picture_upload_channel.dart`):
a Dart interface (`handOut`, `cancel`, `held`, `taken`, `showFailure`,
the stream of answers, the directory for file copies) and its
method-channel adapter. The test fakes the interface.

**Typed sends** (`mobile/lib/core/core_uploads.dart`): an extension on
`CoreClient` for `UploadsHeld` and `UploadAnswered`, like the others in
`lib/core/`.

**The start** (`core_bindings.dart`, `bridge_core_client.dart`,
`main.dart`): `CoreBindings.start` takes the mover; `main` passes the
shell's mover with `<noBackupFilesDir>/outgoing` (V11), and the start
over passes the same.

**Kotlin**, beside `LogShare.kt` (F155's six classes):

```yaml
PictureUploadChannel:      the method channel; registered per engine in
                           configureFlutterEngine and let go in
                           cleanUpFlutterEngine, so answers wait in the
                           queue while no Dart listens; calls Dart on
                           the main thread
PictureUploads:            the process-wide queue: orders in hand-out
                           order, answers not yet taken; starts the job
                           or the service (V2, V3); cancels
PictureUploadJob:          JobService, Android 14+: sends the queue in
                           order; empty at start -> false (V7); ends when
                           the queue is empty and every answer is taken,
                           or after a bounded wait for a taken that does
                           not come (under a minute; the executor picks)
PictureUploadService:      the same below 14, START_NOT_STICKY
PictureUploadSender:       one PUT (V15); answers status+body or a kind
                           of no answer; nothing else
PictureUploadNotification: two channels, the running notice (V8), the
                           failure notice (V9)
```

**Manifest and resources**: permissions `RUN_USER_INITIATED_JOBS`,
`ACCESS_NETWORK_STATE`, `FOREGROUND_SERVICE`,
`FOREGROUND_SERVICE_DATA_SYNC`, `POST_NOTIFICATIONS`; the job service
(`BIND_JOB_SERVICE`, not exported); the foreground service (`dataSync`,
not exported); `android:networkSecurityConfig`; the comment at the top
rewritten to say what the config is for (the job's platform requests)
and that the core does not read it.

**Shapes rejected on the way.** The relay inside `SyncRunning` (a
sign-out's cancel would arrive after disposal). Reading the answer in
Kotlin to decide a retry or a notice (a rule in a shell, P001). A job
per order (several notifications, no order). Words for the running
notice from Dart (Dart may be gone while the job runs). Backup rule
files (V11).

## Files to Modify

```yaml
mobile/lib/core/core_bindings.dart: CoreBindings.start and
  GeneratedCoreBindings.start take the mover
mobile/lib/core/bridge_core_client.dart: starting/startingOver take it
mobile/lib/core/core_uploads.dart (new): typed UploadsHeld and
  UploadAnswered
mobile/lib/core/core_secrets.dart: plaintextOf's comment names the
  relay (V14)
mobile/lib/sync/picture_uploads.dart (new): the relay
mobile/lib/sync/picture_upload_channel.dart (new): the platform
  interface and its channel adapter
mobile/lib/main.dart: the directory, the mover at start, a relay per
  client, PhaseRoute tells it at each move into open
mobile/test/sync/picture_uploads_test.dart (new), with a fake platform
  mover in the file
mobile/test/support/fake_core_client.dart: only if the two commands
  need answers other than Done
mobile/test/core/core_client_test.dart: the two CoreBindings fakes
mobile/test/phase_route_test.dart: the report at each move into open
mobile/tool/measure/core_bridge_test.dart, start_over_test.dart: the
  core's own mover passed
mobile/android/app/src/main/AndroidManifest.xml: permissions, two
  services, networkSecurityConfig, the comment
mobile/android/app/src/main/res/xml/network_security_config.xml (new)
mobile/android/app/src/main/res/values/strings.xml (new): the running
  notice's plural and the two channel names
mobile/android/app/src/main/kotlin/dev/keepclone/keepclone/: the six
  classes (new); MainActivity.kt registers and lets go of the channel
mobile/doc/slices/app/meta.yml: app reaches sync through
  picture_uploads.dart too
mobile/doc/slices/sync/sync.md: the two new files, and what the slice
  owns now (the relay)
mobile/doc/slices/core/core.md: core_uploads.dart; the second caller of
  plaintextOf
mobile/doc/architecture.md: the shape (main, lib/core, lib/sync,
  android/) and the Kotlin classes
mobile/doc/architecture/sync.md: when the job starts and ends, the
  relay, the report, what the notices say, what a kill does today;
  traps for what surprised (schedule() stops a running job, the 10 s
  notification limit, Android restarting the job)
mobile/doc/architecture/android-build.md: the trap keeps its measured
  fact, drops its conclusion, and says the config is the job's; the
  CD at the top names the config
doc/security.md: "Over plain http://" (the app allows cleartext for
  every platform request, the core stays the gate, the job follows no
  redirect); "A CA installed on the phone" (the job trusts the same,
  through the config); "On the device" (the sealed file copies, never
  backed up, gone at answer and sign-out)
doc/adr/0042-the-phones-tls-is-rustls-on-ring.md: revision (RFC028)
doc/adr/0021-foreground-sync-and-best-effort-delivery.md: revision (V17)
doc/adr/0044-a-plain-http-server-needs-the-persons-consent.md: one
  dated revision (V18)
```

## Task Checklist

1. Check F156 has landed and the assumptions under "Definition of done"
   against the tree; read F156's `50-result.md` for the port's names.
2. The start: `CoreBindings.start` with the mover, the directory, the
   fakes and `tool/measure` callers. The app still runs on the core's
   own mover until step 6.
3. The typed sends; the relay and its platform interface; the tests
   for the claims below with a fake platform mover.
4. `PhaseRoute` tells the relay at each move into open; `main` builds a
   relay per client.
5. Kotlin: the channel, the queue, the sender, the job, the service, the
   notices; the manifest, the config, the strings.
6. `main` passes the shell's mover. Build, pack the core, install.
7. The device check (below).
8. Docs, traps, `doc/security.md`, the three ADR revisions; name the
   revisions in `50-result.md` for the maintainer to read at the accept.

Claims the tests must prove (the executor picks how):

```yaml
dart (fvm flutter test, the shared fake core and a fake platform mover):
  - an order reaches the platform mover as the core built it, in order,
    with the Authorization revealed and nothing else changed
  - an answer reaches the core unchanged; the mover is told it was taken
    only after Done; after a refusal it is not told
  - the report is sent once per move into open, on that route's client,
    before any answer; an answer that came before it waits for its
    reply; an answer in the report is not sent again
  - a cancel, some or all, reaches the platform mover; a sign-out's
    cancel does although the open phase ends in that command
  - a client from a start over has a relay of its own, and the first
    client's relay sends nothing to it
  - an answer taken while the app is not resumed that leaves the account
    full, or a new note too large, asks for the failure words; offline,
    a 5xx, a refusal, the app in front, and a note already too large do
    not
  - no log line carries an order's headers, token or path
  - the app passes the shell's mover and the no-backup directory to
    start(), and the start over passes the same (or, where main() cannot
    be driven, the device check's first criterion shows it)
```

Device check, on the emulator (`doc/toolbox.md`, "Driving the emulator
by hand" and "The shell on the emulator, against the packed release
library"; B167's commands in its `50-result.md` are the template; shape
the uplink with `tc` on `wlan0`, not `eth0`, B167's "Noticed"). A debug
build where a check reads the app's files (`run-as`), the release build
for the trust checks:

```yaml
emulator, API 36 (installed):
  - criterion 1: a slow shaped uplink, a picture attached, Home within
    seconds, the launcher in front longer than the upload; the picture
    is on the account before the return; the tc byte count is about one
    sealed picture, at most one more than needed
  - the running notice while it runs (POST_NOTIFICATIONS granted with
    pm grant), gone after; a tap opens the app; a fast upload shows none
  - a kill during an upload (kill -9 of the process under adb root,
    after Home): no crash; record whether Android starts the job again
    (dumpsys jobscheduler, the job's own log line) and write it under
    "For F158"; the picture goes whole at the next open; a search of the
    app's data directory finds the token nowhere but the store's own
    entry (its value read off a request a probe server received)
  - Task Manager's Stop during an upload: the picture goes at the next
    open
  - backup: the order directory is in no backup the platform makes (a
    local-transport backup of the debug app)
  - a full account answered while away shows the words (V9)
  - a server whose certificate chains to a CA in the user store (U007's
    setup), and the plain http:// stack at 10.0.2.2: the picture lands
    through the job
  - a probe server that answers the PUT with a redirect (307 and 301,
    to a second probe): the second probe receives nothing, the picture
    stays owed and the core names it rejected
  - a sign-out during an upload: the send stops, the notice goes, the
    order directory is empty
emulator, API 33, if the image can be installed (V20):
  - the service path: criterion 1 again, and the kill (nothing restarts)
only a phone shows:
  - a vendor's battery saver or swipe-away stopping or killing the job
  - a real radio handing over mid-upload (no TCP_USER_TIMEOUT on the
    platform's stack)
  - how the notices look in a vendor's shade
```

The probe servers are scratch scripts in the executor's scratchpad,
run and deleted, never committed.

## Boundaries

- **No answer is read in Dart or Kotlin.** Status, body and the kind of
  no answer pass through; which answer is a success, a failure, a retry
  or a mark is the core's. The failure notice's trigger is the core's
  status (V9).
- **The shell never writes the token or an order's headers**: not to a
  file, preferences, a `JobInfo` extra, a log line or a `toString`.
  ADR-0008 is not revised.
- **No retry outside the core**: no `HttpURLConnection` retry, no job
  rescheduled by `onStopJob`, no sticky service (V6). The one restart
  Android makes on its own is ended at once (V7).
- **No restart, no Flutter engine without a screen** (F158). `onStartJob`
  with nothing held ends; it does not start an engine. `MainActivity`
  keeps loading the library and the verifier in `onCreate`.
- **No new dependency**: JobScheduler, `HttpURLConnection` and
  `androidx.core` (already on the classpath) only; no WorkManager, no
  `pub.dev` package. A new package is a stop and a question.
- **The port is F156's as built.** No change under `core/`; where the
  port does not fit, stop and say so rather than working around it.
- **No wire or server change.** The PUT's method, URL, the order's
  headers and the body are what the core built. `backend/` is not
  touched (ADR-0001).
- **Do not start the job or the service from the background**, and do
  not ask for the notification permission (V2, V10).
- **The sync screen, the sign-out dialog (B204), the Offline headline
  on a slow upload (B211) and downloads (B213) do not change.**
- **`SyncRunning` and `SyncClock` do not change**: no lifecycle event is
  added, no timer runs for uploads.
- **Nothing under `frontend/`.**

## Definition of done

Product checks the paths imply (`doc/toolbox.md`, `mobile/CLAUDE.md`):

```sh
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cd core && cargo build --release -p keepclone-flutter --lib --examples
cd mobile && fvm flutter test tool/measure
grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l
grep -rln "revealSecret\|secretFromText" mobile/lib | wc -l
cd core && cargo ndk -t arm64-v8a -t x86_64 -o <jniLibs> build --release -p keepclone-flutter
cd mobile && fvm flutter build apk --debug
cd mobile && fvm flutter build apk --release --target-platform android-arm64,android-x64   # with the toolbox's aapt dump permissions line
cairn arch check
cairn adr check
```

Then the device check above.

Assumptions about the tree, to check before the first edit:

- F156 is done: the binding's `start` takes a mover (the core's own, or
  the shell's with a directory), and the vocabulary has
  `UploadsOrdered`, `UploadsCancelled`, `UploadsHeld`, `UploadAnswered`
  with the order's `Authorization` as a `SecretString` (F156's plan,
  "What F157 and F158 need from this port").
- `GeneratedCoreBindings.start` (`core_bindings.dart:86-98`) is the one
  Dart caller of the generated `start`; `BridgeCoreClient.starting` and
  `startingOver` (`bridge_core_client.dart:59-100`) are the only callers
  of `CoreBindings.start`, from `main.dart:87-101`, the two fakes in
  `test/core/core_client_test.dart` (705, 795) and `tool/measure`.
- `PhaseRoute._settle` (`main.dart:360-369`) sees each move into open
  once, from the start's reply or a `PhaseChanged`; a `Start` over an
  already open session raises no `PhaseChanged`
  (`core/crates/keepclone-core/src/application/session.rs` 264-292,
  `moved_to` 317-323).
- `sync` may reach `core`, `editor` and `shared` only
  (`mobile/doc/slices/sync/meta.yml`); `app` reaches `sync` through
  `sync_running.dart` only (`mobile/doc/slices/app/meta.yml`).
- `plaintextOf` (`core_secrets.dart:19`) has one caller today
  (`lib/auth/secret_crossing.dart`), and the gate line counts the files
  naming `revealSecret` (`mobile/doc/slices/core/core.md:242`).
- The shared fake answers `Done` to a command it is not told about
  (`test/support/fake_core_client.dart`, `plainly`).
- The manifest declares only `INTERNET`, no backup attribute and no
  network security config (`AndroidManifest.xml:1-56`); `MainActivity`
  registers two channels (`MainActivity.kt:31-36`); no class in the app
  extends `JobService` or `Service`.
- `minSdk` is 24 and `targetSdk` 36 on the pinned Flutter
  (`FlutterExtension.kt:26,34` under `flutter.sdk`); `androidx.core`
  1.13.1 is at compile scope through `flutter_embedding_debug`'s pom.
- `getApplicationSupportDirectory()` is `filesDir` on Android
  (`path_provider_android` 2.3.1, `path_provider_android_real.dart:28-29`).
- `doc/security.md`'s plain-http section (317-375) does not name the
  job yet, although F155's log says it was updated; it is this task's.
- Only an API 36 system image is installed (`~/Android/Sdk/system-images/`).

## Risks

- **A trust mismatch**: a user-store CA or an `http://` server the core
  accepts and the platform refuses stops every upload for that person.
  The device check with a private CA shows it; the core accepts only
  what rustls accepts, so drift can run only that way (RFC028 review).
- **A dead connection after a network change**: the platform's stack
  sets no `TCP_USER_TIMEOUT`, so B164's 30 s limit does not reach the
  job. The job's network going stops the job (constraint unmet);
  otherwise the order's headers bound ends it. A phone only shows it.
- **Dart gone while the job runs** (the activity destroyed): answers
  wait in the queue; the job's bounded wait ends it; the next engine's
  report carries them. A job that waits for ever would hold the process.
- **`schedule()` over the running job** aborts the send (V3); shown by
  a second attach during an upload in the device check.
- **The 10 s notification limit**: a main thread busy past it stops the
  job as not responding (V8's delay must stay well under it).
- **The platform's stack retrying**: `HttpURLConnection` may retry a
  failed connection before any byte; with a fixed-length stream it
  cannot resend the body. Shown as two connections at the probe server.
- **Swiping the app away** may stop the job on some phones; the picture
  then goes at the next open.
- **Overlap**: `T112` and `B239` (ready) touch `main.dart`'s neighbours
  and the regenerated package; `D047` edits the toolbox's release row
  this task's permission check reads. Whichever lands second rebases.

## For F158: does Android start the job again after a kill

F158's open point. What was found while preparing F157, with sources;
F157's device check adds what the API 36 emulator does.

```yaml
documentation (developer.android.com, "User-initiated data transfer",
  section "Stopping UIDT jobs", read 2026-10-18):
  - stopped by the system "for reasons other than low device memory":
    onStopJob is called and "the system retries the job at a time that
    the system deems to be optimal" (when onStopJob asks for it)
  - "The app process is killed due to low device memory" is a stop;
    the page asks the app to restore its state "when onStartJob() is
    called again", and does not say the job is rescheduled
  - Task Manager's Stop "terminates your app's process immediately",
    calls no onStopJob and "prevents user-visible jobs from being
    rescheduled"
AOSP source (frameworks/base, apex/jobscheduler/service/java/com/
  android/server/job/, android14-release and main, read 2026-10-18):
  - JobServiceContext.onServiceDisconnected and onBindingDied call
    closeAndCleanupJobLocked(needsReschedule = true): a job whose
    process dies while it runs is rescheduled
  - JobSchedulerService.getRescheduleJobForFailureLocked drops it only
    for INTERNAL_STOP_REASON_USER_UI_STOP on a user-visible job (Task
    Manager). A death counts as a system stop: the first two give no
    delay (numSystemStops / SYSTEM_STOP_TO_FAILURE_RATIO, 3); later
    ones back off from the job's initial backoff (default 30 s)
  - the rescheduled job stays user-initiated unless a user stop
    demoted it or it ran 24 h in total (RUNTIME_CUMULATIVE_UI_LIMIT_MS)
  - the visibility check is in schedule() only, so the re-run in a new
    process needs no visible app
  - a user-visible job must call setNotification within 10 s
    (NOTIFICATION_TIMEOUT_MILLIS) or it is stopped as not responding
so, on stock Android 14 to 16:
  - a job that was running when the process died is started again in a
    new process as soon as its network constraint holds
  - a job still waiting (scheduled, not started) at the kill stays
    scheduled in the system and runs later in a new process
  - a job that had ended (jobFinished) is not started again
  - a vendor build may differ; nothing here covers it
below Android 14: F157's service is START_NOT_STICKY, so nothing
  restarts it; F158 chooses
what F157 leaves F158:
  - PictureUploadJob.onStartJob with nothing held returns false: the
    one place to start the core without a screen instead
  - the queue in one process-wide object, the channel registered per
    engine, the relay built per client and told at each move into open
  - the job must post its notification within 10 s of onStartJob, so a
    start without a screen posts it before the engine and the core are
    up
  - in a process started by the job, MainActivity.onCreate never runs:
    System.loadLibrary and initRustlsVerifier must run before the
    core's first request
```
