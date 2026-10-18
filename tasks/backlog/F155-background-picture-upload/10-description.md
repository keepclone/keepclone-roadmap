# Let a picture finish uploading after the person leaves the app

# Abstract

A picture added to a note on a slow link goes up only while the app is
open in front: Android cuts the app's network a few seconds after the
person switches away, and the next visit starts the upload from the
first byte. A 4 MB photo on a 320 kbit/s uplink needs about two minutes
in front, so someone who uses the phone in short visits never gets it
to their other devices, while Google Keep finishes the upload on its
own. The app hands the upload to the phone so it finishes while the
person does other things, on Android now and on iOS when that shell
exists.

# Parts

Split on 2026-10-18. This page is the map and `30-plan.md` the prepared
design; each part's description names the plan's sections it carries,
and F155's acceptance criteria are theirs.

```yaml
F156: the core hands a picture upload out as an order and reads the
      answer by today's rules; the app stays on the core's own sender
F157: on Android a job of the app's own sends the picture after the
      person leaves (depends on F156); a kill means the next open
F158: after a kill, the job restarts and starts the core with no
      screen, which orders the owed pictures again (depends on F157)
```

# Context

Filed from `RFC011` (accepted 2026-10-17, option d). `B167` built the
smallest fix, keeping an upload call already out when the app is left,
and measured on Android 16 what that gains: 5 to 10 seconds before the
system blocks the app's network (`netpolicy APP_BACKGROUND`), with the
process frozen about 70 seconds later; the stalled upload goes whole at
the return (`B167`, `50-result.md`, "Device check";
`core/doc/architecture/attachments.md`, the Android 16 heading).

## Decided in RFC011

```yaml
shape:  the core decides what is owed, in which order, and what every
        answer means; the shell moves the bytes with what its platform
        offers. One port: orders out, answers in.
core:   an order out is a state between owed and answered; at start the
        core takes the shell's report of what it still holds, takes
        their answers, cancels one it no longer owes, and hands out
        again an owed picture the shell no longer holds. Answers are
        read as today: 200, 201, 410, 413 (the server's and a proxy's),
        400, 507, 401, 426, 5xx and "no answer". A repeated upload is
        harmless: a PUT of stored bytes answers 200 and writes nothing
        (doc/architecture/wire-contract.md).
shell:  Android 14 and later a user-initiated data transfer job, below
        14 a data-sync foreground service, written by hand in Kotlin,
        no package (RFC011, "d against e"). iOS later: a background
        URLSession, that shell's task. Web: fetch while the tab is
        open, F099's.
bytes:  an OS upload reads a file and the sealed bytes are rows, so an
        order carries a file copy, deleted when its answer is taken and
        at sign-out.
records: ADR-0021 revised (a sealed picture's upload needs the device
        token and no key, so the biometric trade it names does not
        arise; a transfer the platform holds is not scheduled delivery
        of edits); ADR-0014 §7 ("leaving the foreground starts no
        transfer and waits for none") and §8's turns revised with it;
        ADR-0038's list of ports and its rejected alternative "handing
        sync to the operating system's background scheduler" narrowed.
        P001 is not revised: its test places the bytes in the shell and
        the rule in the core.
B167:   landed as built; its kept call stays for a core that sends its
        own uploads.
```

## Decided in preparation (each open to veto in `30-plan.md`)

- Two movers, one protocol. A shell that moves the bytes itself
  (Android now, iOS later) gets the orders as events and answers with
  commands. A shell that does not (the host, the browser until F099)
  keeps today's path: the core sends its own uploads through its `Http`
  port. Android switches to the shell's mover for every picture upload,
  foreground included.
- Android 14 and later: the user-initiated data transfer job, not an
  expedited WorkManager job (no time cap, no new package).
- The shell's queue lives in memory and the device token rides in the
  order in memory, never written by the shell; ADR-0008 is unchanged.
  After a kill, the job restarts and starts the core with no screen,
  which orders the owed pictures again (`RFC029`, c; `F158`).
- An order that fails while the app is away waits for the next open;
  the core decides every retry.
- The notification: "Uploading 1 picture" / "Uploading N pictures"
  while it runs, silent, gone when done, a tap opens the app. After a
  full account or a picture too large, while the app is not in front,
  one notification in the sync screen's existing words. Nothing for
  offline or a server error.
- No notification permission prompt in this task; the job runs without
  it.
- The sign-out dialog keeps today's words; naming the pictures is B204.

## Answered by the maintainer

- `RFC028` (h1): the job sends with `HttpURLConnection`; the app's
  network security config trusts user-installed CAs and allows plain
  http for the whole app; the job refuses every redirect itself.
  ADR-0042 and the trap in `mobile/doc/architecture/android-build.md`
  are revised in `F157`.
- `RFC029` (c): the restart after a kill, through a Flutter engine
  with no screen (`F158`).

## Affected tasks

- `B204` (sign-out dialog counts what is lost): a picture handed out
  still counts as not uploaded until its answer is taken.
- `B211` (a slow upload makes the app say Offline): the order's "no
  answer" is read as today's upload's; not fixed here.
- `B213` (a large download restarts from zero): the same port could
  carry downloads later; not in this task.
- `F099` (web shell): keeps the core's own mover and adds the leave
  dialog.

# Goal

A sealed picture whose upload is owed goes up after the person leaves
the app, without the app held open, on Android. The core decides what
is owed and what every answer means; the shell moves the bytes through
a port an iOS shell can fill later without touching the core. The
device token is never written outside the keychain. A sign-out cancels
every order and removes every file copy before the tables go. While the
upload runs, the person sees a silent notification that goes away by
itself.

# Acceptance Criteria

- `F156`, `F157` and `F158` are done. F155's criteria were split among
  them: the core's answers, the start report and the cancels go to
  `F156`; the emulator criterion, the token, backup, trust, redirects,
  the notification and ADR-0021/ADR-0042 to `F157`; the restart after a
  kill to `F158`.

# Evidence

- `RFC011` (accepted, option d), its Background and "d against e"
- `B167`, `50-result.md` "Device check", `artifacts-b7ca4469/`, and
  `core/doc/architecture/attachments.md`, the Android 16 heading
- `doc/architecture/wire-contract.md`: a PUT of stored bytes answers
  200 and writes nothing
- `mobile/doc/architecture/android-build.md`, "`rustls-platform-verifier`
  ignores `network_security_config`": `HttpURLConnection` refused a
  user-installed CA that the core accepted, measured on API 36
- Immich's mobile app as the reference for a Flutter app that does
  this on both phones (`mobile/lib/services/foreground_upload.service.dart`,
  `background_upload.service.dart`, `mobile/android/.../background/BackgroundWorker.kt`,
  read 2026-10-17)
- Android documentation: user-initiated data transfer jobs (Android
  14), foreground service types and the Android 15 data-sync cap
