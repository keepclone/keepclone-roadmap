# F155 plan: a picture finishes uploading after the person leaves the app

Prepared 2026-10-18 under the v2.1 lead, from main `23fdf916`, on
RFC011's answer d and no other option. One question is the
maintainer's and is not defaulted ("Signal"); the plan is written on
its recommended answer, and the lines that change under the other
answer are marked **[H2]**. Everything else is closed by a default in
"Open to veto". The task is too large for one context; "Split" says
where it cuts.

Split on 2026-10-18: part A is `F156`, part B `F157`, and the restart
after a kill (RFC029 c) `F158`. Each part's description names the
sections below it carries.

## Signal

**The question, from the person's side.** Someone runs their own
server behind a certificate from a CA they installed on the phone, or
on a plain `http://` address they confirmed (ADR-0044). Today every
call, pictures included, goes through the core's Rust client, which
accepts both (ADR-0042). Under d the Android job sends the picture with
the platform's own HTTP stack, which by default refuses both
(`mobile/doc/architecture/android-build.md`, measured on API 36: a
user-installed CA refused by `HttpURLConnection`, accepted by the
core). Unhandled, that person's pictures never upload, in front or not.

RFC011 did not name this. It narrows ADR-0042's decision ("the core
keeps its own TLS on phones") for one kind of request, and contradicts
the trap that says a `network_security_config.xml` would be "a claim
the core does not honour".

