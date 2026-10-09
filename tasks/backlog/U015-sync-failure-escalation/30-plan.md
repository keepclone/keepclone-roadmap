# Plan — U015: how far a sync failure that never ends is escalated

Read at main `68bc4230`; `B091` is in it (`fcec6217`). A decision task:
its output is an RFC the lead writes from this plan, and a follow-up task
per decision that changes anything. No code plan below.

## Open to veto

```yaml
V1 point 3 dropped: the two clocks the ladder reads are on disk
  (last_pull_at in the sync cursor, watching_since in device meta), so a
  restart does not reset a day or a week. Only the two flags are in
  memory, and the first pass after start sets them again within seconds.
  No question goes to the maintainer for point 3.
V2 one cause under points 1 and 2: the ladder counts from the last pull
  that drained, and every step after the pull can fail for good while the
  pull keeps that clock fresh. The RFC asks points 1 and 2 as two
  questions over that one cause; point 2's options assume point 1's.
V3 point 1 is a v2 defect for the record push (the old client went amber
  after a day and red after a week) and new work for a picture refused on
  every pass (the old client never counted a picture's failure at all).
  The milestone stays v2.1.
V4 a picture refused on every pass is in point 1's scope: B100 and B114
  sent it here (a hash that does not match, a proxy's 403, blob calls
  ending in 5xx). Default: it rides the same clock as the record push.
V5 Google Keep is described from memory, not checked on a device for
  this task. The RFC says so and does not let it decide.
V6 the description said "the old client also forgot the streak on
  restart". It kept its last completed sync on disk; it forgot only the
  two flags, and on a device that had never synced, when its 24 hours
  began. Corrected in 10-description.md.
```

## Analysis

### The cause behind points 1 and 2

```text
SD  one record pass; the server answers the pull and refuses the push
shell          core (status.rs, sync.rs)     engine (pass.rs)         server
  |-- pass ------->|--------------------------->| 4 pull pages -------->| 200
  |                |                            |   drained: finish_pull |
  |                |                            |   last_pull_at = now   |
  |                |                            |   (on disk)            |
  |                |                            | 8 seal, 9 gate         |
  |                |                            | 10 push -------------->| 500 / 418
  |                |<-- Ok(ServerUnavailable) or Err -------------------|
  |                | last_ending = failed (in memory)
  |<-- status: health Blocked (failed); is_stale false, the pull is
  |    5 s old; so loudness Calm, at every hour of every day
```

```yaml
the ladder's clock:
  core/crates/keepclone-core/src/application/status.rs:57-60:
    since = last_pull_at, else watching_since; is_stale past 24 h,
    is_stuck past 7 days
  status.rs:295-315 loudness_of: Blocked is Calm unless stale or stuck
  status.rs:67-72: Blocked when last_attempt_failed || is_offline || is_stale
the pull drains before anything that can be refused after it:
  core/crates/keepclone-sync/src/pass.rs:1-31   the step order: pull is 4,
    the push 10; fetch, account records, seal, gate, compact come between
  pass.rs:589-593, 733-743   a drained pull stamps last_pull_at, on disk
what a refused push ends in:
  core/crates/keepclone-sync/src/http.rs:154-160   429/5xx ->
    ServerUnavailable; 400/409/413/422 -> rows held (Broken, Report);
    any other status -> Err(UnexpectedStatus)
  core/crates/keepclone-core/src/application/sync.rs:95-106, 207-219
    (B091): both endings read as a failed attempt; a server answer
    clears offline, a fault on this device keeps the previous one
  status.rs:399-401, 362-386: remedy falls through to SyncNow
the flags are in memory:
  sync.rs:30-78 SyncState, built empty at application.rs:160
the shell:
  mobile/lib/sync/sync_words.dart:364-370   blocked headline
  sync_words.dart:382-390                   stale headline
  sync_words.dart:61-66, 87-93, 113-123     last synced, outbound, inbound
  mobile/lib/sync/widgets/sync_status_action.dart:85-89, 115-123, 140-157
    glyph, colour from loudness, grey badge
  mobile/lib/sync/sync_screen.dart:155-182  the screen's summary
```

### Point 1 — a pass the server refuses forever at its push

**Confirmed**, and worse than filed: it never leaves Calm, not only
never leaves Blocked. The pull before the push keeps `last_pull_at`
five seconds old (`pass.rs:589-593`), so neither window is ever crossed
(`status.rs:57-60, 311-313`).

