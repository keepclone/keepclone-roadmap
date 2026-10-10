# Measure whether a picture's download makes a keystroke's save late

# Abstract

When a picture arrives from another device, the core stores its bytes
in one database step, and a keystroke typed meanwhile is saved only
after that step ends. A step that writes more than 4 MiB also pays
SQLite's automatic checkpoint (copying its write log into the
database) inside it: about 3 to 9 ms per MiB by one probe by hand on a
laptop, so about 50 to 90 ms for one picture at the 10 MiB cap, over
the 50 ms a keystroke's save may wait; that was seen when sync copies a
note, and is unmeasured for downloads, which happen far more often
(every picture another device adds). This task measures the download
step and decides: raise SQLite's threshold, empty the log between
steps, or accept the cost.

# Context

## Where this comes from

T055 measured what sync's database work makes a keystroke wait for, set
the bar at 50 ms (its plan, row 5: half the 100 ms at which an answer
stops reading as immediate), and found this on the way: `50-result.md`,
Follow-up 2, and `40-log.md`, "Decision per piece", last item.

## What a keystroke waits for

The phone's core is one thread with one inbox
(`core/bindings/flutter/src/actor.rs`). Sync and picture transfer are
series of steps, each one database transaction, with the network
between them (ADR-0038, "One writer, and what it serialises"). A
keystroke that arrives while a step runs is saved after that step
returns. The character is drawn at once either way; what comes late is
the save and any automatic change such as "* " turning into "• ".

## What is known

The database writes to a log first (SQLite's write-ahead log, "WAL")
and copies the log into the database file at a checkpoint. The core
empties the log itself at the end of every record pass (`pass.rs:402`
`empty_the_log`, the only caller; ADR-0016 sets that cadence). SQLite
also copies it on its own, in the commit that takes the log past 1,000
pages (4 MiB), and whichever step made that commit pays for the copy
(`core/doc/architecture/storage.md`, "Pictures make the emptying grow,
up to SQLite's own threshold").

What that copy costs comes only from a probe by hand in T055
(`wal_autocheckpoint = 0` added to `Storage::open`, never committed),
on the step that applies a note's copy with pictures. Two runs disagree
by about half:

```yaml
per MiB copied:                     3 to 9 ms
one picture at the cap, in a step:  about 50 to 90 ms
no toolbox row re-runs it:          yes, none does
```

## What is not known

A downloaded picture is stored in one transaction in the step that
takes the server's answer (`transfer.rs:930`, `downloaded` ->
`blobs::store_downloaded`). Nothing has timed that step. Unchecked
inference from the code: the transfer pass does not empty the log, so
pictures downloaded in a row add up in it, and a run of ordinary 3 MiB
photos (a new phone fetching an account's pictures) may pay SQLite's
copy every second picture, not only for pictures at the cap.

## What each option costs, as far as the docs say

```yaml
raise the threshold:
  the log grows larger before SQLite copies it; the end of a record
  pass then copies more, which a keystroke meeting that step pays
  (storage.md: 12 to 36 ms for 4 MiB by the probe's rate)
empty the log between steps:
  storage.md: a step of its own only reorders the inbox; the keystroke
  that meets it still waits. It bounds how much one copy holds, and one
  picture at the cap is still 30 to 90 ms by the probe's rate
accept:
  record the figures and the reason in storage.md, as T055 did for the
  end of a pass
```

Raising the threshold or changing when the log is emptied changes the
window a power cut may take, which ADR-0016 states ("one sync pass, or
a thousand pages, whichever comes first").

## Affected tasks

- B228 (backlog): the same automatic copy is part of what a note's copy
  with pictures costs on a file; a change here moves its figures.

## Where it should go

Placed in no milestone. v2.1 takes a task found while working it only
if it loses data or blocks a task already there; this does neither:
the keystroke is saved, late. Proposed for v4, which finishes "the
surfaces that make the app pleasant to live in": a download is common,
and typing while a new phone fetches its pictures is the case. v4 also
takes code health (E07) after v2.1.

# Open questions

1. How long does the download step hold a keystroke, for one 3 MiB
   photo, one picture at the cap and several photos in one transfer
   pass, on a file and in memory?
2. Does a run of 3 MiB photos cross SQLite's threshold every few
   pictures, as the inference above says?
3. Which option, on those figures? A change to the threshold or to
   when the log is emptied edits ADR-0016's window, so it is the
   maintainer's choice.

# Goal

What storing a downloaded picture adds to a keystroke's save is
measured by a row anyone can re-run, and is either kept under 50 ms or
accepted on its figures.

# Acceptance Criteria

- A measurement, re-run by a row in `doc/toolbox.md`, gives the growth
  of the step that stores a downloaded picture for one 3 MiB photo, one
  picture at the cap and at least four 3 MiB photos in one transfer
  pass, on a file and in memory, release, on the host.
- The share of SQLite's automatic checkpoint is measured by that row,
  not a probe by hand, and `storage.md` and `attachments.md` give the
  row's figure where they now give the probe's.
- A case under 50 ms is recorded in `storage.md` with its reason; a
  case at or over 50 ms is brought under, or goes back to the
  maintainer with its figures and the options above.
- If the threshold or the emptying changes, ADR-0016 says the new
  window, edited as `doc/adr/00-RULES.md` says.

# Evidence

- T055 `50-result.md`, Follow-up 2; `40-log.md`, "Figures" (the
  executor's probe) and "Review round 1", "My own probe"
- `core/doc/architecture/storage.md`, "What a keystroke waits for" and
  "Pictures make the emptying grow, up to SQLite's own threshold"
- `core/doc/architecture/attachments.md`, "The re-seal holds the pull
  page's transaction" (the probe's range)
- `core/crates/keepclone-sync/src/transfer.rs:915` `downloaded`;
  `blobs.rs:134` `store_downloaded`; `pass.rs:402` `empty_the_log`
- `doc/adr/0016-snapshot-cadence-and-retention.md` (the window);
  `doc/adr/0038-one-rust-core-and-a-shell-per-platform.md`, "One
  writer, and what it serialises"