| | H1 (recommended) | H2 |
|---|---|---|
| What | The Kotlin job sends with `HttpURLConnection`. A `res/xml/network_security_config.xml` declares system and user CAs and allows cleartext, so the platform stack trusts what the core trusts | The Kotlin job holds the order and the process, and sends through one new JNI function in `core/bindings/flutter/src/android.rs` that uses the core's own `reqwest` client |
| Gains | All of the mover is Kotlin, as d describes; the same shape iOS must take (a background `URLSession` is the platform's stack); no new unsafe code | One TLS, cleartext and bounds implementation; ADR-0042 and the trap stay true; B164's 30 s limit on a dead connection (`TCP_USER_TIMEOUT`) still holds for uploads; the sender is testable on the host |
| Costs | ADR-0042 revised and the trap rewritten; the trust equality is checked on a device only; B164's dead-connection limit does not reach the job (a network change stops the job instead, see Risks) | More hand-written JNI in the one module allowed unsafe code, a cancel path across it, a tokio runtime outside the actor; Android-only, iOS still needs the platform's trust |

**Decided: H1** (RFC028, 2026-10-18), with two corrections from its
review. The config allows cleartext for the whole app (`base-config`):
it is built into the APK and cannot follow an address typed later. The
sender refuses every redirect itself, because ADR-0044's redirect rule
binds only the core's client and the job carries the device token.

**Recommendation: H1.** It is what d chose (a Kotlin job of our own),
it matches the shape iOS cannot avoid, and its one real risk is closed
by a device check with a private CA. H2 is sound if the maintainer
would rather keep one HTTP stack on Android.

## Open to veto

| # | Default | Why | The other choice |
|---|---|---|---|
| V1 | Two movers, one protocol. `Command::Start` says which: the core's own (it sends uploads through its `Http` port, as today) or the shell's (orders out as events, answers in as commands). Android takes the shell's for every picture upload, foreground included. The host, the playground and the browser keep the core's own | d moves Android's uploads to the shell; the browser's "fetch while the tab is open" is the core's own `Http` port; keeping that path also keeps every existing transfer test and B167's kept call untouched | One mover only (the shell's) for every shell, the host tests and the browser through a test or worker adapter: more churn, no gain for the person |
| V2 | The port is messages, not a trait: `CoreEvent::UploadsOrdered`, `CoreEvent::UploadsCancelled`, `Command::UploadsHeld`, `Command::UploadAnswered` | No third generic beside `Http` and `Clock`; no Dart callback that can turn a throw into a panic (`bindings.md`); the shell's seam (`CoreClient`) already is one stream out and one send in, and the fake core already fakes it | A `Mover` trait filled by Dart closures passed to `start`, as the `SecureStore` is |
| V3 | Android 14 and later: a user-initiated data transfer job (`RUN_USER_INITIATED_JOBS`, install time). Below 14: a data-sync foreground service (`FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_DATA_SYNC`). Both show the OS's notification; the battery cost is the radio for the upload's length, nothing after | No time cap, no package. An expedited WorkManager job is capped at about ten minutes, can be deferred on low battery, and adds `androidx.work` | Measure the expedited WorkManager job first (RFC011's variant): no permission, no notification, a new dependency |
| V4 | The job starts when the first order is handed to it, while the app is visible, so it runs in the foreground too and its notification shows there for the upload's length | Android lets a user-initiated job and a foreground service start only while the app is visible; starting at `hidden` is too late | Send in the app's process while in front and schedule the job from `MainActivity.onPause` if orders remain: no notification in front, but onPause's visibility is not proven; measure first |
| V5 | A picture just attached is handed out at once: the attach makes a transfer due now, so the order reaches the shell before the person can leave the editor. Leaving the app hands nothing out | ADR-0014 §7 keeps "a departure starts nothing of the core's own"; the job could not start once the app is gone anyway | Also hand out at `Background`, and let the shell try to start the job there |
| V6 | **Decided (RFC029 c).** While the process lives, the shell's queue is in memory and the order carries the device token in memory; the shell never writes it; ADR-0008 unchanged. After a kill, Android starts the job again; the job starts a Flutter engine with no screen, Dart starts the core as usual, and the core, whose start report is empty, orders every owed picture again. Started with nothing owed, the job ends at once. When the screen opens while that engine runs, the screen's engine takes the core over (one core per process, `actor.rs`) and the background relay hands over or stops cleanly | The core's owed marks are the queue, so nothing else is saved and no token is copied; the start without a screen is what iOS needs when it relaunches the app to deliver an answer | — (RFC029 a, no restart, is part B's shape and stays as its first landing; b, a saved queue and a token copy, was not chosen) |
| V7 | An order that fails while the app is away (no answer, 5xx, a refusal) is answered to the core, which keeps the picture owed; it goes again at the next open. The job does not retry; neither does the platform: a stopped job is not rescheduled | The core decides every retry (RFC011); the core's timer does not run in the background (ADR-0021) | The core hands it out again after its wait while the process lives |
| V8 | Notification while the job runs: "Uploading 1 picture" / "Uploading N pictures" (N = orders held), silent, low importance, a progress bar over their bytes, removed when done; a tap opens the app | The OS requires one; the user review asked it to say what runs and go by itself | Count only, no progress |
| V9 | After an answer leaves the account full, or a picture too large for this server, while the app is not in front: one notification in the sync screen's words ("Waiting for space on your account."; "1 picture is too large for this server. Delete it from its note."). Nothing for offline or a server error | Those two need the person; offline is an expected state, not an error to show (root CLAUDE.md); the words are the app's existing ones | No failure notification: the marks say why at the next open |
| V10 | No notification permission prompt. Without it the job runs and Android lists it in the task manager only | No new UI flow in a hardening milestone; Keep's prompt comes with reminders | Ask once, the first time a picture is handed to the job |
| V11 | The file copies live in a directory the shell names at `Start` (Android: `outgoing/` beside the database), excluded from backup by the manifest's rules; one file per order, named by its address, deleted when its answer is taken or it is cancelled, the whole directory at sign-out | Where files live is the platform's; what they hold and when they go is the core's | The core picks a directory from the database path |
| V12 | The Dart relay lives in the sync slice and is alive for the whole process, not inside `SyncRunning` | A sign-out's cancel comes in the same command that ends the open phase, which disposes `SyncRunning` | Inside `SyncRunning`, with the cancel handled before disposal |
| V13 | No Kotlin unit tests: the Kotlin is platform glue, checked on the device; the relay's claims are tested in Dart against a fake platform mover | `doc/toolbox.md` has no row for Android JVM tests, and a new toolchain row is its own decision | Add a `./gradlew test` row and test the queue in Kotlin |

## Analysis

What the code does today (main `23fdf916`):

```yaml
core/crates/keepclone-sync/src/transfer.rs:
  transfer_start / next_call: the pass reads the limits once, then
    alternates upload, download (ADR-0014 §8); an upload is a PUT the
    pass parks as its one call (Out::Upload)
  upload_step / record_upload (834-946): what each answer does to the
    row: confirm, mark_too_large, remember_deleted, mark_account_full
    then a storage read (Out::StorageRead), rejected, Failed (uploads
    stop, downloads go on), Ended (401/426)
core/crates/keepclone-sync/src/http.rs:
  blob_request (237), blob_answer (254-285): the status classification,
    the server's 413 told from a proxy's by its body (B234)
  request (321): Authorization, API version and Content-Type headers
core/crates/keepclone-sync/src/ports.rs:
  Request, Response, Unreachable (NotConnected, BeforeHeaders,
  AfterHeaders), RequestBounds::headers_for (an upload's grown bound)
core/crates/keepclone-core/src/application/transfer.rs:
  InFlight with one ticket; leave_transfer keeps a taken upload (B167),
  cancel_transfer, stop_upload_of_removed_picture
core/crates/keepclone-core/src/application/session.rs:
  let_go (around 705): cancels the passes before the account is let go
  of, at sign-out and the server's drop
core/crates/keepclone-core/src/application/sync.rs:
  schedule_over: a transfer is due 5 s after the last one started, and
  only in the foreground (passes_run)
core/bindings/flutter/src/actor.rs:
  follow_the_calls spawns each call; secrets.rs fills the one port the
  shell fills (SecureStore) with Dart closures
mobile/lib/core/core_client.dart: the seam, events out and send in
mobile/lib/sync/sync_running.dart: the timer and the lifecycle feed
mobile/android/app/src/main/AndroidManifest.xml: INTERNET only; no
  backup rule; no network security config, on purpose (the trap)
mobile/android/app/src/main/kotlin/.../MainActivity.kt: loads the core,
  inits the TLS verifier, registers SensitiveClipboard and LogShare
  (the precedent for an app channel)
```

What is true of the platform (Android documentation, not measured
here): a user-initiated data transfer job needs Android 14, the
install-time `RUN_USER_INITIATED_JOBS`, a network constraint, a
notification set in `onStartJob`, and the app visible when scheduled;
a running one keeps the process out of the background network block
and the freezer B167 measured. A data-sync foreground service is the
same hold below 14, capped at 6 hours a day from Android 15.

## Implementation Strategy

The core keeps every rule; the shell carries bytes and reports what
came back, unread.

```text
SD  a picture attached, then Home, with the shell's mover   (H1)

 person   Dart relay         core                    Kotlin job        server
   | attach ----------------> seal, row owed; a transfer due now
   |                          TransferPass: limits, then hand out:
   |         <- UploadsOrdered [order] (file written, address out)
   |         handOut([order]) ----------------------> schedule job
   |                                                  notification on
   | Home --> Lifecycle Background (cancels no order) PUT file -------->
   |                                                  ... minutes ...
   |                                                  <-------- 201 ---
   |         <------------------------- answered(address, 201, body)
   |         UploadAnswered --> confirm row; file gone;
   |                            events: cards, status
   |         <- Done
   |         taken(address) -----------------------> queue empty:
   |                                                  job ends, notification off
```

**The port** (V2), in `application/messages.rs`:

```yaml
Command::Start:            gains the mover: the core's own, or the
                           shell's with the directory for file copies
CoreEvent::UploadsOrdered: orders, oldest first. Each: the address
                           (the key), the PUT's URL, its headers as the
                           core builds them today (Authorization
                           included), the file copy's path, its length,
                           and its bounds (connect, the grown headers
                           bound, body)
CoreEvent::UploadsCancelled: the addresses, or every order
Command::UploadsHeld:      the shell's report, once per start: each
                           order it holds, with its answer if one came
Command::UploadAnswered:   one order's answer, unread: a status and its
                           body (bounded), or which kind of no answer
                           (not connected, before headers, after
                           headers). Replied once the core has written
                           what it means; the shell then forgets it
```

**The core, under the shell's mover.**

- A transfer pass hands out every owed picture not already out, after
  the limits read, then goes on to its downloads. It parks no upload
  call, and uploads no longer take turns with downloads.
- The set of addresses out is in memory. No order is handed out in a
  session before the shell's `UploadsHeld`.
- An answer runs today's `record_upload` meaning outside a pass, in its
  own transaction, and raises what a transfer step raises (cards, open
  notes, status, a log line where today's would). An answer for an
  address not out writes nothing.
- A 507 marks the account full, cancels every other order, and the
  storage read follows as it does for a full account; nothing is handed
  out until a read shows room. A 401 or 426 records the account state
  and cancels every order; the session's sign-out path runs as for any
  call answered 401. Unreachable, 5xx, 429 and a refused upload leave
  the picture owed for the next pass.
- A removal of a picture whose order is out cancels that order (today:
  `stop_upload_of_removed_picture`). `let_go` cancels every order before
  the account is let go of.
- The status reads `Uploading` while an order is out, and a handed-out
  picture still counts in `notes_with_pictures_owed`.
- The engine reads the bytes and builds the order; the file copy is
  written and removed outside `keepclone-sync` (the facade or the
  binding), so the engine stays storage and ports.

**The core, under its own mover:** unchanged. B167's kept call, the
turns and the budget stay as they are.

**The shell (Android).** A Dart relay in `mobile/lib/sync/` (V12)
listens for the two events and passes them to a Kotlin channel
unchanged; it sends the start report and each answer as commands, and
tells Kotlin an answer was taken after the core replied. On an answer
whose reply leaves the account full or a picture too large while the
app is not in front, it asks Kotlin to show the words (V9), read from
the core's status as the sync screen reads them.

Kotlin, beside `LogShare.kt`:

```yaml
PictureUploadChannel:  the method channel: handOut, cancel, held,
                       taken, showFailure; it calls answered on Dart
PictureUploads:        the in-memory queue for the process: orders in
                       hand-out order, answers not yet taken
PictureUploadJob:      JobService, Android 14+, user-initiated
PictureUploadService:  data-sync foreground service, below 14
PictureUploadSender:   one PUT from the file over the job's network,
                       fixed-length streaming, the order's bounds, the
                       answer classified only as status+body or which
                       kind of no answer
PictureUploadNotification: channel, running and failure notices
```

The job sends one order at a time, in order. It ends when its queue is
empty and every answer is taken, or after a short bounded wait for an
answer Dart does not take. `onStopJob` aborts the send and answers it
as no answer, without rescheduling (V7). A job Android refuses to
schedule answers its orders "not connected" at once, so the core keeps
them owed.

**Shapes rejected on the way.** The job holding the process while the
core's own pass sends (RFC011 c, not chosen). A handed-out flag stored
in the blob table: what is out is a fact about this process and the
shell, which the start report re-establishes, so no migration is
needed. Orders carrying the bytes over the bridge: megabytes through an
event; a path is enough on Android and iOS. The shell deciding which
answer is a failure: a rule, so the relay reads it from the core.

## Files to Modify

Core (part A):

```yaml
core/crates/keepclone-sync/src/transfer.rs:   hand-out step under the
  shell's mover; an order's answer outside a pass; the out set; cancels
core/crates/keepclone-sync/src/engine.rs:     the mover setting on the
  engine, if it lives there
core/crates/keepclone-sync/src/http.rs:       the order's headers and
  bounds from the same builders the Request uses; no new classifier
core/crates/keepclone-sync/src/lib.rs:        exports
core/crates/keepclone-core/src/application/messages.rs: the four
  messages and the Start field (doc comments are copied into Dart)
core/crates/keepclone-core/src/application/transfer.rs: hand-out
  events, answers, cancels, the removal's cancel
core/crates/keepclone-core/src/application/session.rs: Start's mover,
  let_go's cancel before the account goes, a 401 answered to an order
core/crates/keepclone-core/src/application/sync.rs: the attach makes a
  transfer due now (V5); Uploading while an order is out
core/crates/keepclone-core/src/account/*.rs:  whatever the facade
  forwards to the engine
core/crates/keepclone-core/tests/:            new test file for the
  shell's mover (fake mover helper beside it)
core/bindings/flutter/src/*:                  frb regeneration; the file
  copies if they land in the binding
mobile/packages/keepclone_core/lib/src/rust/: regenerated
core/doc/architecture/attachments.md, sync.md, application-api.md,
  bindings.md: the port, the two movers, what leaving does, the file
  copies; traps where something surprised
doc/adr/0014-*.md, doc/adr/0038-*.md: revisions (§7, §8; the port list
  and the narrowed alternative)
```

Shell (part B):

```yaml
mobile/lib/core/bridge_core_client.dart, core_*.dart: Start's mover,
  typed sends for the two commands
mobile/lib/sync/picture_uploads.dart (new): the relay
mobile/lib/sync/picture_upload_channel.dart (new): the platform
  mover's Dart interface and its method-channel adapter
mobile/lib/main.dart: composes the relay for the process (V12)
mobile/test/support/fake_core_client.dart: the two events and two
  commands, if the fake needs them
mobile/test/sync/picture_uploads_test.dart (new), with a fake platform
  mover
mobile/android/app/src/main/kotlin/dev/keepclone/keepclone/: the six
  Kotlin files above; MainActivity.kt registers the channel
mobile/android/app/src/main/AndroidManifest.xml: permissions, the job
  service, the foreground service, networkSecurityConfig [not under
  H2], fullBackupContent and dataExtractionRules
mobile/android/app/src/main/res/xml/: network_security_config.xml
  [not under H2], backup rules for API <= 30 and 31+
mobile/android/app/src/main/res/values/strings.xml: the words (or
  passed from Dart; the executor picks, the words are V8 and V9)
mobile/doc/architecture/sync.md: when the job starts and ends, the
  relay, what the notification says
mobile/doc/architecture/android-build.md: the trap rewritten [H1]
doc/security.md [H1]: "Over plain http://" no longer says Android's
  cleartext policy is bypassed only by the core's own sockets, and
  "follows no redirect" names the job's sender too
mobile/doc/slices/sync/sync.md: the relay in the slice's page
doc/adr/0021-*.md, doc/adr/0042-*.md [H1]: revisions
core/bindings/flutter/src/android.rs: the send function [H2 only]
```

## Task Checklist

Part A, the core:

1. Check the assumptions in "Definition of done" against the tree.
2. Add the four messages and `Start`'s mover; regenerate the bindings;
   the mobile gate stays clean with the shell still on the core's own
   mover.
3. Under the shell's mover, hand out instead of parking an upload call;
   the out set; no hand-out before the report.
4. An order's answer read by today's meaning, outside a pass, with
   today's events and status.
5. The start report: held, answered, not owed, owed and not held.
6. Cancels: a removal, a 507, a 401/426, `let_go`.
7. The file copies: written at hand-out, removed at answer, cancel and
   sign-out.
8. The attach makes a transfer due now (V5).
9. Tests for the claims below, each red against a build that breaks it;
   B167's and every existing transfer test stay green under the core's
   own mover.
10. Docs and the ADR-0014 and ADR-0038 revisions.

Part B, the Android shell:

11. The Dart relay and its platform interface, with a fake; tests.
12. The Kotlin channel, queue, sender, job, service and notification;
    the manifest and the XML. The sender follows no redirect (RFC028).
13. Switch the Android shell's `Start` to the shell's mover.
14. The device check (below).
15. Docs, the trap, `doc/security.md`, the ADR-0021 and ADR-0042
    revisions.

Claims the tests must prove (the executor picks how):

```yaml
core (cargo test, with a fake mover answering the events):
  - an owed picture is handed out once, its file holds its sealed
    bytes, and a second pass does not hand it out again while it is out
  - every answer leaves row, mark, account state and status as the same
    answer does under the core's own mover (one table, both movers)
  - no order goes out before the start report; a held order is not
    handed out again; an owed one not held is; a kept answer is taken;
    a held order not owed is cancelled
  - an answer for an address not out writes nothing and raises nothing
  - a removal cancels its order and removes its file; its late answer
    changes nothing
  - a sign-out and the server's drop cancel every order and remove
    every file before the tables are emptied
  - a 507 cancels the other orders and nothing is handed out until room
    is read; a 401 cancels every order
  - under the shell's mover a pass downloads while orders are out and
    sends no PUT through its Http port
  - leaving the app cancels no order
  - Uploading while an order is out; a handed-out picture is still owed
    in the status
dart (fvm flutter test, the shared fake core and a fake platform mover):
  - an order reaches the platform mover as the core built it, in order
  - an answer reaches the core unchanged, and the mover is told it was
    taken only after the core replied
  - the report is sent once per start, before anything else of the
    relay's
  - a sign-out's cancel reaches the platform mover though the open
    phase ends in that command
  - a full account or a too-large picture answered while the app is not
    in front asks for the failure words; offline does not
  - no log line carries an order's headers
```

Device check, on the emulator (`doc/toolbox.md`, "Driving the emulator
by hand"; B167's commands in its `50-result.md` are the template; shape
`wlan0`, not `eth0`, see B167's "Noticed"):

```yaml
emulator, API 34 or later:
  - the first criterion: a picture attached, Home within seconds, the
    launcher in front longer than the upload; the row is on the account
    before the return; the tc delta is about one sealed picture
  - the notification while it runs (POST_NOTIFICATIONS granted with
    pm grant), gone after, a tap opens the app
  - a kill during an upload (am kill after Home, or force-stop): no
    crash; the picture goes whole at the next open; a search of the
    app's data directory finds no device token outside the store's own
    entry
  - the backup rules: a backup dry run of the debug app carries nothing
    under the order directory
  - a full account answered while away shows the words (V9)
  - [H1] a server whose certificate chains to a CA in the user store,
    and a plain http:// server (the first check already uses one): the
    picture lands
  - [H1] a server that answers the upload with a redirect: the job does
    not follow it, and the order is answered as failed
emulator, API 33, if an image is installed (else the maintainer):
  - the foreground-service path: the same first check
only a phone shows:
  - a vendor's battery saver stopping or killing the job
  - a real radio handing over mid-upload
  - how the notification looks on the vendor's shade
```

## Boundaries

- **The core's own mover does not change.** `transfer_start`'s
  alternation, the budget, `leave_transfer`, B167's `away` and every
  existing transfer test stay as they are under it; the one change both
  movers share is that an attach makes a transfer due now (V5). The
  browser, the host and the playground run on it.
- **No answer is read in Dart or Kotlin.** The relay and the job pass
  status, body and the kind of no answer through; which answer is a
  success, a failure, a retry or a mark is `blob_answer` and
  `record_upload`'s. The failure notification's trigger is read from
  the core's status (V9).
- **The shell never writes the device token or the order's headers**:
  not to a file, preferences, `JobInfo` extras, a log line or a
  `toString`. ADR-0008 is not revised.
- **No retry outside the core**: no `HttpURLConnection` retry, no job
  reschedule, no WorkManager (V3, V7).
- **No wire or server change.** The PUT, its headers and its body stay
  byte for byte what the core sends today. `backend/` is not touched;
  the server reads no content (ADR-0001).
- **No new dependency**: JobScheduler, `HttpURLConnection` and
  `NotificationCompat` (from `androidx.core`, already on the classpath
  through `FileProvider`) only. A new package is a stop and a question.
- **No file I/O in `keepclone-sync`.** The engine reads the bytes; the
  file copy is written outside it.
- **No stored handed-out state**: no migration of the blob table.
- **Downloads stay on the core's own `Http` port**, on every shell.
  The port carries uploads only (B213 is separate).
- **The sign-out dialog's words do not change** (B204). The push's 413
  handling (B236) and the Offline headline on a slow upload (B211) are
  not touched.
- **Do not start the job or the service from the background**, and do
  not ask for the notification permission (V4, V10).
- **The web shell is not built here** (F099); nothing under
  `frontend/`.

## Definition of done

Product checks the paths imply (`doc/toolbox.md`, `core/CLAUDE.md`,
`mobile/CLAUDE.md`):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate   # messages changed; commit what it wrote, then the toolbox's hash check
cd core && cargo build -p keepclone-flutter
cd mobile/packages/keepclone_core && fvm flutter test
cd mobile/packages/keepclone_core && fvm flutter analyze
cd mobile/packages/keepclone_core && fvm dart format .
cd core && cargo ndk -t x86_64 clippy -p keepclone-flutter -- -D warnings   # android.rs; H2 changes it
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cd core && cargo ndk -t arm64-v8a -t x86_64 -o <jniLibs> build --release -p keepclone-flutter
cd mobile && fvm flutter build apk --debug
grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l   # the toolbox's gate line
cairn arch check
cairn adr check
```

Then the device check above, and once, against a stack of the task's
own (`WEB_PORT=<port> BACKEND_PORT=<port> docker compose -p <project>
up --build -d`), the live tests, since part A touches the transfer;
they run under the core's own mover:

```sh
cd core && KEEPCLONE_SERVER_URL=<url> cargo test -p keepclone-core --test live_sync --test live_convergence --test live_account --test live_session --test live_attachments -- --ignored
```

Assumptions about the tree, to check before the first edit:

- `Command::Start` carries no field today (`messages.rs:30`).
- Upload calls are built only in `transfer.rs` `next_call` and read
  only in `upload_step` / `record_upload`; `blob_answer` is the one
  classifier of a blob status.
- `Application` is generic over `H: Http` and `C: Clock` only, and the
  Flutter binding fills one port, `SecureStore`, through Dart closures.
- `let_go` in `session.rs` is the one place a sign-out and the server's
  drop cancel the passes.
- `mobile/lib/core/` is the only Dart that names
  `package:keepclone_core`; the sync slice reaches the core through it.
- The Android app declares only `INTERNET`, no backup rule and no
  network security config; `androidx.core` is on the classpath
  (`FileProvider` in the manifest).
- `minSdk` and `targetSdk` are Flutter's defaults
  (`app/build.gradle.kts`); the executor reads their values, since the
  service path below 14 depends on `minSdk`.
- The database lives in `getApplicationSupportDirectory()`
  (`main.dart:69-86`), which Android's auto backup includes.

## Risks

- **A trust mismatch [H1]**: a user-store CA or an `http://` server
  that the core accepts and the job refuses would stop every upload for
  that person. The device check with a private CA is what shows it.
- **A dead connection after a network change [H1]**: the platform stack
  sets no `TCP_USER_TIMEOUT`, so B164's 30 s limit does not reach the
  job. The job's network going away stops the job; otherwise the order's
  grown bound ends it. Shown only on a phone moving between networks.
- **The Dart isolate gone while the job runs** (an activity destroyed
  under memory pressure): answers stay in Kotlin's queue until the next
  engine reports them. A job waiting forever for a `taken` that never
  comes would hold the process: the bounded wait is what prevents it.
- **Android refuses to schedule the job** (not visible, a quota):
  shown by the job's answer "not connected" and the picture staying
  owed; logged without the order's headers.
- **The notification in the foreground (V4)** may read as noise on a
  fast link, where it flashes for a second.
- **Status drift**: an answer outside a pass must say in the status
  what a pass's upload said; the parity test is what shows a gap.
- **Swiping the app away** may stop the job on some phones; the picture
  then goes at the next open (V6).

## Split

Too large for one context: about the core change of a new state
machine beside the pass, plus 400-600 lines of Kotlin, a Dart relay and
a device round. It cuts cleanly at V1:

```yaml
F156 (core):    the protocol, the shell's mover in the core, the core's
                own mover unchanged, the bindings regenerated, the core's
                docs, ADR-0014 and ADR-0038. The app is unchanged: it
                still starts on the core's own mover. Host tests only.
F157 (mobile, depends on F156): the relay, the Kotlin mover, the manifest
                and XML, Android on the shell's mover, the device check,
                the shell's docs, doc/security.md, ADR-0021 and [H1]
                ADR-0042. Carries
                the first criterion. A kill falls back to the next open.
F158 (mobile, depends on F157): RFC029 c, the restart after a kill: the
                job started again by Android, a Flutter engine with no
                screen starting the core, the core handed over when the
                screen opens, the job ending at once with nothing owed;
                a device check with a kill mid-upload and with the app
                opened while the engine runs.
```

Splitting is the lead's step (`task-split`).