The same holds for every step after the pull, and for the transfer: a
picture the server refuses on every pass (`transfer.rs:824-831`, B100)
fails the transfer slot (`sync.rs:129-140`) while the record pass
completes and pulls.

A real case: `B135`. A push naming more than 65,535 items fails on the
server every time, so the first push after a Keep import would sit here.

What the phone shows, record push refused by a 5xx or a status this
build does not read, pulls working:

| After | Glyph and colour | Badge | Tooltip and headline | Sync screen |
| --- | --- | --- | --- | --- |
| 1 hour | crossed-out cloud, grey | grey, the number of queued rows | The last sync failed. Trying again shortly. | Last synced just now · *N* changes made here have not reached the server yet. · Nothing has come in since just now, so this device may not be showing the latest. · Next sync in *n*s · Sync now |
| 1 day | the same | the same | the same | the same |
| 1 week | the same | the same | the same | the same |

No banner over the notes list. The screen contradicts itself: "failed"
over "Last synced just now", and "Nothing has come in" while pulls
arrive every five seconds (`sync_words.dart:113-123` reads health, not
the pull's age).

A picture refused on every pass reads the same, with a dot or a number
on the badge, and the note listed under *Pictures waiting to go out* as
"Not uploaded yet."

**The old client** counted from the last *completed* flush, saved only
on `SyncCompleted`
(`frontend/lib/sync/domain/sync_status_tracker.dart:201-225`,
`sync_status.dart:173-176`). A 5xx was `temporary` and an unread status
a `defect`, both `SyncFailed` (`sync_failure.dart`,
`sync_scheduler.dart:382-389`), so nothing completed and the windows
ran:

| After | Glyph and colour | Badge | Tooltip and headline |
| --- | --- | --- | --- |
| 1 hour | crossed-out cloud, grey | pending count, Material's default (red) badge | The last sync failed. Trying again shortly. |
| 1 day | crossed-out cloud, amber | the same | Not synced since 1 day ago. Check the connection and sync again. |
| 1 week | crossed-out cloud, red | the same | Not synced since 7 days ago. Check the connection and sync again. |

Its screen said "Last synced 1 day ago" and "Nothing has come in since 1
day ago", the second false while pulls worked
(`frontend/lib/sync/presentation/sync_status_text.dart:40-98, 193-209`).
For a picture refused for good it said nothing: its tracker read no
transfer failure, and a completed flush kept the clock fresh.

**ADR-0032.** §2 promises that the 7-day window "is what makes a
retryable state eventually as loud as an unretryable one"; the code
breaks that here. The sentence a change edits is §2's "The first
reuses the staleness window F001 already argued for: a device that has
not pulled in a day is showing stale notes." It names the pull.
`r3` ("escalates on time alone") is a preference owned by the
maintainer, so any change is theirs (`doc/adr/00-RULES.md`, "What an
agent may change"). `core/doc/architecture/application-api.md`, "'Last
synced' is the last pull that drained", gives the inbound reason for
the clock and none for the ladder.

### Point 2 — a lasting fault on this device only ever says "try again"

**Confirmed.** A fault on this device (storage full, a damaged
database, bytes that do not hash to their address) ends the pass in an
`Err`, recorded as a failed attempt with offline unchanged
(`sync.rs:207-219`). No rung of the remedy ladder reads it, so the
remedy is `SyncNow` (`status.rs:385`). No sentence names this device;
`Report` is never offered.

How loud it gets depends on which step fails:

```yaml
before the pull drains (the page's own write, the quarantine retry,
  the record deletes): the clock stops, so it escalates on time —
  but with words that blame the connection
after the pull drains (fetch, seal, gate, push bookkeeping, compaction),
  or in the transfer (a picture's bytes unreadable or unwritable):
  calm for good, as point 1
the status read itself fails: the shell keeps the last status it had,
  whatever it said (mobile/lib/sync/sync_presence.dart:83-93);
  the old client did the same (sync_status_tracker.dart:232-243)
```

| After | Before the drain | After the drain, or in the transfer |
| --- | --- | --- |
| 1 hour | crossed-out cloud, grey · The last sync failed. Trying again shortly. | the same |
| 1 day | amber · Not synced since 1 day ago. Check the connection and sync again. | grey · The last sync failed. Trying again shortly. |
| 1 week | red · Not synced since 7 days ago. Check the connection and sync again. | grey · the same |

The badge stands while anything is owed; the screen has Sync now and
nothing else.

**The old client** classed every local fault as a `defect`, so
`SyncFailed`: amber after a day and red after a week whichever step
failed, always with "Check the connection and sync again", remedy
`syncNow` (`sync_status.dart:545-582`). It escalated the colour where
this core does not (after the drain), and said "try again" just the
same. So the colour is a v2 defect with point 1's cause; the words are
new work.

**ADR-0032.** Fixing the colour edits nothing beyond point 1's
sentence. Saying `Broken`, or offering `Report`, edits §1 ("`broken`
is a record set aside, or a build below the API floor", and "The cut
between blocked and broken is the one `SyncRemedy` already drew…") and
§2's ladder, which has no row for a lasting fault on this device.

### Point 3 — a restart forgets a failing streak

**Dropped.** The ladder counts no streak. It counts from `last_pull_at`,
in the sync cursor on disk (`keepclone-sync/src/store.rs:859-901`,
written at `pass.rs:733-743`), or from `watching_since`, in device meta
on disk (`status.rs:174-191`). Both survive a restart.

What a restart forgets is `last_ending` and `last_transfer_ending`
(`sync.rs:44-49`, built empty at `application.rs:160`). The first pass
is due at once (`sync.rs:266-269`), so health reads `Healthy` only while
that pass runs: about a second when the server answers, up to the call's
timeout when it does not. Past 24 hours the stale clock keeps it
`Blocked` throughout. With rows queued, that window says "*N* changes
waiting to be sent" under the up arrow, which is true.

**The old client** kept its last completed sync on disk
(`frontend/lib/sync/data/sync_repository.dart:269-286`), and kept
`_failed`, `_offline` and `_watchingSince` in memory
(`sync_status_tracker.dart:62, 117-122`). So a device that had never
synced started its 24 hours again at every launch; this core does not.

**ADR-0032.** No edit. One constraint carries into point 1: any new
instant the ladder reads lives on disk beside `last_pull_at`.

### Google Keep

From memory, not checked on a device for this task. Keep on Android
shows no sync state in the notes list and no warning that grows with
time; a pull down on the list syncs. When sync fails for good, a person
finds out because a note is missing on another device. Android's own
account screen shows a generic "Sync is currently experiencing
problems" for an app in error, the same on day one as on day thirty.
Android also warns on its own when the phone's storage runs low.

So Keep sets no bar above saying nothing. ADR-0032 `r3` already chose
to be louder than Keep, and Keep does not decide between the options
below. The storage warning Android gives is a reason the app need not
diagnose a full phone itself (point 2).

## Implementation Strategy

No code. The lead writes one RFC from this section; the maintainer
decides per point; a follow-up task carries each decision that changes
anything, with the ADR-0032 revision in it.

### Point 1 — what the person sees when the server keeps refusing this phone's changes

The story: pulls work, so notes from the laptop arrive. This phone's
own edits never leave it. Today the icon stays grey for good, and if
the phone is lost, every edit since is gone.

```yaml
1A Count from the last sync that worked both ways (the old client's rule):
  sees: amber after a day, red after a week, with today's words:
    "Not synced since 1 day ago. Check the connection and sync again."
    "Last synced" moves to the same instant.
  gains: v2 parity; §2's promise holds; no new sentence
  costs: tells the person to check a connection that works; "Nothing
    has come in since 1 day ago" is false while pulls arrive; one
    instant stored on disk, last_synced_at changes meaning; ADR-0032 §2
    sentence, and the application-api.md "Last synced" paragraph
1B Same clock, and say which way is stuck:
  sees: amber after a day, red after a week. Online:
    "Changes made here have not reached the server since 1 day ago.
    Sync again; if this goes on, report it."
    Offline keeps "Not synced since … Check the connection and sync
    again." The inbound line shows only when the pull itself is old.
  gains: every sentence true; the person learns that what is at risk is
    on this phone, and can keep the phone, copy the notes out, or tell
    whoever runs the server
  costs: a new fact on the status (when changes last went out): a
    message change and a binding regeneration; new words; ADR-0032 §2
    sentence and the "What the user sees" blocked row
1C Leave as is:
  sees: grey "The last sync failed. Trying again shortly." for good
  gains: nothing to build
  costs: edits can sit on one phone for good under a calm icon; a
    regression from v2; §2's promise is false for this case and needs a
    "Cost accepted" bullet saying so
recommendation: 1B
criterion: after a week the person sees red and reads a sentence that
  is true about which way is stuck. 1C fails the first half, 1A the
  second.
```

A picture refused on every pass rides the same clock (V4): it is a
change made here that has not gone out, and 1B's sentence already says
that.

### Point 2 — what the person sees when this phone itself cannot finish a sync

The story: the phone's storage is full, or the app's database is
damaged. The server is fine. Today the icon goes amber with "check the
connection", or stays grey for good, depending on which step fails.

```yaml
2A Ride point 1's clock and words (assumes 1A or 1B):
  sees: amber after a day, red after a week, whichever step fails;
    1B's sentence, which blames neither the server nor the connection
  gains: no new fact; the colour is right in every case; true without
    naming a cause; Android already warns about a full phone
  costs: the person is not told the cause is this phone; "report it"
    names no place to report to
2B Name this phone:
  sees: after a day, "Sync is failing on this phone, not on the server.
    Free some storage, or report it."; Broken with Report after a week
  gains: points at the one cause the person can fix themselves
  costs: a second new fact (the failure arose here); the core cannot
    tell a full phone from a damaged database without reading the
    storage error, so "free some storage" can be wrong; ADR-0032 §1 and
    the §2 ladder change; r3 is the maintainer's
2C Leave as is:
  sees: as the table under point 2 in Analysis
  gains: nothing to build
  costs: grey for good when the fault is after the pull; "check the
    connection" when it is before
recommendation: 2A
criterion: say only what the core knows. It knows the failure lasts; it
  does not know why.
```

### Point 3

Dropped; nothing to decide. 1A and 1B keep their new instant on disk.

## Files to Modify

None in this task, in this repository or the store, beyond this task's
own files. A follow-up from 1A or 1B would touch, at least:

```yaml
core/crates/keepclone-core/src/application/status.rs:  the ladder's clock
core/crates/keepclone-core/src/application/sync.rs:    when the instant
  is set and cleared, beside the endings B091 and B100 record
core/crates/keepclone-core/src/application/messages.rs: 1B's new fact
mobile/lib/sync/sync_words.dart:                        1B's sentence,
  the inbound line
doc/adr/0032-what-the-app-says-about-sync.md:           a dated revision
core/doc/architecture/application-api.md:               the status facts
mobile/doc/architecture/sync.md:                        the sentences
```

## Task Checklist

1. The lead writes the RFC from Implementation Strategy: points 1 and 2
   as two questions, point 3 as dropped with its one line.
2. The maintainer decides 1 and 2.
3. Each decision recorded in `10-description.md` Context as `Decided: …`.
4. For 1A or 1B (and 2A or 2B): one follow-up task in v2.1, carrying
   the ADR-0032 revision and the words chosen. For 1C: the "Cost
   accepted" bullet on ADR-0032, in this task.
5. Close U015.

## Boundaries

```yaml
- no source change in this task; the follow-up carries the code
- the windows stay 24 hours and 7 days: nobody asked to move them, and
  r3 is the maintainer's
- the Unreachable path is untouched: a device that cannot reach the
  server already escalates by the pull's age, and must go on doing so
- "Last synced" keeps meaning the last drained pull unless 1A is chosen;
  it answers ADR-0032 §6's inbound question
- a picture too large, an owed picture and a full account stay off
  health, as ADR-0032's revisions decided; only a refused picture rides
  the new clock (V4)
- no new remedy or report flow comes in with 1B or 2A: "report it" is
  words, as the quarantine's reasons already say it
```

## Definition of done

```yaml
product checks: none in this task. The follow-up runs the core gate
  (cd core: fmt, clippy, test) and, for 1B, the Flutter analyze and test
  (doc/toolbox.md)
assumptions about the tree (the executor of the follow-up checks them):
  - is_stale and is_stuck are read in status.rs alone, from last_pull_at
    or watching_since
  - nothing stores when a record pass last completed; the cursor's
    last_pull_at is the only sync instant on disk
  - the shell derives no loudness; every surface reads Status.loudness
  - B091's Ending and B100's transfer slot are the only writers of
    last_attempt_failed
```

## Risks

```yaml
- a server refusing a push for a day, then accepting, turns amber for a
  moment under 1A or 1B; that is the promise working, not a fault
- the new instant must clear on the right evidence, or the icon stays
  red after sync works: a completed record pass, and a transfer that
  completes with nothing rejected (the rules B091 and B100 set)
- an exit flush that pushes without pulling (pass.rs:340-342) also
  completes or fails; it must move the instant the same way, or a quick
  close-and-reopen hides a failure
- the frozen status after a failed status read (point 2, third case) is
  not fixed by any option here; if the maintainer wants it, it is a
  shell task of its own
```
