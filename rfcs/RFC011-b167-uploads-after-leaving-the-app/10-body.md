# Should a picture keep uploading after the person leaves the app, and how?

# Background

B167's plan ("Measured first") built the smallest fix, keeping an upload
call already out when the app is left, and said the rest is measured
before it is decided. The measurement, on the emulator's Android 16
image (sdk_gphone16k_x86_64, build BE2A.250530.026.F3), 2026-10-09:

```yaml
run A (Home, launcher in front):
  upload started 15:02:14, Home 15:02:34
  bytes kept flowing 6-11 s after Home (0.98 MB of 4.4 MB)
  then netpolicy blocked the uid (APP_BACKGROUND), process running
  frozen 68 s after Home; no row on the account at the return
  at the return the upload went up whole again: 0.98 MB lost
run B (Settings in front):
  network blocked 5-10 s after leaving the front
  frozen 71 s after; ended by the low-memory killer at the thaw
  the upload restarted whole
```

Before B167 the call was dropped at Home; B167 keeps it, so the core's
part holds; Android's part does not. The readings (the netpolicy
block, the freeze, the kill) come from one emulator image under heavy
host load, not from a phone; a phone's battery settings may differ,
and nothing about them is measured. The whole record is in B167's
50-result.md ("Device check") and `artifacts-b7ca4469/` in its task
directory.

Google Keep keeps uploading after the app is left: a photo added on a
slow link appears on the other device without the phone being held
open.

