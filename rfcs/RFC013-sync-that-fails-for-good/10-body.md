# What does the phone say when its own changes stop reaching the server for good?

# Background

Two stories, both checked in the code at 68bc4230 by U015's preparer
(the task's 30-plan.md has the file and line references).

**The server keeps refusing this phone's changes.** Notes from the
laptop still arrive every few seconds, because the pull works. This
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

- Option a adds one fact to the status, when changes last went out,
  and that fact has to live on disk so a restart keeps it. It is a
  core message change and a binding regeneration, so the follow-up
  task is a core task with a shell half.
- A variant of a the preparer weighed and set aside: name this phone
  as the cause when the fault is local ("Sync is failing on this
  phone, not on the server. Free some storage, or report it.", Broken
  with Report after a week). It points at a fix the person can do, but
  the core cannot tell a full phone from a damaged database without
  reading the storage error, so the advice can be wrong, and it
  changes ADR-0032 §1's definition of `broken` as well. Option a says
  only what the core knows: the failure lasts; it does not say why.
- Under a, "report it" names no place. Whether the sync screen should
  point to one is a smaller question for the follow-up task, not this
  RFC.
- Noticed by the preparer, outside the options: the line "Nothing has
  come in since …" shows whenever sync is not healthy, even while
  pulls work (`mobile/lib/sync/sync_words.dart`); and if reading the
  status fails for good, the shell keeps its last answer on screen,
  possibly "Everything is synced" (`sync_presence.dart`). The first
  goes with option a's follow-up; the second would be its own small
  shell task.

# Reviews
