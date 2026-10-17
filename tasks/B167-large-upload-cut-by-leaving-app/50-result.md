# B167 result

## Commit

On branch `fix/B167-large-upload-cut-by-leaving-app`, cut from main
`7b99aff9` and rebased onto main `8d3a6706`; two commits, tip
`106ba3cb` (committed under the lead's permission). `b3c4a02f`, the
change:

```text
fix(sync): let a picture upload already out finish when the app is left

Every departure cancelled the transfer pass, and the phone's loop then
dropped the upload's request, so a large picture on a slow link started
again from the first byte at each return and never went up for someone
who leaves the app more often than it takes. An upload already sent now
runs on: its answer stores the picture whenever it comes, and while the
app is still away the pass ends there, so nothing new starts in the
background (ADR-0014 section 7). A download, a request not yet taken, a
sign-out and the server's drop still cancel as before.

Closes B167
```

`106ba3cb`, the device step's measurement in `attachments.md`:

```text
doc(sync): say what Android 16 does to an upload left running

Measured on the emulator for B167: the system blocks a left app's
network after a few seconds, long before it freezes the process, so the
kept call stalls and goes whole at the return.
```

Steps the lead's brief took over: the status changes (`roady task
start` and `roady task review` are not run here), the commit, and the
device step's timing (round two, once the emulator is free).

## Summary

A `Background` or `GoingAway` no longer cancels a transfer pass whose
call out is an upload the shell has already taken. The pass is marked
(`InFlight::away`) and raises nothing; its ticket stays named, so the
Flutter binding keeps the call. When the answer comes while the app is
still away, the step is written and raised as any step is; if it asks
for another call, the call is dropped, the engine's plan is forgotten
(`transfer_cancel`) and the pass ends `PassFinished { Cancelled }`.
`Foreground` clears the mark, and the pass goes on as one never left.
A download out, a request not yet taken, a sign-out and the server's
drop cancel as before. Where to look: `leave_transfer`,
`return_transfer` and the `away` arm of `after_step` in
`application/transfer.rs`; `shell_lifecycle` in `application/sync.rs`.

## Acceptance Criteria

| Criterion | Evidence | What it showed |
| --- | --- | --- |
| An upload out at `Background` or `GoingAway` is not cancelled; its later answer confirms the picture; it is not sent a second time. Red at the base | K1: `going_to_the_background_lets_an_upload_out_run_on`, `going_away_lets_an_upload_out_run_on`, `a_second_departure_keeps_the_upload_the_first_kept` (`tests/application_transfer.rs`) | Green on the branch. At `7b99aff9` all three red: the lifecycle command raised `PassFinished { 2, Cancelled }` (`left: 1, right: 0`, `scratchpad B167-base-tests.txt`) |
| While away, the pass makes no further call after the answer; another owed picture waits for the return | K2: `a_kept_uploads_answer_while_away_ends_its_pass_and_the_next_waits` | Green; red at the base (the late answer raised nothing: `left: None`). Mutation M4 (drop the `away` arm) turns it red |
| Back before the answer, the pass goes on as if never left | K3: `coming_back_before_a_kept_uploads_answer_lets_its_pass_go_on` | Green: no transfer due and a second `TransferPass` does nothing meanwhile; after the answer the pass uploads the second picture and ends `Transfer { uploaded: 2 }`. Red at the base (`next_transfer_at` was due). M5 (Foreground keeps the mark) turns it red |
| A download out, and every call out at a sign-out or the server's drop, is let go as before | K4: `going_to_the_background_cancels_a_download_and_keeps_what_it_did`, `going_away_cancels_a_download_and_keeps_what_it_did`; K5: `an_upload_not_yet_taken_is_let_go_when_the_app_leaves`; K6: `a_sign_out_after_leaving_cancels_the_upload_the_departure_kept` (`tests/session.rs`); the existing `a_sign_out_while_a_picture_goes_up_cancels_the_pass` | All green. M1 (keep any taken call) turns K4 and the two rewritten kept-claim tests red; M2 (keep a request not yet taken) turns K5 red; M3 (`cancel_transfer` spares a kept pass) turns K6 red. `Session::closing` is unchanged |
| `attachments.md` and `application-api.md` say what leaving does to a call out; ADR-0014 and ADR-0021 unchanged, and why | `core/doc/architecture/attachments.md`, new section "Leaving the app lets an upload already out run on, and starts nothing after it" with a trap block on `transfer.rs` and `sync.rs` (`cairn context .../sync.rs` now lists it; at the base it did not exist), and its cancel paragraph; `application-api.md`, "Lifecycle is a command, not a port" and the slot table's cancelled row | ADRs: see below |
| On an emulator with a shaped uplink, the picture whose upload was out at Home is on the account at the return, sent once; run B measured | Run A and run B, "Device check" below | **Run A fails on this image.** The app kept the call: bytes went on 6-11 s after Home, where the base would have dropped the call at once. Then Android 16 blocked the app's network (`blocked=APP_BACKGROUND`), the call stalled, and the picture went again whole after the return. Run B is recorded the same way |
| The core gate is clean | `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`, `cargo test --no-fail-fast` | See Tests |

**Why ADR-0014 and ADR-0021 are unchanged** (row 6, the lead's
decision). ADR-0014 §7: "Leaving the foreground starts no transfer and
waits for none — its window is for the edit, and an upload the
platform cuts off goes again at the next launch — and signing out
stops a transfer rather than waiting for it." Each clause still holds:
a departure starts nothing (K2, K5), the lifecycle command waits only
for the flush (K1: it returns with the call still out), an upload the
platform cuts off still goes whole later, and a sign-out still cancels
(K6). ADR-0021 decides no background sync and best-effort delivery of
edits on the way out; a call already on the wire finishing is neither,
and the ADR says nothing of one. Row 6's draft sentence stays in
`30-plan.md` for the maintainer.

## Changes

```yaml
core/crates/keepclone-core/src/application/transfer.rs:
  InFlight.away: the app left while this upload was out
  leave_transfer: keeps a taken upload (marks it), cancels anything else
  return_transfer: clears the mark at Foreground
  after_step(.., away): a step while away parks no call; the plan is
    forgotten and the pass ends Cancelled
  module doc: one sentence on leaving
core/crates/keepclone-core/src/application/sync.rs:
  shell_lifecycle: leave_transfer in place of cancel_transfer;
    Foreground calls return_transfer; the comment on what a departure
    cuts off
core/crates/keepclone-core/tests/application_transfer.rs:
  K1-K5, the two-picture arrangement, uploads_of; the three kept-claim
    tests rewritten on a download out; module doc
core/crates/keepclone-core/tests/session.rs: K6 and its transfer helper
core/doc/architecture/attachments.md: the cancel paragraph; the new
  section replacing "A person who leaves the app more often ... never
  gets it up"
core/doc/architecture/application-api.md: Lifecycle paragraph; the
  slot table's cancelled row and the sentence under it
```

Shared with B178 (agent3): `application/transfer.rs` (`InFlight`,
`transfer`, `transfer_arrived`, `after_step`, `park_transfer`, two new
functions beside `cancel_transfer`), `tests/application_transfer.rs`
(the section "leaving the app with a call out"), `attachments.md` (the
trap "One transfer pass is in flight ..." and the new section). Not
touched: `account/attachments.rs`, `transfer.rs` (engine), `calls.rs`.
No message changed.

## Tests

```yaml
cargo fmt --check:                          clean
cargo clippy --all-targets -- -D warnings:  clean
cargo test --no-fail-fast:                  1943 passed, 0 failed,
                                            62 ignored, 108 suites
                                            (at 106ba3cb)
cairn adr check:                            no findings
cairn arch check:                           no findings
base run (new tests on 7b99aff9 code):      K1 x3, K2, K3, K6 red;
                                            K4, K5 and the rewritten
                                            kept-claim tests green
```

Mutations, each run against `application_transfer` and `session` and
reverted:

| # | Mutation | Red |
| --- | --- | --- |
| M1 | keep any taken call, download too | K4 x2, `a_cancelled_transfer_leaves_the_last_attempt_as_it_was`, `a_cancelled_passs_late_answer_is_not_taken_for_the_next_passs` |
| M2 | keep a request not yet taken | K5 |
| M3 | `cancel_transfer` spares a kept pass | K6 |
| M4 | no end at the answer while away | K2 |
| M5 | `Foreground` does not clear the mark | K3 |
| base | departure cancels everything | K1 x3, K2, K3 |

No mobile gate: nothing under `mobile/` changed. For the device step,
the Android core was cross-built at `b7ca4469` (`cargo ndk`, release,
into this checkout's `jniLibs/`) and the debug APK built over it
(`mobile/build/app/outputs/flutter-apk/app-debug.apk`, carrying
`libkeepclone_flutter.so` for arm64-v8a and x86_64). Neither is
installed yet.

## Device check

Run on 2026-10-09 in round two on `emulator-5554`, image
`google/sdk_gphone16k_x86_64/emu64xa16k:16/BE2A.250530.026.F3/13894323`
(Android 16, 2 GB RAM), a debug APK over the release core built at
`b7ca4469`. The host's load average was 11 to 24 throughout. Frames,
the samples and the logcat are in the task directory's
`artifacts-b7ca4469/` (ignored). The commands, as run:

```sh
# 1. A stack of this task's own (backend/README.md), not :8080
WEB_PORT=9167 BACKEND_PORT=8167 docker compose -p keepclone-b167 up --build -d
curl localhost:8167/actuator/health

# 2. The core and the APK from this checkout (doc/toolbox.md rows)
cd core && ANDROID_NDK_HOME=<sdk>/ndk/<flutter.ndkVersion> cargo ndk \
    -t arm64-v8a -t x86_64 -o ../mobile/android/app/src/main/jniLibs \
    build --release -p keepclone-flutter
cd mobile && fvm flutter build apk --debug
adb -s emulator-5554 install -r mobile/build/app/outputs/flutter-apk/app-debug.apk
adb -s emulator-5554 shell pm clear dev.keepclone.keepclone

# 3. A large picture in the gallery. The picker re-encodes to 2560 px at
#    quality 88, so a noise image of that size keeps its bytes:
#    4 390 984 bytes, about 110 s at 320 kbit/s against an upload bound
#    of about 268 s (16 KiB/s floor). Already made in the scratchpad.
convert -size 2560x2560 xc:gray +noise Random -quality 88 B167-big.jpg
adb -s emulator-5554 push B167-big.jpg /sdcard/Pictures/B167-big.jpg
adb -s emulator-5554 shell am broadcast \
    -a android.intent.action.MEDIA_SCANNER_SCAN_FILE \
    -d file:///sdcard/Pictures/B167-big.jpg

# 4. Join at the network address, not over adb reverse: traffic adb
#    carries never crosses wlan0, so tc would not slow it.
#    In the app: server http://10.0.2.2:8167, create an account.
adb -s emulator-5554 shell ip route get 10.0.2.2     # names wlan0

# 5. Shape the uplink (egress) under root
adb -s emulator-5554 root
adb -s emulator-5554 shell tc qdisc add dev wlan0 root tbf \
    rate 320kbit burst 32kbit latency 400ms
adb -s emulator-5554 shell tc -s qdisc show dev wlan0   # Sent bytes, before

# 6. Run A: attach the picture to a note; about 20 s into the upload
#    (activity reads Uploading; tc Sent bytes rising) press Home
adb -s emulator-5554 shell input keyevent KEYCODE_HOME
#    stay on the launcher about 180 s; two scratch scripts sample every
#    5 s the tc Sent bytes, the pid, /proc/<pid>/oom_score_adj and
#    /sys/fs/cgroup/apps/uid_10216/pid_<pid>/cgroup.freeze
docker compose -p keepclone-b167 exec -T db psql -U keepclone -d keepclone \
    -c "select ciphertext_hash, size_bytes from attachment_blobs"
adb -s emulator-5554 shell dumpsys netpolicy | grep "UID=10216 "
#    then come back
adb -s emulator-5554 shell am start -n dev.keepclone.keepclone/.MainActivity
#    Pass: the row is there before the return; the tc Sent delta is
#    about one sealed picture, not more

# 7. Run B: a second note and picture; about 20 s in, press Home and open
#    Settings; stay about 180 s, sampled as in run A
adb -s emulator-5554 shell am start -a android.settings.SETTINGS
adb -s emulator-5554 logcat -d -v time | grep "freezing\|unfreeze\|lowmemorykiller"
#    then come back, and read the row and the tc delta as in run A
adb -s emulator-5554 shell getprop ro.build.fingerprint   # the image

# 8. Undo
adb -s emulator-5554 shell tc qdisc del dev wlan0 root
adb -s emulator-5554 unroot
#    lay any adb reverse again here if a later step uses one: root and
#    unroot restart adbd and drop the forwards
docker compose -p keepclone-b167 down -v
```

What differed from the commands written in round one:

- The `created_at` column the round-one commands named is not in
  `attachment_blobs` (a later migration dropped it). Whether the row
  existed was read by polling the table instead: before the return,
  and after it.
- The first attach failed: the low-memory killer ended the app
  (371 MB RSS) when the photo picker opened. Photos and Messages were
  force-stopped and `am kill-all` run, and the second attempt held.
- Home in run B took effect about 35 s after the key, under host load
  24; times below count from when the app left the front (its
  `oom_score_adj` went from 0 to 700 at 15:09:50).
- The freeze path is `/sys/fs/cgroup/apps/uid_10216/pid_<pid>/`, not
  `uid_<uid>/pid_<pid>/`.

Sealed sizes on the account: 4 406 353 bytes (run A) and 4 404 322
bytes (run B). The tc counter includes about 4 % of TCP/IP overhead,
so one whole send of either reads about 4.58 MB.

**Run A: fail.**

```yaml
upload starts:         15:02:14 (tc Sent 11 789)
Home:                  15:02:34; the upload ran on at full rate
bytes stop:            between 15:02:40 (982 365) and 15:02:45 (988 745),
                       6-11 s after Home; nothing more while away
network:               dumpsys netpolicy, UID 10216:
                       blocked=APP_BACKGROUND, effective=APP_BACKGROUND,
                       while the process ran (oom_score_adj 700,
                       cgroup.freeze 0)
frozen:                15:03:41.97 (logcat "freezing 28284"), 68 s after
                       Home; oom_score_adj 900 from 15:03:38
row before the return: none (15:05:30)
return:                15:05:31; unfreeze 15:05:27.5
after the return:      Sent 988 759 -> 5 566 875 by 15:07:27: 4.58 MB,
                       one whole send again; row a3be6d74... stored by
                       15:08:03
sent once:             no; about 0.98 MB of the first try was lost
```

Before the change the departure dropped the call at once. Here bytes
went on for 6-11 s after Home, which only a kept call can send, so the
app did what the change says. Android then cut the network first.

**Run B (recorded, no pass or fail):** the same as run A, with Settings
in front.

```yaml
upload starts:         15:08:55 (tc Sent 5 575 844)
left the front:        15:09:50 (Home 15:09:15, late under load)
bytes stop:            between 15:09:55 and 15:10:00 (7 940 803), 5-10 s
                       after leaving; 2.36 MB of the first try sent
frozen:                15:11:00.86, 71 s after leaving
row before the return: none (15:12:56)
return:                15:13:12; unfreeze 15:13:17.4, then the
                       low-memory killer ended the process at 15:13:21
                       (oom_score_adj 900, "min watermark is breached");
                       a new process started at 15:13:23
after the return:      Sent 7 940 817 -> 12 517 304 by 15:15:29: 4.58 MB,
                       one whole send; row 1a278255... stored
```

Run B: sdk_gphone16k_x86_64, Android 16, BE2A.250530.026.F3; the app ran on 5-10 s after Settings came to the front, until Android blocked its network (`APP_BACKGROUND`) with the process still running (frozen at 15:11:00, 71 s after; ended by the low-memory killer at the thaw); the upload restarted whole.

## Documentation

Updated: `core/doc/architecture/attachments.md` and
`core/doc/architecture/application-api.md`, as above. In `106ba3cb`,
`attachments.md` also gained the measurement the plan asks for: a
heading "On Android 16 the network goes first, about ten seconds after
the app leaves", with the image, the numbers and the result. Left alone
on purpose: every ADR (row 6); `mobile/doc/architecture/sync.md`, whose
"cancel()" on `hidden` and `detached` is the shell's timer and stays
true; the dated design note.

## Follow-up

- The follow-up the lead files from run B's number ("Measured first":
  resumable uploads, or a platform upload job). Not filed here. What the
  device showed bears on it. On Android 16 the network is cut about ten
  seconds after the app leaves, long before the freeze. A kept call
  therefore gains seconds only, and the Goal ("goes up across ordinary
  short visits") is not met on that image. Resumable uploads would keep
  the bytes each visit sent. A platform job is the only option that
  sends while the app is away.

## Noticed

- `doc/toolbox.md`, "Driving the emulator by hand", still says to shape
  `eth0`; `D048` carries the correction.