ADR-0021 ("Sync runs in the foreground; delivery is best-effort on the
way out") rejected background sync; one of its reasons is that adopting
it costs the strong form of the biometric lock permanently. A sealed
picture's upload needs only the device token and the sealed bytes, not
the account key, so that reason does not reach option c; the other
reasons (a device that never comes back hears nothing) are about
deletions, not uploads. ADR-0014 section 7 says leaving the foreground
starts no transfer and waits for none. ADR-0038 rejected handing sync
to the OS scheduler because ADR-0021 stands.

Option c has one shape, after the first engineering review: the shell
holds the process and its network while the core's own pass sends, so
every answer to an upload (507, 413, 410, 400) stays in the core and
nothing is uploaded twice.

## What each platform offers once the person has left

The hold c relies on is Android's: a user-initiated data transfer job
(Android 14 and later) or a data-sync foreground service keeps a
process running and lifts the background network block, against an
install-time permission and a notification the OS shows. iOS has no
hold for minutes: `beginBackgroundTask` gives about 30 seconds, a
`BGProcessingTask` runs when the OS chooses, and the one way a long
upload finishes with the app suspended is a background `URLSession`,
where an OS daemon sends from a file and relaunches the app to hand
over the status; no permission, no notification. The browser has
nothing: `fetch` with `keepalive` is capped at 64 KB and the Background
Fetch API is Chrome-only.

Immich, which has to get photos up reliably from both phones, uses both
shapes. On Android a WorkManager worker starts a second, headless
Flutter engine and runs Immich's own Dart upload code; when the person
has exempted the app from battery optimisation it promotes itself to a
data-sync foreground service, otherwise it is ordinary work under
WorkManager's limits. On iOS it hands upload tasks to the
`background_downloader` package over a background `URLSession`, and its
own code reads the answer when iOS delivers it
(`mobile/lib/services/foreground_upload.service.dart`,
`background_upload.service.dart`,
`mobile/android/app/src/main/kotlin/app/alextran/immich/background/BackgroundWorker.kt`,
read 2026-10-17).

Immich's Android path is older than its use of the package: the
WorkManager worker and its headless engine date from 2022 (pull request
382), the package came in 2024 for downloads. Immich is now leaving the
package: foreground backup moved to Dart's own HTTP client because the
package "isn't designed to handle a large amount of upload items" (pull
request 24883), its auth integration is called a stopgap "until
background_downloader is removed" (26911), and an own iOS background
upload plugin is open (23700). Its reasons are a photo library's:
thousands of queued items, iCloud downloads before upload, live photos,
rate limits, cookie and mTLS auth. A note's few sealed blobs, one PUT
each with a bearer header, are the package's ordinary path. What
carries over is that the package's largest known user is replacing it,
which weighs on e's "replaceable later" and is why the port is ours.

## The shape d and e take

The core orders and judges; the shell moves the bytes.

```yaml
core, the same on every platform:
  which pictures are owed, in which order, and when to try again
  the order: the sealed bytes, the PUT address, the device token
  what 200, 201, 410, 413, 400, 507 and "no answer" mean; the marks shown
  one new transfer state, handed_out, between owed and answered
shell, per platform, behind one port (order in, status out):
  Android 14+   user-initiated data transfer job, its notification
  Android < 14  WorkManager work or a data-sync service, its notification
  iOS           background URLSession; no permission, no notification
  web           fetch while the tab is open; the browser's leave dialog
                while an upload is out
```

P001's test (r3) is "would it be the same on every platform?", and what
it forbids a shell is a rule. Moving bytes is not a rule, and how a
transfer outlives the person leaving is different on each platform. So
this shape revises P001 nowhere; it corrects the reading the first
engineering review and this RFC's earlier text used, that an upload's
HTTP has to stay in the core. The core's `Http` port
(`keepclone-sync/src/ports.rs`) stays for records and for everything
else.

Two facts keep the shape cheap. A blob `PUT` is content-addressed: the
same bytes a second time answer 200 and write nothing
(`doc/architecture/wire-contract.md`), so an answer lost between the OS
and the core costs one repeated upload, not a reconciliation. And
ADR-0021's header says platform-scheduled background delivery is
deferred, not rejected; its biometric reason is about the account key,
which a sealed picture's upload never needs.

Two costs both d and e carry that c does not. The device token leaves
the keychain: an order handed to the OS or to a package carries it, so
a copy rests in app-private storage for as long as the upload is out,
which ADR-0008 ("The auth token lives in the platform keychain") does
not allow today. Immich has no such rule: its token rests in its
database and in the platform's cookie store, with Android backup
switched off, and a background upload picks it up from the cookie store
(`HttpClientManager.kt`, `URLSessionManager.swift`, read 2026-10-17).
Option f is the one shape that keeps the token in the keychain, at the
price of a server-minted grant. And an OS upload reads a
file, and the sealed bytes are rows (`core/doc/architecture/attachments.md`,
"Rows rather than files"). An order writes the bytes to a file beside
the database, deleted when the answer lands and at sign-out, and the
shell's queue holds the order, device token included, until then. On
iOS the daemon may finish an order after the app signed out; if F105's
best-effort revoke did not reach the server the bytes land on the
account, which is what the other devices want, and the answer then
meets a core with no account and is ignored as a stale ticket is today.

# Discussion

What decides it: whether a large picture may demand that the phone is
held in front for minutes (a, b), or must go up on its own as it does
in Keep (c, d, e); and if the latter, whether the core sends while the
shell holds the process (c, which has no iOS shape) or the shell moves
the bytes on what each platform offers (d by hand, e on
`background_downloader`). b is the cheaper half of the problem and also
answers B213; it does not answer the Goal on its own. c meets the Goal
on Android only. d and e meet it on both phones and differ in who
writes and keeps the platform halves, and in a dependency.

c's three agent reviews were given on c as it stands and are left as
given; d and e have rows of their own.

Under every option:

- **The web shell** uploads while the tab is open. While an upload is
  out it arms a `beforeunload` handler, so the browser asks before the
  tab closes. The browser's dialog shows its own fixed words, so the
  picture's mark and the sync screen say beforehand what a close does:
  the upload is cut, the sealed bytes stay in the browser's storage for
  this origin, and the next visit sends them again from the start. A
  browser may evict a site's storage unless the site asks for
  persistence, and a picture evicted before its upload landed is gone.
  The words are the web shell's (F099).
- **A sign-out removes every owed sealed byte on this device**, for
  privacy: the rows as today, and under d and e the file copies, the
  orders and the token in the shell's queue, under e the package's own
  database with them, all through the port before the tables go. Before
  it does, the dialog says what is lost. Today's "Changes that have not
  reached the server yet are lost." stands, and B204 makes it name the
  pictures not uploaded yet, counted from `notes_with_pictures_owed`,
  which under d and e still counts a picture handed to the OS until its
  answer arrives. B204's open question, whether a picture is named
  apart from an edit, is answered yes here.

**d against e.** Both share the shape and the port; the package is the
only difference. Measured on 2026-10-17, `background_downloader` 9.6.4
is 14,979 lines of Dart, 9,651 of Kotlin and 5,842 of Swift, with eight
Dart and five Android dependencies, and this app would use about a tenth
of it: one upload task kind with headers, the job on Android 14 and
later, the foreground service below, one notification, the queue. Its
retries would be off, its resume cannot serve a PUT, and its one failure
text cannot say why an upload stopped while the app is closed; a
JobService of our own runs in our process and can put the core's words
("Waiting for space on your account.") in the notification. On Android
d reads the token from the keychain at send time and stores no copy, so
ADR-0008 holds there until an iOS shell exists. d's Android half is
about 500 to 800 lines of Kotlin, two to three units of work against
e's one, tested on a device as e's checks (the job, the notification,
the backup rule, the token sweep) would be too; its iOS half, 300 to 500
lines of Swift, is paid when that shell is built, under either option.
A rewrite away from the package, which its largest user is doing, is
d's halves behind the same port. Two points would have turned it: a
later need for resumable background downloads (B213), or d's Android
half costing more than about four units of device rounds. An expedited
WorkManager job (no permission, no notification, about ten minutes) is
a variant for the task to measure against the user-initiated job.

If c, d or e is chosen, B167's kept call still lands (it is correct,
and the `away` state it adds to the transfer is where a held pass ends
its wait), B167 is re-scoped to what it built, and the platform work is
a new task that drafts the ADR-0021 and ADR-0014 revisions, says what
the notification says and shows on a failure, names the fallback below
Android 14, and under d or e names the port, the file copies' lifetime
and the sign-out's sweep of the queue. If a or b, B167's Goal and
acceptance criteria are narrowed by task-update and the task lands as
built, with the sentence a asks for.

