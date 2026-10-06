# Decide whether Sync now retries a picture whose download stalled

**Answered by the maintainer (2026-10-06): A.** The tap is the person's
own try and is never refused: *Sync now* ends every picture's wait and
tries it now, keeping its length for the schedule's retries. A picture
can also be retried from its note. The middle (a network change) is
rejected: the core is told nothing about connectivity. Recorded in
ADR-0032's 2026-10-06 revision and `attachments.md`; `B114` builds the
tap, `F153` the screen and the retry from the note; `B149` and `B114`
updated.

# Abstract

A picture whose download stalled is not asked for again for four
minutes, then longer each time, up to an hour. So a person who moves
from a slow link to a good one and taps Sync now may still wait up to an
hour for the picture, with nothing they can do. Nothing has ever ended
that wait (the docs said Sync now did, and `T048` removed that line);
whether the tap should is the open question.

# Context

Found in `T048`'s preparation, 2026-09-27 (its `30-plan.md`, Analysis:
`retry_refused_blobs` "ends every download wait, clears every too_large
mark ... No Command reaches it"; Open to veto V3: "keeping it would
keep a doc line saying a sync the person asks for ends a wait, which is
not true today (filed as a finding)"). `T048` removes the function and
the sentence together (its step 7), so the doc stays true; this task
is the question left behind.

```yaml
read at eb105d44:
  core/doc/architecture/attachments.md:518-560
    "A stalled download's put-off has to outlast the stall": a stall
    costs the pass the 2-minute bound; the wait starts at
    FIRST_STALL_WAIT_MILLIS (4 min), doubling to
    LONGEST_STALL_WAIT_MILLIS (1 h); "What the wait protects is the
    link, not the core"; :559 "A sync the person asks for ends the
    wait but keeps its length" - true of no path
  core/crates/keepclone-sync/src/transfer.rs - the wait (stalled_blobs)
neighbours:
  B114 (backlog): Sync now sends the record pass only; no transfer
    pass runs on the tap
  B149 (backlog): a stall reads as the device offline
  B166 (backlog): the download's fixed 2-minute bound
```

## The question

A person on a slow link sees a picture that does not come. They move
to a good link and tap Sync now. Should the picture now come?

**A — yes: Sync now ends every picture's wait, keeping its length.**

```yaml
for:
  - the tap does what the person means by it, and what the page said
  - a picture that stalls again is put off longer, so a tap cannot
    turn a slow link into a picture asked for every 2 minutes
against:
  - needs Sync now to start a transfer pass at all (B114, mobile and
    core), and a way for the tap to reach the transfer's wait: a
    Command or a flag on SyncNow, so a message change
  - on a link that is still slow, the tap spends another 2 minutes of
    it
```

**B — no: the wait stands; the status says why the picture is not
here.**

```yaml
for:
  - nothing new; the wait protects the link as designed
  - B149's honest status is where the person learns the picture is
    waiting, not that the device is offline
against:
  - after a move to a good link, up to an hour before the picture comes,
    with nothing the person can do
```

A middle is possible: a change of network ends the waits instead of a
tap, which neither a person nor a slow link pays for; it needs the
shell to tell the core the network changed.

## Widened, 2026-09-27: re-read after `F144`

Option A's "a Command or a flag on SyncNow" assumed no such command.
`F144` (ready) adds `Command::SyncNow`, sent by the sync screen's
button only (the schedule and the return to the front keep
`SyncPass`), and starts the record pass only, no transfer. Once it
lands, A's message change is narrower: the tap already reaches the
core as its own command, so ending the waits is what the core does on
`SyncNow` (with `B114`'s transfer on the tap), not a new command or
flag. `F144`'s plan names this task's "flag on SyncNow" as the tap's
seam when it rejects a flag on `SyncPass` (its alternatives, and V2). The question is unchanged;
re-read A's cost against what `F144` lands before putting it to the
maintainer.

**Against Keep.** Not checked: how Keep's Android app retries an image
that failed to load, and whether a pull-to-refresh retries it, should
be looked at on a device before the answer is taken.

# Goal

The maintainer's answer, recorded on the page that describes the
stall's wait, and the task that implements it if it changes anything.

# Acceptance Criteria

- The answer (A, B or the middle) with its reasoning, in
  `core/doc/architecture/attachments.md` under the stall trap.
- If A or the middle: an implementing task filed, naming `B114` where
  it needs a transfer pass on the tap.
- `B149` and `B114` updated if the answer changes what they assume.

# Evidence

- `T048`'s `30-plan.md`, Analysis and Open to veto V3, 2026-09-27
- `core/doc/architecture/attachments.md:518-560` at eb105d44
- `B114`, `B149`, `B166` (backlog)
