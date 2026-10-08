# What should the app do with a downloaded change whose history never arrives?

# Background

What the person sees. A note on their phone misses a change made
elsewhere, or a note never appears on a new phone at all. Delete
forever on it is refused and the note comes back every time. The sync
screen says everything is synced. Nothing explains it.

The mechanism, in one sentence. A change pulled from the server names
the history it builds on (ADR-0027); when that history never comes, the
row waits (ADR-0040 r7 calls it quarantined) and ADR-0024's outbound
freeze stops this device's edits to that note from leaving.

How it happens. B147's preparer traced the code at 80e25787: this app's
own client cannot produce it. Another client can, the server's purge
call can, and a server restored from an older backup can (B163). Two
existing core tests already build the state with the fake server.

Why it is an RFC. The remedy is a product call that touches ADR-0024's
written rule: whether the freeze on outbound work applies to a note
whose waiting row will never apply. B147 is prepared for B and held at
backlog until this is answered.

# Discussion

The criterion that decides it: what the freeze protects. ADR-0024 r3
froze outbound work so a checkpoint (a note's full copy) could not let
the server drop history a waiting delta still needs. A delta drops
nothing on the server, so sending deltas while the row waits costs the
server nothing and keeps the person's typing from being held on one
phone. That argues for B. A keeps the rule as written at the price of
edits that never leave; C keeps the silence.

Under every option the sync screen's "synced" is false while such a
row waits; B147 (under A or B) adds the sentence and the "report it"
offer.

If the maintainer chooses A, B147's plan drops its two narrowed reads
and the ADR-0024 revision; under C, B147 is cancelled and the trap in
the sync docs names the three producers.

# Reviews

No agent review was recorded on 2026-10-07: `roady rfc perspective`
needs `doc/perspectives/<name>.md` in the repository, and keepclone has
none (RFC001 and RFC002 hit the same). The agent row stays pending;
the question goes to the maintainer as the required reviewer.

### user (agent) 2026-10-08

Read first: the RFC's "today" and B147's description disagree. The RFC
says this device's edits to the note stop leaving it today. B147's
Context says a waiting row is not a hold: only the checkpoint and the
trimming are off, and edits "keep going out as they do today". The
answers below follow B147, which traced the code. Under that reading,
B is today's sending plus a report, and A adds a new stop.

1. What the person sees, per option.
   - A: the sync screen names the note and says to report it. Delete
     forever says why it is refused. The note is held under ADR-0024,
     whose "What the user sees" opens such a note read-only, so the
     person cannot edit it; an edit queued before the hold is shown as
     waiting, and may wait for ever.
   - B: the same report and the same Delete forever answer. The note
     stays editable and its edits reach the other devices. The note
     still lacks the change whose history is missing, and on a new
     phone a note none of whose rows apply still never appears.
   - C: nothing. The note lacks a change, Delete forever is refused
     and the note comes back, and the sync screen says synced.
2. Loss or return without asking.
   - A: this device's queued edits to the note never reach another
     device while the gap lasts, which may be for ever. That is an
     edit lost to every other device.
   - B: no edit of this device is held back. The missing change stays
     missing on every device that read the row, as under A and C;
     no option recovers it, because the server no longer has its
     history.
   - C: as B for edits, and the note comes back after every Delete
     forever with no reason given.
   - Pictures and note order: the RFC does not say how a hold touches
     a picture attached to the note. ADR-0024's freeze is per record,
     so the order of other notes is not affected under any option.
3. State under B. Yes, the sync screen names the note, and "synced"
   stops being said while the row waits. What the person can do is
   "report it", with the copyable detail ADR-0024 §9 gives. That is
   the only action: nothing clears the mark, and Delete forever still
   cannot remove the note. In a self-hosted app the person reporting
   is often the person running the server, so the message should say
   what the report is for (the server or another client lost history).
4. Something Keep never asks. A and B both add a note that cannot be
   deleted forever and a mark that only a report addresses; Keep has
   neither. A also makes the person's edits stay on one phone with no
   way to send them, which Keep never does. C acts behind the
   person's back: it refuses a delete and restores the note without a
   word, which Keep does not do.
5. Google Keep. Keep's server holds each note's current state, so a
   client never waits on history it lacks, and to my knowledge Keep
   has no state where one device's edits to a note are held while the
   app is online. An edit made on one phone reaches the other devices.
   B matches that for the person's own edits; A does not. B's extra
   mark and refused delete differ from Keep, but they say something
   true that the person would want to know.

Verdict: accept. B is the only option under which the person's edits
keep reaching their other devices and the problem is also named.