# Reviews

### engineering (agent) 2026-10-09

Evidence relied on: B167's run A and run B on one emulator image
(Android 16, 2 GB RAM, host load 11 to 24). The netpolicy block, the
freeze and the kill are read from there, not from a phone.

Option c names two shapes that differ in cost, and the answers below
keep them apart:

```yaml
c-keep: a platform hold (a data-sync foreground service, or a
        user-initiated data transfer job) that the shell starts while
        an upload is owed and stops when none is; the process stays
        out of the netpolicy block and the freezer, and the core's
        own transfer pass goes on sending
c-own:  the job does the upload itself with the sealed bytes and the
        device token, and the core learns the answer at the next start
        (the RFC's text)
```

1. What each option changes.
   - a: no slice, record or contract; B167's two doc sections.
   - b: the attachment wire contract (ADR-0014: a partial upload, its
     offset, its expiry), the backend's blob storage and schema, the
     core's sync crate transfer on both directions. ADR-0014 §3 and §5
     (a marker over a partial blob) need a revision.
   - c-keep: the mobile shell's sync slice (a platform port, one
     Android service, manifest entries), the core's
     `application/transfer.rs` "away" rule B167 added. Records:
     ADR-0021 revised, ADR-0038's rejected alternative narrowed, and
     **ADR-0014 §7**, which the RFC does not name: "Leaving the
     foreground starts no transfer and waits for none" stops holding
     once the pass sends its next upload while away. No wire change.
   - c-own: all of c-keep's records, plus a second HTTP client in the
     shell, the shell reading the device token, and a reconciliation
     state in the core (an address sent by the job, confirmed later).
2. The rule's home.
   - c-own fails P001: the answers to an upload (507 full, 413 too
     large, 410 deleted, 400 hash mismatch) and their effects are a
     core rule, and c-own handles them in Kotlin or in a later
     reconciliation.
   - c-keep passes: the core keeps deciding what is owed and what an
     answer means; the shell only holds the process while the core's
     status says an upload is owed.
3. Where the complexity sits.
   - c-keep: one shell port and one Android service; in the core, one
     flag beside B167's `away` (held: the pass goes on through every
     owed upload, still no downloads and no record flush). No new
     package if it uses the platform API directly; WorkManager would
     add `androidx.work` and still run a foreground service underneath
     for a long upload.
   - c-own ripples: shell, core, a second name for "the upload" and a
     persisted state for an answer the core did not see.
4. Tests that would catch a wrong build.
   - c-keep, on the host: a core test "an upload owed while the app is
     away and held goes on to the next upload, and nothing downloads";
     B167's K tests for "away and not held cancels"; a Dart test with a
     fake hold port "an owed upload at `hidden` starts the hold, the
     last upload's answer stops it". Only the service itself (it
     starts, the notification shows, the network stays open) needs a
     device, as B167's run A does.
   - c-own adds host tests for the reconciliation, but the job's own
     answer handling runs only on a device.
5. Documentation and the way back.
   - The ADR-0021 revision says why: a sealed picture's upload needs the
     device token and no key, so the strong biometric lock is not
     traded; a held process is not scheduled delivery of edits. The
     ADR-0014 §7 revision says what leaving now does to an owed upload.
     `mobile/doc/architecture/sync.md` gets the hold, its permission
     and its notification.
   - Going back from c-keep: delete the service, the manifest entries,
     the port and the core flag, and revert the revisions. From c-own
     the reconciliation state stays in stored data and has to be
     migrated away.

Verdict: questions. Option c can be accepted only in the c-keep shape;
the RFC has to say the job holds the process for the core's own pass
rather than uploading by itself, and add ADR-0014 §7 to what c revises.

### user (agent) 2026-10-09

