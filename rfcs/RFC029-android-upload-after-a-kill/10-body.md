# Whether a picture upload handed to Android survives the process being killed

# Background

RFC011 d chose a hand-written Android job for picture uploads. Its costs
line names "restart after a kill, the queue and the token" as part of
the shell's work. F155's plan, prepared 2026-10-18, takes row V6: no
restart, an in-memory queue, no written token. The plan's reasoning is in the task;
it holds no measurement of how often such a job is killed, and no
platform source gives a rate.

# Discussion

The criterion that decides it: whether a picture handed to Android must
reach the server even when Android kills the process while the app is
away. If yes, b, with the token stored a second time under the keys'
protection. If a late upload after the next open is acceptable for that
rare case, a.

The lead recommends a for the first landing: it keeps the token in one
place and the Kotlin half small; b can follow as its own task if the
kill proves common on real phones.

Corrections from the engineering review, which the options above do not
carry: b as RFC011 d names it reads the token from the keychain and
stores no copy, so "a second place the token lives" is a cost of the
shape b describes here, not of d itself. a's "nothing new is written"
leaves out the picture copies the plan writes to disk under both options
(F155 row V11). Under a the platform may start the job again with an
empty queue after a kill; the job must then end at once, which neither
the RFC nor the plan says. Under a, a kill loses no picture: the core
keeps what is owed and sends it again at the next open, on a path host
tests cover; b can be added later in the shell alone.

# Reviews

### engineering (agent) 2026-10-18

Checked first:

- RFC011 d's costs line does say "Restart after a kill, the queue and
  its sweep at sign-out are ours to get right", and its summary says
  "the shell keeps its own order queue across a kill". It also says
  "the job reads the device token from the keychain at send time and
  persists no headers". So d keeps the token in one place. Option b
  here, "a token the core hands it, stored under the same protection
  as the keys", is not d's shape. F155's V6 names d's shape as the
  other choice: a queue in `noBackupFilesDir` without the token, and a
  restarted job that reads the token from the keychain itself.
- How often the process is killed. Android's process-lifecycle page
  puts a process with a foreground service among visible processes,
  "not killed unless doing so is required to keep all foreground
  processes running". The user-initiated data transfer page lists "The
  app process is killed due to low device memory" among the stops. On
  that stop `onStopJob()` is not called, and the page asks the app to
  "persist the data transfer state even if `onStopJob()` isn't called,
  and ... restore this state when `onStartJob()` is called again".
  Neither page gives a rate. Neither says what priority a running
  user-initiated job gives its process. Neither covers vendor battery
  savers. Not verified: whether JobScheduler starts the job again after
  a low-memory kill. A Task Manager Stop prevents any restart. The
  Background says "the measurements of how often such a job is killed
  are in the task". The plan has none: its platform facts are
  "Android documentation, not measured here". B167's device run shows
  the low-memory killer ending the app on a 2 GB emulator, but only
  while the process was cached (`oom_score_adj` 900), not while it
  held a job.
- Persisting the token. ADR-0008 puts the token, the keyring and the
  server's address in the platform keychain through
  `flutter_secure_storage`. Its revisions allow no other copy except
  the web's origin storage. Option b as written would need ADR-0008
  revised. Neither the RFC nor b says so. d's own shape needs no
  revision, but it costs Kotlin reading `flutter_secure_storage`'s
  internal storage format (V6). That couples the job to a plugin's
  private layout behind the `SecureStore` port.

1. **Records and contracts.** a: no record beyond what F155 already
   revises (ADR-0014, ADR-0021, ADR-0038, under H1 ADR-0042). ADR-0008
   stands. No wire, schema or slice change past F155's. b as written:
   ADR-0008 revised for a second token copy, plus a new on-disk queue
   in the shell. Under d's shape, ADR-0008 stands, but the Kotlin job
   depends on `flutter_secure_storage`'s storage format. Neither option
   touches the wire or the server.
2. **Rules in the core (P001).** a: yes. The core alone knows what is
   owed. After a kill, the start report (`UploadsHeld`) is empty, and
   the core hands the picture out again by its existing rule. b keeps
   the rules in the core, because answers wait in the shell's queue
   for the next start report. But b adds a second record of what is
   out, which must agree with the core's owed rows across a kill and a
   sign-out.
3. **Where the complexity sits.** a holds it in one scope: an
   in-memory queue in one Kotlin class, with no new dependency and no
   second name. b spreads it over a persisted queue file, a restart
   path in `onStartJob`, a token read outside the Dart port, and a
   wipe at sign-out. Each of these sits in a different file.
4. **Tests.** a: what happens after a kill is the core's start-up
   rule. "An order handed out with no `UploadsHeld` entry goes out
   again" is a host test, and F155's plan lists it. The Kotlin side
   is checked only on a device (V13), as under b. b: the restart path
   runs only on a device. No host test reaches it, and V13 adds no
   Kotlin unit tests. **Omitted under a:** the platform may call
   `onStartJob` again in a new process whose queue is empty. The job
   must then post its notification and finish at once without
   rescheduling. Below 14 the service must not be sticky. The plan's
   `am kill` device check should show this. Neither the RFC nor V6
   says it.
5. **Docs and going back.** a: the shell's architecture page has to
   say why the queue lives in memory, and that a kill sends the
   picture whole at the next open. Going back is not needed to reach
   b later. V6 says the start report already carries what a restart
   would hand back, so b can be added in the shell alone, with
   nothing of a undone. b: a token-lifetime and sign-out section and,
   in its written shape, an ADR-0008 revision. Undoing b means
   deleting the persisted file and its wipe.

**Overclaimed or omitted.**

- b is written with a second token copy. d's shape avoids that copy,
  so "a second place the token lives" is a cost of the RFC's b, not
  of d. The Discussion repeats it. b's real choice is between two
  costs: a token copy, which revises ADR-0008, or a Kotlin read of
  the plugin's storage.
- "Rare" rests on the documentation alone. The Background says
  measurements exist, and they do not.
- a's gain "nothing new is written to the phone" holds for the queue
  and the token. The file copies under `outgoing/` are written under
  both options (V11).
- See answer 4: the job being started again after a kill under a.

Verdict: accept a. A kill loses no picture under a, because the core
sends it again at the next open on a host-tested path. b can be added
later in the shell alone without undoing a, so b's device-only restart
path and its second token location are not worth taking before a
phone shows that the kill happens.
