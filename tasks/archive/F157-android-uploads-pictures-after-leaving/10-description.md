# Upload a picture on Android after the person leaves the app

# Abstract

A picture added to a note on a slow link goes up only while the app is
open in front: Android cuts the app's network a few seconds after the
person switches away, and the next visit starts the upload from the
first byte. A 4 MB photo on a 320 kbit/s uplink needs about two minutes
in front, so someone who uses the phone in short visits never gets it
to their other devices, while Google Keep finishes the upload on its
own. On Android the app hands the upload to a job of its own that keeps
running after the person leaves.

# Context

Part B of `F155`, split on 2026-10-18; it needs `F156`'s port. `B167`
measured on Android 16 what leaving costs today: 5 to 10 seconds before
the system blocks the app's network, the process frozen about 70
seconds later, and the stalled upload sent whole at the return
(`B167`, `50-result.md`, "Device check").

Decided:

```yaml
RFC011 d: a Kotlin job written by hand, no package: a user-initiated
          data transfer job on Android 14 and later, a data-sync
          foreground service below
RFC028 h1: the job sends with HttpURLConnection; the app's network
          security config trusts user-installed CAs and allows plain
          http for the whole app, mirroring what the core trusts; the
          job refuses every redirect itself (ADR-0044)
RFC029 c: while the process lives the queue is in memory and the token
          rides in the order in memory; after a kill the picture goes
          at the next open until F158 adds the restart
```

The design is in `F155`'s `30-plan.md`: its Signal (RFC028), rows V3,
V4, V6 (the in-memory part), V7-V10, V12 and V13; "The shell
(Android)" in its Implementation Strategy; the shell's files under
"Files to Modify"; items 11-15 of its Task Checklist; the claims under
"dart"; the device check; and its Boundaries, Risks and Definition of
done as they concern the shell. This task's `30-plan.md` builds on
`F156`'s port as F156's plan states it and says what moved from F155;
the defaults taken in preparation are its "Open to veto" table.

Decided in preparation: Android starts a job again by itself when its
process dies while it runs (AOSP source, read 2026-10-18; the plan's
"For F158"). Here such a start, which finds nothing held, ends at once;
`F158` replaces it with the start of the core without a screen.

# Goal

On Android, a sealed picture whose upload is owed goes up after the
person leaves the app, without the app held open, through a job that
carries bytes and reports answers unread. The device token is never
written outside the keychain. While the upload runs, the person sees a
silent notification that goes away by itself.

# Acceptance Criteria

- On the emulator, with a slow shaped uplink and the launcher in front
  for longer than the upload takes, a picture attached just before
  Home lands on the account while the app is away, sent whole at most
  once more than needed. Red today (`B167`'s run A).
- An order reaches the platform's mover as the core built it, and its
  answer reaches the core as the mover read it; the shell decides
  nothing about either. A sign-out's cancel reaches the platform's
  mover although the open phase ends in the same command.
- Nothing the shell writes holds the device token: after a kill during
  an upload, no file in the app's data holds it, a start of the job
  Android makes by itself ends at once without a crash, and the picture
  goes whole at the next open.
- The order directory is excluded from Android backup.
- A picture uploads through the job to a server whose certificate
  chains to a CA in the phone's user store, and to a plain `http://`
  server, as the core's own calls do. A server that answers the upload
  with a redirect is not followed, and the order is answered as failed.
- The notification shows "Uploading N pictures" while orders are held
  and goes when they are done; a tap opens the app; a full account or a
  picture too large, answered while the app is not in front, shows the
  sync screen's words for it.
- `ADR-0021` and `ADR-0042` carry the revisions with their reasoning,
  and `ADR-0044` says its redirect rule holds for the job;
  the trap in `mobile/doc/architecture/android-build.md` keeps its
  measured fact and drops its conclusion; `doc/security.md`'s plain-
  http section names the job (Android's cleartext policy, no redirect)
  and its CA section says the job trusts what the core trusts;
  the shell's sync pages say when the job starts and ends and what the
  notification says.
- The mobile gate in `mobile/CLAUDE.md` is clean.

# Evidence

- `RFC011` (accepted, d), `RFC028` (accepted, h1, and its engineering
  review), `RFC029` (accepted, c)
- `B167`, `50-result.md` "Device check", `artifacts-b7ca4469/`, and
  `core/doc/architecture/attachments.md`, the Android 16 heading
- `mobile/doc/architecture/android-build.md`, "`rustls-platform-verifier`
  ignores `network_security_config`": `HttpURLConnection` refused a
  user-installed CA that the core accepted, measured on API 36
- Android documentation: user-initiated data transfer jobs (Android
  14), foreground service types and the Android 15 data-sync cap
- AOSP `frameworks/base`, `apex/jobscheduler/service/.../job/`
  `JobServiceContext.java` and `JobSchedulerService.java`
  (android14-release and main): a job whose process dies is
  rescheduled; a user-initiated job needs `ACCESS_NETWORK_STATE` for
  its network constraint and a notification within 10 s
- `F156`'s `30-plan.md`, "What F157 and F158 need from this port"