The two shapes of c named under engineering are used here too: c-keep
(the platform holds the app while the core's own pass uploads) and
c-own (the job uploads by itself, the app learns the answer at the
next start).

1. What the person sees.
   - a: the picture shows a cloud, "Not uploaded yet", until the app
     has been open long enough in one visit; on 320 kbit/s that is
     about two minutes for a 4 MB photo. The sync screen adds that
     pictures upload while the app is open. The person learns to wait.
   - b: the same marks, but each visit moves the upload on; after
     enough short visits the mark goes. Nothing says how far it got.
   - c: after leaving the app, a notification is shown while the
     upload runs (Android requires one), and the mark is gone at the
     next open. On Android 13 or later the app may ask for permission
     to show notifications; without it the upload still runs, and the
     notification is only listed in the system's running-apps list.
2. Loss and return.
   - No option loses a picture: it is sealed and stored on the phone at
     attach, and stays until the account stores it.
   - Under a and b the phone holds the only copy for longer: a phone
     lost, reset or with the app removed before the upload finishes
     loses the picture, and the second device shows the reserved space
     "not yet" until then. c makes that window minutes instead of
     visits.
   - A picture removed on the second device meanwhile: c-keep goes
     through the core's existing 410 handling; c-own stores bytes the
     account then has to delete, and counts them against the storage
     limit until it does.
   - Nothing comes back unasked under any option.
3. State and failure under c.
   - The notification says what runs ("Uploading 1 picture") and goes
     when it is done; the sync screen and the picture's mark say the
     same. A full account or a picture too large ends the upload with
     the app's existing marks ("Waiting for space on your account.",
     "Too large for this server. Delete it from the note.").
   - In c-keep the core sets those marks at once; in c-own they wait
     for the next start, and the notification cannot say why it
     stopped. The RFC does not say what the notification says or what
     it shows on a failure; the task has to.
4. What Keep never asks.
   - a asks the person to keep the app open while a picture uploads.
     Keep never asks that.
   - c shows a notification Keep, as far as I know, does not show for
     its own uploads; it is shown, not hidden, so nothing happens
     behind the person's back. A permission prompt is one Keep also
     makes, for its reminders.
5. Keep in the same situation.
   - A photo added on a slow link reaches the other device with Keep
     closed (the RFC's claim; it matches Keep's sync running outside
     the app). c matches that result. The difference, a notification
     for a minute or two, is one the person would take over holding
     the app open, provided it is silent and goes away by itself.

Verdict: accept, option c, in the c-keep shape.

### engineering (agent) 2026-10-09

On the reworked RFC (store ba2ec22), option c in its one shape.

1. Records and contracts: c changes the mobile shell's sync slice (a
   hold port, an Android job and a service, manifest entries) and the
   core's `application/transfer.rs`; ADR-0021 and ADR-0014 §7 revised,
   ADR-0038's rejected alternative narrowed. No wire or schema contract
   changes. a changes nothing; b changes the attachment wire contract
   and the server's storage.
2. Rule in the core: yes for c. What is owed, in which order, and what
   each answer means stay in the core (P001); the shell only holds the
   process while the core says an upload is owed.
3. Complexity: held in two scopes, the shell's hold and one core rule
   beside B167's `away`. **One correction:** c says "the core sends as
   it does today, from B167's kept call", and it does not. B167 keeps
   only the call already out, and the step after its answer cancels the
   pass (`after_step` with `away`). A second owed picture, or an upload
   not yet taken at the departure, is not sent. c needs a core change:
   while the shell holds the process, the pass goes on through every
   owed upload, and still downloads nothing. No new package.
4. Tests on the host: a core test "an upload owed while the app is away
   and held goes on to the next upload, and nothing downloads"; B167's
   K tests for "away and not held cancels"; a Dart test with a fake
   hold port "an owed upload starts the hold while visible, and the
   pass's end releases it". The job, the service and the notification
   need a device check like B167's run A.
5. Documentation: the two revisions say why (a sealed picture's upload
   needs no key; a held process is not scheduled delivery of edits),
   and `mobile/doc/architecture/sync.md` says when the hold starts and
   ends. Going back: remove the shell's hold and the core rule, and
   revert the revisions; nothing stored needs migrating.

**One more correction:** the Discussion still says c costs "a second
upload path"; the option now has none.

Verdict: accept, option c.

### engineering (agent) 2026-10-17

On options d and e as the RFC now states them; a, b and c are covered
by the three reviews above and are named here only for comparison.
Records read: P001, ADR-0008, ADR-0038, and the blob section of
`doc/architecture/wire-contract.md`.

