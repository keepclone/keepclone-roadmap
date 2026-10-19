# F157 result

## Commit

Branch `feat/F157-android-uploads-pictures-after-leaving`, rebased onto
main `3fc379f0` (no conflict), two commits, made under the lead's
permission:

```text
363cdf4a feat(sync): keep a picture uploading on Android after the person leaves the app
         (body: what was wrong, the relay, the job, the token in memory,
         noBackupFilesDir, the config and the redirect refusal)
         Closes F157
3a863672 doc(sync): say how a picture's upload outlives the app, and what it trusts
         (body names F157 without a keyword)
```

Review round 1 is folded into the two commits (the log's "Review round
1"). The gate under "Tests" ran on this tip, with `cargo ndk` and the
debug APK rebuilt over the new core. The device checks under the
criteria ran over `4574eefc`, before the round; the round's own device
checks (attach then Home, the kill probe) ran on the same code over
`53de9053`.

## For the maintainer at the accept: mobile/CLAUDE.md

`mobile/CLAUDE.md`, Testing: "**Network:** nothing in this tree opens a
socket." The sentence is now false: `PictureUploadSender.kt` opens one
through `HttpURLConnection` (RFC028, recorded in ADR-0042 and in the
sender's comment). Narrowing it to Dart would make it true. Not edited:
it is your file.

The lead took over: `roady task start` and `roady task review` (not run
here), the store commit. Nothing was pushed.

## For the maintainer at the accept: the ADR revisions

Drafted here, target only, following `doc/adr/00-RULES.md`; please read
all three:

- `doc/adr/0042-the-phones-tls-is-rustls-on-ring.md` (RFC028 h1 with its
  two corrections): the opening says one kind of request goes another
  way (a picture upload the shell carries, on the platform's HTTP stack
  under a config that trusts system and user CAs and allows cleartext
  for the whole app); the plain-http paragraph says the job reads the
  config and the core does not; "What this costs" gains two trust rules
  that must agree, and the job not inheriting the core's dead-connection
  limit; a new section "The upload job uses the platform's stack"; new
  claims r6 (iOS's background sender makes a second trust rule
  unavoidable; address and consent stay the core's) and r7 (a config is
  fixed at build time, so cleartext is app-wide or none); two
  alternatives (RFC028 h2, h3); `binds` adds the config and
  `PictureUploadSender.kt`; `revised: [2026-10-19]` and a Revisions
  entry.
- `doc/adr/0021-foreground-sync-and-best-effort-delivery.md` (RFC011 d,
  RFC029 c): a sentence under the decision and a section "A picture's
  upload outlives the app" (why, how the order goes to the platform's
  job, the token in memory, after a kill Android starts the job and the
  job starts the core with no screen); claims r5 (B167's measurement)
  and r6. **The biometric sentence is worded for the live process only,
  as the lead corrected V17**: "while the process lives this is not the
  trade 'Pull and push are not symmetric' describes … needs the device
  token and no key". The restart's own trade is left to F158 (RFC030).
  `built` stays `partial`; `built_note` names the restart as not built
  (F158) beside the deferred record delivery. Two alternatives (RFC011
  c, e); `binds` adds `picture_uploads.dart` and `PictureUploadJob.kt`;
  `revised` lists the four dates; a Revisions entry. If RFC030 ends in
  its option c, the restart sentence and the `built_note` here change.
- `doc/adr/0044-a-plain-http-server-needs-the-persons-consent.md`: one
  dated Revisions line (and `revised: [2026-10-19]`): the rule holds for
  the job, which sends only to the core's URL and refuses every
  redirect, so r4 stands.

## Summary

The app now starts the core with the shell's mover
(`UploadMover.shell(directory: <noBackupFilesDir>/outgoing)`). A Dart
relay per core client (`lib/sync/picture_uploads.dart`) passes each
order to Kotlin with its `Authorization` revealed at that call, passes
cancels, sends the start report at each move into open, holds answers
until the report is answered, sends each answer unread and tells Kotlin
`taken` only after `Done`. While the app is not resumed, a status read
before and after the answer decides the one failure notice (full
account, or a note newly too large), in the sync screen's words.

Kotlin (six classes beside `LogShare.kt`): a process-wide in-memory
queue; a user-initiated data transfer job on Android 14+ and a data-sync
foreground service below; a sender on `HttpURLConnection` with no
redirect, no retry, a timer per phase and at most 64 KiB of body; the
running and failure notices. `res/xml/network_security_config.xml`
trusts system and user CAs and allows cleartext (RFC028). The screens
send through the relay's watched client, which tells Kotlin `expect`
before an attach, so the job starts while the app is visible even when
the seal ends after Home. Where to look first: `PictureUploads.kt`
(`next`, `expect`, `needsStart`, `stop`, `handOut`), then
`picture_uploads.dart` (`_report`, `_answered`, `_passOn`, `watching`).

## Acceptance Criteria

1. **Slow uplink, Home, the picture lands while away, sent whole at most
   once more than needed.** API 36 emulator, debug APK, uplink shaped to
   320 kbit/s with `tc` on `wlan0`, joined at `http://10.0.2.2` through a
   pass-through probe. Run A: attach 01:33:53, Home 01:34:11; bytes kept
   rising after Home (netpolicy for the UID: `blocked=APP_BACKGROUND …
   effective=NONE`); the server answered 201 at 01:35:49 and the
   `attachment_blobs` row was there at 01:35:52, before any return; tc
   delta 4.57 MB for a 4 404 877-byte sealed picture: sent once, no
   repeat. On main this fails: B167's run A on the same image saw bytes
   stop 6-11 s after Home, no row before the return, and the picture sent
   whole again after it. Run C: a second picture attached during the
   first upload (in front), then Home: "Uploading 2 pictures", both
   stored while away, tc delta 9.16 MB = two pictures, so the running job
   was not scheduled over (V3).
   **Attach, then Home before the seal ends (review round 1).** Own
   stack, debug APK on the final code, same shaping: Done, Home 0.4 s
   later. Device log: the app went to the back at 03:21:08.53, the order
   was handed out 0.7 s after it; no "not in a state to schedule"
   refusal; "Uploading 1 picture"; 201 at 03:23:03 with the launcher in
   front; row stored; tc 4.57 MB, one send. The reviewer saw this case
   fail on the round-0 build (job refused, NotConnected, "Not uploaded
   yet" until the next open). The job was started at the attach
   (`PictureUploads.watching` → `expect`), and a loop with nothing queued
   waited for the order. Tests: 6 in `picture_uploads_test.dart` (below).
2. **Orders and answers pass unread; a sign-out's cancel reaches the
   mover.** `test/sync/picture_uploads_test.dart` (28 tests; the 6 of
   round 1 are an attach telling the platform before the core gets it
   and reaching the core unchanged, three other commands telling nothing,
   a closed relay telling nothing and still sending, a platform that
   cannot be told not stopping the send; red with the call removed and
   with the closed check removed): orders
   reach the platform as built, in order, token revealed; the channel map
   carries every field; an answer reaches the core unchanged; `taken`
   only after `Done`, none after a refusal; the report once per opening,
   before any answer, an early answer waits for its reply, a carried
   answer is taken and not resent, a waiting answer whose order was
   cancelled is dropped, a refused report holds answers to the next
   opening; cancels some and every reach the platform, also when the
   phase ends in the same burst; a closed relay sends nothing; a platform
   that will not take an order answers it `notConnected`.
   `test/phase_route_test.dart`: the report is asked for once when the
   start settles open, not again for a redraw or a repeated
   `PhaseChanged`, again at the next opening, and on the new core after a
   start over. `test/core/core_client_test.dart`: a start over passes the
   same mover. Each claim was run red: report wait off (4 fail), `taken`
   before `Done` (2), closed checks off (1), full trigger loosened (1),
   in-front check off (2), `onOpened` call removed (3 route tests).
   Device: a sign-out during an upload stopped the bytes within 8-14 s
   of the tap (host load about 19), the notice went, `no_backup/outgoing`
   was empty, and the probe saw no 201.
3. **Nothing the shell writes holds the token; a restart by Android ends
   at once; the picture goes whole at the next open.** Run B (API 36):
   upload in flight, Home, `kill -9`. Android started a new process for
   the job about 30 ms later; logcat `picture upload job started with
   nothing held`; no crash (no `AndroidRuntime` error), no notice. A
   search of `/data/data/…` and `/data/user_de/…` for the token's value
   (read off the probe) found it in no file. At the next open the report
   handed the picture out again and it was stored; tc 4.59 MB for the
   second send, so once more than needed. Rerun on the round-1 code: the
   job's process died at the `kill -9`; Android left the restarted job
   pending this time (not started in six minutes), and a forced run
   (`cmd jobscheduler run -f dev.keepclone.keepclone 1`) started it in a
   new process that logged `picture upload job started with nothing
   held` and posted no notice; the picture went whole at the next open.
   Task Manager's Stop (Active
   apps → Stop) killed the process and logged `Dropping … because of user
   stop`; the picture went at the next open.
4. **The order directory is excluded from backup.** Release build, an
   order out with its 4.4 MB copy in `no_backup/outgoing/`: a
   local-transport `bmgr backupnow --non-incremental` backup holds
   `f/keepclone.sqlite`, `f/app_log.jsonl` and `sp/…`, and nothing under
   `no_backup`. (The same check on the debug build was refused "Size
   quota exceeded" by the debug Flutter assets.) Without the change the
   copies would sit beside the database in `filesDir`, which the same
   backup carries.
5. **User-store CA, plain http, redirects.** Release build. A private CA
   in the emulator's user store, a TLS probe at `https://10.0.2.2:8443`
   with a certificate it signed: the core connected and created the
   account, and the picture went through the job (201, while away). Plain
   `http://10.0.2.2:8158`: the picture went through the job (201). Debug
   build, the probe answering the PUT with 307, then 301, pointing at a
   second probe: the job answered `307`/`301` to the core, the second
   probe received nothing, the sync screen read "The last sync failed.
   Trying again shortly." with the picture under "Pictures waiting to go
   out"; set back to pass, it was stored. Without the config,
   `HttpURLConnection` refuses a user CA (measured in U007, the
   android-build trap) and cleartext (targetSdk 36 default).
6. **The notices.** "Uploading 1 picture" with a progress bar, silent,
   on the "Picture uploads" channel, seen in the shade; "Uploading 2
   pictures" in run C; gone when the job ended; a tap on it brought
   `MainActivity` to the front. A fast upload (no shaping, answered in
   0.2 s) posted none (polled every 0.5 s for 12 s). Full account: the
   account's limit set just above its usage, attach, Home; the 507
   answered while away raised "Your account is out of storage." The
   too-large case is covered by the Dart tests only.
7. **Docs.** ADR-0021, ADR-0042, ADR-0044 as above;
   `mobile/doc/architecture/android-build.md`: the trap keeps its
   measured fact, says the config governs the job's stack only, binds the
   config, and the CD names it; `doc/security.md`: plain http names the
   job (app-wide cleartext, the core stays the gate, no redirect), the CA
   section says the job trusts the same, "On the device" gains the sealed
   copies and the token in memory; `mobile/doc/architecture/sync.md`: a
   section on picture uploads (SD, the relay and report, when the job
   starts and ends, the notices, the kill) with three traps;
   `mobile/doc/architecture.md`, `doc/slices/{app,sync,core}`.
8. **Mobile gate**: below, all clean.

## Changes

```yaml
mobile/lib/core/core_bindings.dart: start takes the mover
mobile/lib/core/bridge_core_client.dart: starting/startingOver take it
mobile/lib/core/core_uploads.dart (new): uploadsHeld, uploadAnswered
mobile/lib/core/core_secrets.dart: plaintextOf names its second caller
mobile/lib/sync/picture_uploads.dart (new): the relay; failureWordsFor
mobile/lib/sync/picture_upload_channel.dart (new): the platform interface,
  RevealedOrder, the channel adapter and its codec
mobile/lib/main.dart: the directory and mover, a relay per client (closed
  at a start over), KeepcloneApp.onOpened, PhaseRoute.onOpened in _settle
mobile/test/sync/picture_uploads_test.dart (new); phase_route_test,
  core_client_test, theme_mode_test; tool/measure (core mover passed)
mobile/android/app/src/main/AndroidManifest.xml: five permissions, two
  services, networkSecurityConfig, the comments
mobile/android/app/src/main/res/xml/network_security_config.xml (new)
mobile/android/app/src/main/res/values/strings.xml (new)
mobile/android/app/src/main/kotlin/…: PictureUploads, PictureUploadJob,
  PictureUploadService, PictureUploadSender, PictureUploadNotification,
  PictureUploadChannel (new); MainActivity registers and lets go
mobile/doc/slices/app/meta.yml: app reaches the relay and the channel
docs and ADRs: as above
```

## Tests

On the round-1 tip, rebased onto main 3fc379f0 (same counts as over
53de9053):

```text
cd mobile && fvm dart format .                           0 changed
cd mobile && fvm flutter analyze                         No issues found
cd mobile && fvm flutter test                            2470 passed
grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l   1
grep -rln revealSecret mobile/lib; grep -rln secretFromText mobile/lib
                                                         core_secrets.dart only
                                                         (the alternation form is refused by the harness)
grep -rnE "^.{81,}$" mobile/android/app/src/main/kotlin  prints nothing
cd core && cargo ndk -t arm64-v8a -t x86_64 -o ../mobile/android/app/src/main/jniLibs build --release -p keepclone-flutter   ok
cd mobile && fvm flutter build apk --debug --target-platform android-arm64,android-x64      ok, no Kotlin warning
cairn arch check                                         no findings
cairn adr check                                          no findings
```

Before the round (over 4574eefc, not rerun; no file they cover changed
in the round but the Kotlin, which the debug build compiled):

```text
cd core && cargo build --release -p keepclone-flutter --lib --examples   ok
cd mobile && fvm flutter test tool/measure               6 passed
cd mobile && fvm flutter build apk --release --target-platform android-arm64,android-x64    ok
aapt dump permissions (release): INTERNET, ACCESS_NETWORK_STATE,
  RUN_USER_INITIATED_JOBS, FOREGROUND_SERVICE, FOREGROUND_SERVICE_DATA_SYNC,
  POST_NOTIFICATIONS; lib/ holds arm64-v8a and x86_64 only
```

Device check: own stack `keepclone-f157` (8157/9157), removed after;
`emulator-5554`, `sdk_gphone16k_x86_64` Android 16 BE2A.250530.026.F3;
host load 15-20. Runs as in the criteria above.

**API 33, the service path (V20): run.** `system-images;android-33;default;x86_64`
installed with `sdkmanager`, a scratch AVD (deleted after),
`sdk_phone64_x86_64` 13 TE1A.220922.034, release APK, shaped uplink:
`PictureUploadService` `isForeground=true` with "Uploading 1 picture",
the picture stored while the launcher was in front, tc 4.57 MB (one
send), the service gone after. A `kill -9` during an upload: the process
died "fg +50 FGS", nothing started it again in 40 s, no notice; at the
next open the picture went whole (tc 4.58 MB).

Only a phone shows (not run): a vendor's battery saver or a swipe-away
stopping the job; a real radio handing over mid-upload (no
`TCP_USER_TIMEOUT` on the platform's stack); how the notices look in a
vendor's shade.

## For F158: what the emulator showed

- API 36: a `kill -9` while the job ran had Android start a new process
  for the job about 30 ms later (`Scheduling restart of crashed service
  … PictureUploadJob`, `Start proc … for service`); `onStartJob` found
  nothing held and returned `false`. That process was gone about a
  minute later. A full backup (`bmgr backupnow`) ends the app's process
  with the same restart. Not always at once: in review round 1 a second
  `kill -9` left the job pending and ready, no longer user-initiated
  ("started as UIJ: false", one system stop), and Android had not started
  it after six minutes.
- Task Manager's Stop: `Dropping … PictureUploadJob because of user
  stop`; no restart.
- API 33: the `START_NOT_STICKY` service was not started again.

## Documentation

Updated as listed under criterion 7. Left alone: `mobile/CLAUDE.md`'s
"nothing in this tree opens a socket" (V19: the exception is in ADR-0042
and in the sender's comment), ADR-0008, ADR-0014, ADR-0038.

## Follow-up

None filed here; the lead decides on the two items under Noticed.

## Noticed

- After an answer the core reads as a failure with no wait (a redirect,
  a proxy's 413), the picture is handed out again at every 5 s transfer
  pass while the app is in front, a whole body each time (4.4 MB per
  5 s against the redirecting probe). The core's own mover does the
  same (`record_transfer`'s doc), so this is not new with the shell's
  mover; it costs mobile data against a misconfigured server.
- The image picker leaves plaintext copies of picked photos in the
  app's `cache/` (`91.jpg`, `scaled_91.jpg`).
- The too-large notice counts only the pictures of notes newly on the
  list, while the sync screen's count can be higher.
- The running notice still says "Uploading 1 picture" while a loop waits
  up to 30 s for Dart to take an answer, and while it waits for an
  attach's order.
- ADR-0042 r4's "narrowing trust … is only possible inside rustls" now
  has the network security config beside it, which narrows the job
  alone.
