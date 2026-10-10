# Make a sync that keeps failing turn amber after a day and red after a week, and say what is at risk

# Abstract

When the server keeps refusing this phone's changes while notes from
other devices still arrive, the sync icon stays grey for good over "The
last sync failed. Trying again shortly.", so edits sit on one phone
unnoticed and losing the phone loses them; the old client went amber
after a day and red after a week. The maintainer chose `RFC013` option
a: count the ladder from the last successful sync, say in the headline
what is at risk, and name a full phone with its own fix. This task
builds that in the core and the shell, with the `ADR-0032` revision.

# Context

From `B091`'s preparation (the lead's note of 2026-09-23), not filed
then because each point is ADR-0032's territory:

1. A pass the server refuses forever at its push never escalates past
   `Blocked`.
2. A local fault that persists (the device's own storage, for example)
   only ever says "try again"; saying `Broken` or offering `Report`
   would be an ADR-0032 change.
3. A restart forgets a failing streak. The old client did the same.

Checked at `68bc4230`, after `B091` (`30-plan.md`, Analysis):

1. Confirmed, and it never leaves calm: the windows count from the last
   pull that drained, and the pull runs before the push. The old client
   counted from the last completed sync, so it escalated: a v2 defect.
   A picture the server refuses on every pass (`B100`, `B114`) reads
   the same; the old client said nothing about it.
2. Confirmed: a fault on this device is "try again" whatever it is. It
   escalates on time only if it strikes before the pull drains. The old
   client escalated every one, also with "try again".
3. Dropped: both clocks the ladder reads are on disk. A restart forgets
   only the two flags, until the first pass ends. The old client kept
   its last sync on disk too.

`B135` is one concrete trigger: a push naming more than 65,535 items
fails on the server every time, so the first sync after a Keep import
would sit grey for good.

Decided: points 1 and 2 went to the maintainer as `RFC013`, which
chose option a on 2026-10-10, as rewritten before acceptance. The
RFC's `00-meta.yml` (`roady rfc path RFC013`) holds the option's full
text and the answer; in short:

```yaml
the clock:   one new instant, the last successful sync: when a sync
             last ended with nothing left to send, kept on disk. Amber
             after a day, red after a week, counted from it.
who decides: the core says which headline applies; the shell only
             shows it. The instant has one name.
headlines (online, failing):
  changes waiting on this phone:
    "Changes made here have not reached the server since 1 day ago.
    If this goes on, report it to whoever runs your server."
  nothing waiting, nothing coming in:
    "Nothing has come in from the server since 1 day ago. If this
    goes on, report it to whoever runs your server."
  nothing waiting, a fault on this phone after a push that worked:
    "Sync has not finished on this phone since 1 day ago. If this
    goes on, report it to whoever runs your server."
  this phone out of storage (SQLite's full-disk error, told apart
  from a damaged database), from the first pass that meets it,
  coloured by the ladder:
    "This phone is out of storage. Free some space on it."
  offline and a slow link: today's "Not synced since … Check the
    connection and sync again."
report it:   only where the person cannot fix the cause: the server
             failing (5xx), limiting requests (429) or answering what
             this build does not read, and a damaged database. Its
             details come from the log F154 adds.
pictures:    a picture refused on every pass counts as a change made
             here that has not gone out.
below the headline:
  healthy:   "Last synced …" alone; "Nothing is waiting to go out" is
             no longer said.
  failing:   "Last successful sync …" and "Last tried …" (the start of
             the last pass, in memory). The line on what has not come
             in shows only when the download failed and the headline
             does not already say so.
```

`F154` (a log on the phone, readable and shareable from Settings) is
named, not depended on: the "report it" sentence names no log and is
true without one. Until F154 lands, a report has no details to attach.

# Goal

A sync that keeps failing gets louder on time, whichever step fails,
and the sentence the person reads is true about what is at risk and
where. The rule lives in the core; the shell shows it.

# Acceptance Criteria

- With pulls working and every push answered 5xx, 429 or a status this
  build does not read, the status is calm before a day, warn after a
  day and alarm after a week, and the headline is the "changes made
  here" sentence with "report it". A push that then works brings it
  back to calm.
- A picture refused on every pass, with the record passes completing,
  climbs the same ladder with the same headline.
- With nothing owed, a failing pull gives the "nothing has come in"
  sentence and a fault on this phone after a push that worked gives the
  "sync has not finished on this phone" sentence, each past the first
  window.
- A sync pass that meets SQLite's full-disk error says "This phone is
  out of storage. Free some space on it." from that pass on, coloured
  by the ladder; any other fault on this phone gets a sentence with
  "report it".
- Offline and a slow link keep "Not synced since … Check the connection
  and sync again." and never say "report it".
- The last successful sync survives a restart of the core.
- The core's status names which headline applies; the shell maps that
  to words and derives no headline of its own.
- The sync screen shows "Last synced …" alone on a healthy phone, never
  "Nothing is waiting to go out", and "Last successful sync …" and
  "Last tried …" on a failing one; the inbound line shows only when the
  download failed and the headline is not the inbound sentence.
- ADR-0032 carries a dated revision for §1, §2's staleness sentence and
  the blocked row of "What the user sees"; `application-api.md` and
  `mobile/doc/architecture/sync.md` say what the code does.

# Evidence

- `RFC013`: the question, three options, the reviews and the answer
- The lead's note of 2026-09-23, "findings (B091 prep, ADR-0032
  territory, not filed)"
- `ADR-0032`; `core/crates/keepclone-core/src/application/status.rs`
- `30-plan.md`, Analysis: the code paths and the old client, read at
  `68bc4230`