1. What each option changes or breaks.
   - a, b, c: as the reviews above say. c keeps the token in the
     keychain and the HTTP in the core; it changes no record beyond
     ADR-0021, ADR-0014 §7 and ADR-0038's rejected alternative.
   - d and e share these changes:
     - the core's sync crate: picture uploads leave the `Http` port
       for a new port (order out, status in), foreground included;
       one new transfer state, `handed_out`;
     - the mobile shell's sync slice: the port's Android half, and
       an iOS half later;
     - the web shell (F099): the same port over `fetch`;
     - `core/doc/architecture/attachments.md` ("Rows rather than
       files"): a file copy of the sealed bytes per order;
     - records: ADR-0021 and ADR-0014 §7 as under c, and ADR-0038,
       whose port list ("three ports": SecureStore, Clock, Http)
       gains a fourth. The RFC names the first two for d and e and
       not ADR-0038's port list.
     - **ADR-0008**, which the RFC does not name. It says the bearer
       token lives in the platform keychain and not in plain storage.
       Under d and e "the shell's queue holds the order, device token
       included" on disk.
   - d only: hand-written Kotlin (a job and a service) and Swift. d
     can keep the token out of its queue: its Android half runs in
     the app's process and can read the token from the keychain when
     it sends. Its iOS half has to put the header on the request; the
     OS daemon then holds it, which is the OS's store, not ours.
   - e only: the `background_downloader` package and what it pulls in
     (`androidx.work` below Android 14). The package stores each task,
     headers included, in its own storage, and below Android 14
     WorkManager also stores the task in its own SQLite database. So
     the token is written in plain form in two stores the app does not
     own, which ADR-0008 forbids unless it is revised.
   - Wire and schema contracts: no change under d or e. The blob `PUT`
     stays as it is; a repeated upload answers 200 and writes nothing.
2. Rule in the core.
   - e passes on P001's own test (r3: "would it be the same on every
     platform?"). Moving bytes past the person leaving is different
     on each platform, and P001 forbids a shell a rule, not a byte.
     ADR-0038 already has the shell fill the `Http` port, so a shell
     doing HTTP is not new. I agree with the RFC's corrected reading.
   - Two places where e as written lets a rule slip into the package:
     - "when to try again" is listed as the core's, and "its retry
       behaviour is what it offers" is listed as e's cost. Both cannot
       decide. The package's retries have to be off, so the core alone
       decides when an order is handed out again.
     - the core's list of answers (200, 201, 410, 413, 400, no answer)
       leaves out 507 `account_full`, which the wire contract gives an
       upload on a full account. c's text named it. The core has to
       read it under d and e too.
   - Missing rule: what the core does with an order still `handed_out`
     at app start whose order the shell no longer has (the OS dropped
     it, a swipe killed it, the 4-hour cap on iOS ended it). The
     simplest rule fits the content-addressed `PUT`: at each start the
     core hands out every `handed_out` order again, keyed by the blob's
     hash, and the shell ignores one it already holds.
3. Where the complexity sits.
   - e: the core change sits in the transfer pass and one port. The
     shell change is one port adapter over the package. That is held
     in few scopes.
   - What spreads under e is not code but stored state: an order and
     the token sit in the core's tables, in a file per order, in the
     package's storage, and below Android 14 in WorkManager's database.
     The sign-out sweep has to reach all four. c has one of them.
   - e adds a large dependency that owns picture HTTP. d adds no
     dependency and three hand-written halves.
   - One name: the RFC calls the same thing "order" and "task" (the
     package's word). The core and the port should use "order" only.
4. Tests that would catch a wrong build.
   - On the host, with a fake port: "an owed picture is handed out once
     and marked `handed_out`"; "a 507 answer shows the full-account
     mark and hands nothing out again until room is freed"; "an order
     still `handed_out` at start is handed out again under the same
     hash"; "sign-out asks the port to drop every order and file before
     the tables go". These run under `cargo test`.
   - In Dart, the adapter behind an interface with a fake package:
     "a status from the package reaches the core unchanged".
   - Only on a device: that the package's job runs after the app is
     left, that the notification shows, and that after a sign-out no
     store on the phone still holds the token (the package's storage,
     WorkManager's database). The last one is the check that would
     catch e built wrong on ADR-0008, and no host test can see it.
   - d moves more of this onto devices: three halves, each with its own
     device check.
5. Documentation and the way back.
   - The ADR-0021 and ADR-0014 §7 revisions, as the RFC says. Also the
     ADR-0038 port list, and ADR-0008: either revised to say why a
     sealed picture's order may carry the token outside the keychain
     (it is revocable and cleared at sign-out), or kept, with the
     shape that keeps the token out of the package's storage.
   - `core/doc/architecture/attachments.md` says why a picture now
     also exists as a file for a while.
   - Going back from e: remove the package and the adapter, return the
     upload to the `Http` port, drop `handed_out` from stored state
     (one migration of the transfer table), and revert the revisions.
     A phone that signed out under e may still hold package or
     WorkManager rows; the way back cannot reach them.

Verdict: questions. e passes P001 in the RFC's reading, but the RFC
does not name ADR-0008, and as written e writes the device token into
the package's storage and WorkManager's database. The RFC has to say
whether ADR-0008 is revised for a picture order or how e keeps the
token out. It also has to add 507 to the core's answers, turn the
package's retries off, and give the start-up rule for an order still
handed out.

### user (agent) 2026-10-17

On options d and e; a, b and c as the user review above judges them.
For the person, d and e look almost the same. Where they differ, it
is in what the notification can say, and that is named below.

1. What the person sees or does.
   - a, b, c: as the review above.
   - d and e on Android: they add a picture and leave the app. A
     notification shows while the upload runs ("Uploading 1 picture")
     and goes when it is done; the other device shows the picture
     without the phone being opened again. On Android 13 or later the
     app may ask once to show notifications, as under c.
   - d and e on iOS (a later shell): nothing is shown after leaving;
     the OS sends the picture and the mark is gone at the next open.
     No permission, no notification.
   - d and e on the web: the same under every option; the browser asks
     before a tab closes while an upload is out.
   - d versus e: under d every word and state of the notification is
     ours. Under e it is what the package's notification settings
     offer: a text per state (running, done, failed, paused), filled
     from our config. While the app is not running, the package's
     failure text cannot tell a full account from a too-large picture.
2. Loss and return.
   - No option loses a picture the person added: it is sealed and kept
     on the phone until the account confirms it, and under d and e a
     picture handed to the OS still counts as not uploaded until its
     answer arrives.
   - Swiping the app away stops the upload under d and e. The picture
     is not lost; it waits as "Not uploaded yet" and goes up at the
     next open, provided the core hands out again every order that
     had no answer (the engineering review asks the RFC for that
     rule). Without the rule the picture would wait for an answer that
     never comes, and the sync screen would say "Uploading" with
     nothing being sent.
   - A picture removed on the second device meanwhile: the upload gets
     410, the core reads it when the answer reaches it, and the
     picture is not stored. Nothing comes back.
   - Sign-out on iOS: the RFC says the daemon may finish an order after
     the sign-out. The dialog then said the picture is lost, and it
     reaches the other devices anyway. That is the picture the person
     added, not one they deleted, so nothing comes back against their
     wish; it is a surprise in the person's favour. On Android a
     sign-out cancels the order, so the dialog is exact there.
   - A note, an edit or the order of notes: not touched by any option;
     records still sync in the foreground.
3. State and failure under e.
   - While the upload runs: the notification on Android, the mark on
     the picture and the sync screen. They agree, because all three
     come from the core counting the picture as not uploaded.
   - A failure while the app is running: the core reads the answer at
     once and shows the existing marks ("Waiting for space on your
     account.", "Too large for this server. Delete it from the
     note.").
   - A failure while the app is not running: the notification shows
     the package's one failure text, and the core's mark says the
     reason at the next open. So the failure text has to send the
     person to the app, for example "A picture was not uploaded. Open
     keepclone to see why." The RFC leaves the notification's words to
     the task, as it should; the task has to write this one.
4. What Keep never asks.
   - d and e ask nothing Keep does not: no setting, no choice. The
     notifications permission is one Keep also asks for, for its
     reminders.
   - The Android notification is shown, not hidden, so nothing runs
     behind the person's back. Keep, as far as I know, does not show
     one for its own uploads; that difference is the same as under c.
5. Keep in the same situation.
   - A photo added on a slow link reaches the other device with Keep
     closed. d and e match that on Android and, later, on iOS; c
     matches it on Android only.
   - Whether Keep's upload survives a swipe from the recent apps is
     not measured in the RFC. If it does, d and e differ there; the
     person still loses nothing, because the next open sends the
     picture.
   - The difference from Keep that remains, a silent notification for
     a minute or two, is one the person would take over holding the
     app open.

Verdict: accept, option e. It gets a picture to the other device
without the app held open on both phones, and loses nothing. Under e
the notification's failure text cannot name the reason while the app
is closed, so the task must have it send the person to the app, where
the existing marks say what to do.

### cost (agent) 2026-10-17

On all five options, with the weight on d against e. Facts about
`background_downloader` beyond what the RFC states are marked "as far
as I know" and are for the task to confirm before adding it.

1. Cost to build.
   - a: almost nothing; one sentence on the sync screen.
   - b: a wire change, server storage for partial blobs with expiry,
     and a core change on both directions. Large, and it does not meet
     the Goal on its own.
   - c: one Android hold in the shell, one core rule, two ADR
     revisions. The smallest build that meets the Goal, on Android
     only.
   - d: the core change d and e share (a new port, `handed_out`, a
     file copy per order, the sign-out sweep, foreground uploads moved
     to the port), plus a Kotlin job, a Kotlin service below Android
     14 and, later, a Swift background session, each with its own
     restart and queue code. Each half needs its own device check, and
     maintainer time on a device is the scarcest cost here.
   - e: the shared core change, plus one Dart adapter over the package.
     The Android device check is still needed (the job runs, the
     notification shows, the sign-out leaves no token behind); the
     iOS half later is a configuration and a device check, not new
     code.
   - c against e: c is the cheaper build now, and there is no iOS
     shell yet. But choosing c now and d or e when iOS arrives builds
     twice and later removes c's core rule. e builds once.
2. Cost to carry.
   - c: the next reader holds one Android hold and one core flag.
   - d: the next reader holds three platform halves in two languages
     outside the core, and every Android and iOS change to background
     work (the data-sync cap on Android 15, its possible deprecation,
     new job rules) lands on us.
   - e: the next reader holds the package's model: its tasks, its own
     storage, its notification settings, its retries turned off, and
     WorkManager below Android 14. Platform changes land on the
     package first. A version upgrade has to be read and checked on a
     device.
   - Both d and e: the next reader holds that a picture is a row and,
     for a while, also a file, and that an order lives in up to four
     places (core tables, the file, the shell's queue, and under e
     WorkManager's database below 14) until its answer or a sign-out.
3. Cost of a failure.
   - Leaked data. The order carries the device token. The token reads
     only ciphertext, but it can also `DELETE` the account's blobs, and
     a deleted address stays refused: a leaked token can remove
     pictures for good. Under e the token sits in the package's own
     storage, and the app's manifest sets no backup rule, so Android's
     Auto Backup copies the app's files to the person's cloud backup
     by default, as far as I know including the package's storage (the
     keychain entry ADR-0008 uses does not restore elsewhere). Likely:
     low. Mitigation: cheap, a backup exclusion rule for the package's
     files or no backup at all, plus the sign-out sweep. Revert: a
     token already in a backup stays there until revoked. Under d the
     token can stay in the keychain on Android, so this risk is mostly
     absent; under c it does not arise.
   - A lost picture. None under any option: the sealed bytes stay on
     the phone until the account confirms them.
   - A stuck upload. Under d, a bug in our own restart or queue code;
     it shows only on a device, so it is the likelier failure. Under
     e, the package's queue is used by many apps; the likelier failure
     is a mismatch between its queue and the core's `handed_out`,
     which a host test with a fake port can cover.
   - The package itself. Its upkeep rests on few people, as far as I
     know. If it is abandoned or breaks on a new Android, the port is
     ours, so replacing the adapter with d's hand-written halves is a
     contained change in the shell, not in the core.
4. Cheaper risk or only the cheaper build?
   - e takes the cheaper build and, with one condition, the cheaper
     risk. d's main risk is our own code in three halves, tested only
     on devices; that is likelier than e's main risks, and the port
     caps how much e's dependency can cost to undo.
   - The condition: the token must not leave the phone in a backup.
     Without a backup exclusion for the package's storage (or a shape
     that keeps the token out of it, which the engineering review asks
     for under ADR-0008), e carries a leak d does not.
5. Waiting.
   - One task waits: B167. Under every option its kept call lands as
     built; the answer only decides whether B167 is narrowed (a, b) or
     re-scoped with a new platform task (c, d, e). B204 takes its
     answer about naming pictures from this RFC, and B213 would reuse
     e's package.
   - Nothing has shipped, so a week of waiting costs no user anything.
     It costs the maintainer B167 staying open in the working set.

Verdict: accept, option e. It builds once for both phones, puts
platform churn on a package behind a port we own, and its likeliest
failures are cheaper than d's hand-written halves tested only on
devices. Its one extra risk, the device token in the package's storage
reaching a cloud backup, is cheap to close, and the task must close it.

### engineering (agent) 2026-10-17 (second pass)

On e as rewritten after the first pass today, and f against it. a, b,
c and d stand as the reviews above judge them. No record was re-read
for this pass; the first pass's reading of P001, ADR-0008, ADR-0038
and the wire contract's blob section is relied on. Facts about
`background_downloader` beyond the RFC are marked "as far as I know"
and are for the task to confirm.

The first pass's five points, against e's new text:

```yaml
token outside the keychain:  answered; ADR-0008 revised for one copy,
                             backup exclusion, sign-out clears the
                             package's database through the port
507 among the answers:       answered
package retries off:         answered; the core decides every retry
order handed out at start:   half answered (see 2)
ADR-0038's port list:        answered
```

1. What each option changes or breaks.
   - e: the core's sync crate (picture uploads leave the `Http` port
     for a transfer port, one new transfer state `handed_out`, a file
     copy per order, the start-up reconciliation, the sign-out sweep);
     the mobile shell's sync slice (one adapter over the package, the
     manifest's permission and backup rule). Records: ADR-0021 and
     ADR-0014 §7 revised, ADR-0038's rejected alternative narrowed and
     its port list extended, ADR-0008 revised for the one copy,
     `core/doc/architecture/attachments.md` on the file copy. No wire
     or schema contract on the server changes.
   - f: all of e except the ADR-0008 revision, plus the wire contract
     (a grant endpoint, the PUT accepting a grant), the backend's auth
     and attachment slices (minting, expiry, the check on the PUT,
     probably a stored grant), ADR-0003 and ADR-0014 revised, and in
     the core a grant fetch before each order and one more answer
     (grant expired). f touches four slices on two sides of the wire;
     e touches two on one side.
   - Text gap: the header's `related` list names neither ADR-0008
     (which e revises) nor ADR-0003 (which f revises).
2. Rule in the core.
   - e passes P001 in the RFC's reading: what is owed, its order, every
     retry and the meaning of every answer, 507 included, are the
     core's; the package moves bytes and reports a status.
   - The start-up rule covers one direction only. "One it no longer
     knows is cancelled" handles an order the package holds and the
     core does not. The other direction is the likelier one: a row the
     core marks `handed_out` whose order the package no longer has (a
     swipe from recent apps, which the RFC says kills the transfer;
     the OS dropping it; iOS's 4-hour cap). The obvious default
     follows from e's own text: the core reads it as "no answer" and
     hands it out again under its retry rule, which the
     content-addressed PUT makes harmless. The user review's accept
     rests on that rule ("a swiped-away upload goes up at the next
     open"). I take it as the default; the task must write it down.
   - Text error: e's costs still say "its notification and retry
     behaviour are what it offers"; with the retries off, only the
     notification is the package's.
   - f puts no new rule in a shell either; its grant fetch and the
     expired-grant answer are core rules. Both pass.
3. Where the complexity sits.
   - e: in the core, the transfer pass and one port with five calls
     (hand out, status in, list handed out, cancel, clear all); in the
     shell, one adapter. Stored state still spreads over four places
     (core tables, the file, the package's database, WorkManager's
     below 14), and the sign-out sweep and the start-up reconciliation
     are what hold them together. One dependency, large, owning
     picture HTTP. One name: the core and the port say "order"; the
     package's "task" stays inside the adapter.
   - f ripples: a second credential on the blob PUT beside the bearer
     token (two names for "may upload here"), a server lifetime to
     keep, and a timing coupling between the grant's expiry and the
     package's queue. An order waiting behind others, or deferred by
     WorkManager below 14, can expire before it is sent; a new grant
     needs the app running, so f has to either hand out one order at a
     time or make grants long, which weakens what f buys.
   - Below Android 14, e's "automatic resume across the 9-minute
     cycles" is, as far as I know, the package's resume for downloads,
     which needs the server's range support. A blob PUT cannot resume
     (that is option b), so an upload longer than one cycle would
     restart whole each time. As far as I know the package can instead
     run such a task as a foreground service (its `runInForeground`
     setting), which is c's fallback below 14 and needs the data-sync
     permission. The task has to confirm which and name the
     permission.
4. Tests that would fail if e were built wrong.
   - On the host, under `cargo test` with a fake transfer port: "an
     owed picture is handed out once and marked `handed_out`"; "a 507
     answer shows the full-account mark and hands nothing out until
     room is freed"; "an order the package reports at start and the
     core does not know is cancelled"; "a `handed_out` row the package
     does not report at start is handed out again"; "sign-out asks the
     port to cancel every order and clear its store before the tables
     go"; "no answer from the package is retried by the core, not by
     the package" (the fake records the retry count the order asks
     for, and it must be zero).
   - In Dart, with a fake package behind the adapter: "a status from
     the package reaches the core unchanged"; "the adapter builds every
     task with retries off".
   - On a device only: the job runs after the app is left, the
     notification shows, the backup rule excludes the package's files,
     and after a sign-out no store on the phone holds the token. The
     last two are the checks that catch a wrong ADR-0008 build; no host
     test sees them.
   - f adds backend integration tests (a grant's expiry, a grant used
     twice, a grant for another address), which run on the host with
     Docker, and the same device checks minus the token search.
5. Documentation and the way back.
   - e: the ADR-0008 revision says why the one copy is allowed (the
     token reads only ciphertext, the copy is app-private, excluded
     from backup and cleared at sign-out) and names its one real
     reach: a leaked token can delete the account's blobs. The other
     revisions as the first pass listed. The start-up rule in both
     directions goes in the core's sync architecture page.
   - Going back from e: remove the package and the adapter, return the
     upload to the `Http` port, drop `handed_out` in one migration of
     the transfer table, revert the revisions.
   - Going from e to f later is additive: the order's credential
     changes from the token to a grant in the core and the server; the
     shell's adapter does not change. So f stays open if the copy ever
     has to go, and choosing e now forecloses nothing.

Verdict: accept, option e. e as rewritten keeps every rule in the core
and holds its change in the core's transfer pass and one shell adapter;
f removes a short-lived, backup-excluded copy of the token at the cost
of a wire, server and auth change across four slices, and stays open as
an addition later. The task must write down the start-up rule's other
direction (a `handed_out` row the package no longer holds is handed
out again), confirm how the package keeps an upload alive below
Android 14 without a resume, and the RFC's costs line on retries and
its `related` list (ADR-0008, ADR-0003) are text errors.
