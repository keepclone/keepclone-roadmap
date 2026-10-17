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
        offers. One port, order in (the sealed file, the PUT address,
        the device token), status out.
core:   one new transfer state, handed_out, between owed and answered;
        at start the core asks the shell for every order still out and
        takes their answers, cancels one it no longer knows, and hands
        out again a handed_out row the shell no longer holds. Answers
        are 200, 201, 410, 413, 400, 507 and "no answer", as today.
        A repeated upload is harmless: a PUT of stored bytes answers 200
        and writes nothing (doc/architecture/wire-contract.md).
shell:  Android 14 and later a user-initiated data transfer job
        (JobScheduler, RUN_USER_INITIATED_JOBS, started while the app
        is visible, with the notification the OS requires); below 14 a
        data-sync foreground service. Written by hand, no package:
        RFC011's Discussion, "d against e", says why. The job runs in
        our process, so the notification carries the core's own words
        ("Uploading 1 picture", "Waiting for space on your account.").
        On Android the job reads the device token from the keychain at
        send time and persists no headers, so ADR-0008 holds here.
        iOS later: a background URLSession, where the OS daemon carries
        the request, token included; that is the iOS shell's task and
        the sentence ADR-0008 gains then. Web: fetch while the tab is
        open and the browser's leave dialog while an upload is out,
        F099's.
bytes:  an OS upload reads a file and the sealed bytes are rows, so an
        order writes the bytes to a file beside the database, deleted
        when the answer lands and at sign-out.
sign-out: removes every owed sealed byte on the device, the file copies
        and the orders in the shell's queue with them, through the port
        before the tables go. Before it does, the dialog names the
        pictures not uploaded yet (B204, counted from
        notes_with_pictures_owed, which still counts a picture handed
        out until its answer arrives).
records: ADR-0021 revised (a sealed picture's upload needs the device
        token and no key, so the biometric trade it names does not
        arise; a held transfer is not scheduled delivery of edits);
        ADR-0014 section 7's "leaving the foreground starts no transfer
        and waits for none" revised with it; ADR-0038's rejected
        alternative narrowed and its list of ports gains the transfer
        port; P001 is not revised: its test places the bytes in the
        shell and the rule in the core. Android backup excludes the
        shell's queue (the manifest has no backup rule today).
B167:   lands as built; its kept call and the transfer's `away` state
        are where this task starts.
```

## Open questions

- Job kind on Android 14 and later: the user-initiated data transfer
  job (permission, notification, no time cap) or an expedited
  WorkManager job (no permission, no notification, about ten minutes,
  quota and low-battery deferral, `androidx.work`). RFC011 leaves it to
  this task to measure one picture on a slow link under both.
- After Android kills the process under the hold: does the job restart
  the core without a screen and go on, or does the order wait for the
  next open? The cheaper answer is to wait; RFC011 leaned that way.
- Where the file copy of the sealed bytes lives, and who deletes it
  when the shell's queue and the core disagree about an order.
- The notification's exact words while uploading, on a failure the
  core can name, and on one it cannot.

## Affected tasks

- `B204` (sign-out dialog counts what is lost): its open question is
  answered by RFC011, pictures are named apart.
- `B213` (a large picture arriving on a link that drops): the same
  port could carry downloads later; not in this task.
- `F099` (web shell): the leave dialog while an upload is out.

# Goal

A sealed picture whose upload is owed goes up after the person leaves
the app, without the app held open, on Android. The core decides what
is owed and what every answer means; the shell moves the bytes through
a port an iOS shell can fill later without touching the core. The
device token stays in the keychain on Android. A sign-out removes every
owed byte, order and file copy, and tells the person first. While the
upload runs, the person sees a notification in the app's own words that
goes away by itself.

# Acceptance Criteria

- An upload owed when the app goes to the background is handed to the
  shell and lands on the account while another app is in front, on an
  emulator with a slow shaped uplink and the launcher in front for
  longer than the upload takes. Sent whole at most once more than
  needed. Red today (`B167`'s run A).
- Host test, core: an order handed out and answered 201, 200, 410, 413,
  400 or 507 while the app is away sets the same row state and marks as
  the same answer to the core's own pass does today; no download starts
  while away.
- Host test, core: at start, an order the shell still holds is awaited,
  one the shell no longer holds is handed out again, and an answer for
  an address the core no longer knows is ignored.
- Host test, shell, with a fake port: an owed upload at `hidden` starts
  the hold while the app is visible; the last answer releases it; a
  sign-out cancels every order and deletes every file copy before the
  core empties its tables.
- The Kotlin job persists no request headers; the token is read from
  the keychain at send time. Checked by reading the job's stored state
  on the device after a kill.
- The Android manifest excludes the shell's queue from backup, and
  `adb backup` of the debug app contains no order.
- The notification shows the app's words while uploading and the core's
  failure text when the core can name one; tapping it opens the app.
- `ADR-0021`, `ADR-0014`, `ADR-0038` carry the revisions above with the
  reasoning; `mobile/doc/architecture/sync.md` says when the hold starts
  and ends; `core/doc/architecture/attachments.md` says what leaving the
  app does to an owed upload.
- The core gate in `core/CLAUDE.md` and the mobile gate in
  `mobile/CLAUDE.md` are clean.

# Evidence

- `RFC011` (accepted, option d), its Background and "d against e"
- `B167`, `50-result.md` "Device check", `artifacts-b7ca4469/`, and
  `core/doc/architecture/attachments.md`, the Android 16 heading
- `doc/architecture/wire-contract.md`: a PUT of stored bytes answers
  200 and writes nothing
- Immich's mobile app as the reference for a Flutter app that does
  this on both phones (`mobile/lib/services/foreground_upload.service.dart`,
  `background_upload.service.dart`, `mobile/android/.../background/BackgroundWorker.kt`,
  read 2026-10-17)
- Android documentation: user-initiated data transfer jobs (Android
  14), foreground service types and the Android 15 data-sync cap
