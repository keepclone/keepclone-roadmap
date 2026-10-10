# What does the phone say when its own changes stop reaching the server for good?

# Background

Two stories, both checked in the code at 68bc4230 by U015's preparer
(the task's 30-plan.md has the file and line references).

**The server keeps answering this phone's push with a 429 or a 5xx,
or with a status this build does not read.** (A push refused with 400,
409, 413 or 422 already holds the rows and shows Broken with Report.)
Notes from the laptop still arrive every few seconds, because the pull
works. This
phone's own edits never leave it. What the phone shows, after an hour,
a day and a week alike:

```text
icon      grey crossed-out cloud, a grey badge counting the queued rows
headline  "The last sync failed. Trying again shortly."
also      "Last synced just now"
          "Nothing has come in since just now …"
```

The old client in the same case went amber after a day and red after a
week: "Not synced since 1 day ago. Check the connection and sync
again." It counted from the last sync that completed both ways; this
core counts from the last pull that drained, and the pull runs and
writes its time before the push (`keepclone-sync/src/pass.rs`,
`status.rs`). A picture the server refuses on every pass (a hash that
does not match, a proxy's 403, a blob call ending in 5xx; sent here by
B100 and B114) behaves the same; the old client never counted a
picture's failure at all.

**This phone itself cannot finish a sync** (its storage is full, or
the app's database is damaged; the server is fine). If the fault
strikes before the pull drains, the ladder climbs on time, but the
words are "Check the connection". If it strikes after the drain, or in
a picture transfer, the phone stays grey for good as above. Either way
the only advice is "try again". The old client escalated every local
fault on time, also with "try again".

**A restart forgetting the streak**, the task's third point, was
dropped: the two times the ladder reads are on disk (`last_pull_at`
in the sync cursor, `watching_since` in the device meta). A restart
forgets only the two in-memory flags, and the first pass sets them
again within seconds.

What is at stake in ADR-0032: §2's "The first reuses the staleness
window F001 already argued for: a device that has not pulled in a day
is showing stale notes", and the claim that the week "is what makes a
retryable state eventually as loud as an unretryable one". For the
record push that claim is false today. Option a also changes the
blocked row of "What the user sees".

Google Keep, from memory and not checked on a device for this task:
no sync state in the list and nothing that grows louder; Android's
own "Sync is currently experiencing problems" and its own low-storage
warning. It does not decide between the options.

# Discussion

The criterion that decides it: after a week of the server refusing
this phone's changes, does the person see red, and is the sentence
they read true about which way is stuck? Option c fails the first
half, b the second, a passes both.

- Option a adds one fact to the status, when a sync last ended with
  nothing left to send, and that fact has to live on disk so a restart
  keeps it. The core also says whether changes are still waiting, so
  the sentence about them is shown only when it is true; after a
  local fault that follows a push that worked, the second sentence
  shows instead. It is a
  core message change and a binding regeneration, so the follow-up
  task is a core task with a shell half.
- **A full phone is named.** SQLite reports a full disk with its own
  error code, apart from a damaged database, so the core can read the
  storage error and say "This phone is out of storage. Free some space
  on it." It is the one local fault the person can fix, and "report
  it" would send them to someone who cannot. It adds a remedy to
  ADR-0032 §1. A damaged database keeps the report sentence.
- **"Report it" shows only where the person cannot fix the cause.**
  Offline and a slow link never reach it: no answer in time and an
  answer cut off both end a pass as unreachable (`keepclone-sync`'s
  `http.rs`), which the screen calls offline. A full account, an app
  too old and a signed-out device each keep their own sentence. What
  is left is the server failing, limiting requests or answering what
  this build does not read, and a damaged database. Not all of these
  are bugs (a server down for a week is not), so the words say whom
  to tell, not that something is broken. On a self-hosted server that
  may be the person themselves. A report without details is of no
  use to whoever receives it, so the details come from a log on the
  phone (F154).
- **"Last synced" is split while sync fails.** A person reads "sync"
  as both directions, so "Last synced just now" beside "Changes made
  here have not reached the server since 1 week ago" contradicts the
  headline; and "Last synced 1 week ago" alone reads as if nothing was
  tried for a week. A failing phone shows "Last successful sync …"
  and "Last tried …". A healthy one shows "Last synced …" alone, and
  drops "Nothing is waiting to go out", which repeats "Everything is
  synced".
- The reviews below read an earlier option a: "Last synced" as the
  last pull, "Sync again; if this goes on, report it" in both
  sentences, no full-phone sentence, and the inbound line kept beside
  a headline that says the same. Their conditions still hold for the
  current a.
- Noticed by the preparer, outside the options: the line "Nothing has
  come in since …" shows whenever sync is not healthy, even while
  pulls work (`mobile/lib/sync/sync_words.dart`); and if reading the
  status fails for good, the shell keeps its last answer on screen,
  possibly "Everything is synced" (`sync_presence.dart`). The first
  goes with option a's follow-up; the second would be its own small
  shell task.

# Reviews

### user (agent) 2026-10-09

1. Under **a**, after a day of the server refusing this phone's
   changes the icon goes amber, after a week red, and the sync screen
   says "Changes made here have not reached the server since 1 day
   ago. Sync again; if this goes on, report it." "Last synced" stays
   the last pull, so it reads "just now" while the laptop's notes keep
   arriving, which is true. Under **b** the colours are the same, but
   the person reads "Not synced since 1 day ago. Check the
   connection", on a connection that works, and "Last synced 1 day
   ago" while new notes from the laptop appear. Under **c** nothing
   changes: grey "The last sync failed. Trying again shortly." for
   good. Offline looks the same under all three.
2. No option deletes or reverts anything; the edits stay on this
   phone under all three. What differs is whether the person learns
   that they are only there. Under **c** they never learn it, so a
   lost or reset phone loses every edit since the refusals began. Under
   **b** they learn something is wrong but may spend it checking the
   network, and "Nothing has come in since 1 day ago" may make them
   think the second device's notes are missing when they are not.
   Under **a** they learn the right thing in time to keep the phone or
   copy the notes out. A picture refused on every pass is covered by
   **a** and not by **b** as written, and by neither client today.
3. Yes, for the case the RFC is about: under **a** the colour says how
   long, and the sentence says which way is stuck and what to do (sync
   again, then report). Two gaps for the follow-up's wording, not for
   the choice: the sentence is false when this phone's own fault comes
   after a push that worked (compaction or the log flush failing,
   steps 12-13 of `pass.rs`) or when nothing is owed at all; the words
   should then follow `has_undelivered_work`. And "report it" names no
   place, which on a self-hosted server can mean the person themselves.
4. **a** asks nothing Keep would not: no setting, no choice, one
   sentence. "Report it" asks the person to know who runs the server,
   which Keep never asks; that is the price of self-hosting, and the
   quarantine's sentences already ask it. **c** hides a lasting failure
   that Keep would surface, if only as Android's "Sync is currently
   experiencing problems". **b** shows it but blames the wrong thing.
5. From memory (the RFC says so too): Keep shows no sync state in the
   list and nothing that grows louder; Android's account screen says
   "Sync is currently experiencing problems". **a** is louder than
   Keep, as ADR-0032 r3 already chose. The person would want the
   difference: Keep's server does not refuse one phone for a week; a
   self-hosted one can, and a week of silence over edits held on one
   phone is what costs them notes.

Verdict: accept **a**.

### engineering (agent) 2026-10-09

1. **a**: the core/application slice (`status.rs` for the ladder's
   clock, `sync.rs` where the record and transfer endings are recorded,
   `messages.rs` for one new fact on `Status`), the generated Flutter
   bindings, and the shell's sync slice (`sync_words.dart`, its tests
   and `status_fixture.dart`). Records: ADR-0032's §2 staleness
   sentence and its "What the user sees" blocked row, a dated revision;
   `application-api.md`'s status facts; `mobile/doc/architecture/sync.md`.
   No wire contract and no server schema move. The instant lives on
   disk; in device meta beside `watching_since` it needs no storage
   migration. **b**: the same core files without a new message field,
   but `last_synced_at` changes meaning, so `application-api.md`'s
   "Last synced" paragraph and §6's inbound answer change. **c**: one
   "Cost accepted" bullet in ADR-0032 and a §2 sentence that has to
   say it does not hold.
2. Yes, if the follow-up keeps the deciding in the core. The core
   should state which way is stuck as a fact (or a loudness reason),
   and the shell only map it to words. If the shell instead compares
   the new instant with `last_synced_at` itself to choose the
   sentence, that is a rule in the shell, and the web shell would
   repeat it. The loudness already stays in `loudness_of`.
3. Mostly held in one slice: the instant is set where `sync.rs`
   already records each ending, and read only in `status.rs`. It
   crosses to the shell as one field. No dependency and no large file
   are added. One naming risk: the RFC calls the instant both "the
   last sync that worked both ways" and "when changes last went out".
   These differ when nothing is owed or when a fault comes after a
   push that worked. The follow-up should pick one name, set it on a
   completed record pass (the exit flush included) and a transfer that
   completes with nothing rejected, and not let it read as a second
   "last synced".
4. A core test on the host, in `tests/application_sync.rs` beside
   `a_failed_attempt_is_calm_until_a_day_then_warns_then_alarms`:
   pulls answered, pushes answered with a 500 (the fake server's
   `answer_pushes_with`), the clock moved a day and a week, expecting
   Warn then Alarm. A second one with a picture refused on every pass,
   and one where the push recovers and the loudness falls back to Calm.
   Shell sentences are covered by `sync_words_test.dart` on the host.
   No device is needed.
5. ADR-0032 gets a revision saying why the ladder counts from the
   last sync that worked both ways (a pull that drains says nothing
   about the push after it), and the blocked row gains the new
   sentence. `application-api.md` names the new fact and why it is on
   disk. A trap on `status.rs` is worth writing: "the pull runs before
   the push, so the pull's time cannot measure an outbound failure".
   To go back: drop one status field and one device-meta key and
   revert the revision; nothing on the wire or the server to undo.

Verdict: accept **a**.
