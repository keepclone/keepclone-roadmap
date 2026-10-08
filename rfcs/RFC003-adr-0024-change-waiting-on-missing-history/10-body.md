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

### engineering (agent) 2026-10-08

Sources beyond the RFC: ADR-0024, and B147's description and plan
(its Files table and claims C1 to C9).

1. What each option changes.
   - All of A and B: no wire change, no schema change, no migration.
     The quarantine and waiting tables keep their schemas. The core
     status gains one error type, `missing-history`, which the shell
     reads. `core/doc/architecture/sync.md`'s waiting-row trap
     changes. ADR-0040 is not edited (its r7 already calls such a row
     quarantined).
   - A: no decision changes. ADR-0024 §2's freeze applies as written.
     B147 says a waiting row is not a hold today, so A adds an
     outbound stop these rows do not have today; the RFC's "why"
     says the opposite and should be corrected.
   - B: ADR-0024 gains a revision. B147's plan (V4) lifts two parts
     of §2 for this error type, not one: no outbox row is gated
     (`seal.rs` `gate_hold`), and no later row of the record is held
     behind it (`apply.rs` `apply_pulled`). The RFC names only the
     outbound part. The revision has to name both and give the reason
     for each.
   - C: only the trap text changes; B147 is cancelled.
2. Core or shell, under B. The rule is in the core: the move to the
   quarantine, the retry rule and the two narrowed reads are all in
   `keepclone-sync`. The shell gains one sentence for the new error
   type (`sync_words.dart`). That is the split P001 asks for.
3. Where B's complexity sits. It stays in one slice, the core's sync
   crate: `pass.rs`, `apply.rs`, `store.rs`, `seal.rs`, plus the
   status code. It adds no dependency and no large file. The cost is
   a second meaning of "held": a hold that freezes the note and one
   that does not. Two readers exclude `missing-history` (the gate and
   the inbound order); others (Delete forever, the trash sweep,
   `lowest_unapplied`) keep reading it as held. Every future reader of
   "held" must choose between the two. That is safe only if the
   exclusion lives in one named store read, which B147's plan
   provides ("held for a reason other than missing-history"). A has no
   such split and is simpler here.
4. The test that catches B built wrong. Claim C3: the device's own
   edit to the note reaches the fake server as a delta and is never
   held, and no checkpoint of the note is sealed or compacted. It
   fails if the gate reads every held row (B built as A) or if the
   checkpoint freeze is lost. C5 fails if the row never leaves the
   quarantine once its history arrives. All run in `cargo test`
   against the fake server, on the host. The shell sentence has a
   unit test in `fvm flutter test`. No device is needed.
5. Docs and the way back. Under B: an ADR-0024 revision saying why
   the freeze is the checkpoint's alone for this code (r3: a
   checkpoint lets the server delete a held row; a delta lets it
   delete nothing), and why later rows need not wait behind it; and
   the sync trap's new bound. Both state reasons, not mechanics. Going
   back from B to A means removing the exception from the two reads
   and writing a further revision. Nothing persisted differs: deltas
   already sent are ordinary deltas, so nothing on the server or
   device has to be undone.

Verdict: accept. B keeps its rule in one core slice, behind one named
read, and C3 on the host catches it built as A.

### vision (agent) 2026-10-08

1. Server blind, keys on the device, under B. Yes. B sends the same
   encrypted deltas the note sends today; the server learns nothing
   new. The report the sync screen offers is ADR-0024 §9's detail
   (record id, seq, kind, error type), which carries no payload. The
   remedy is decided on the device; a server-side check was rejected
   in B147 because the server cannot read the content it would have to
   check (ADR-0001). A and C keep the server equally blind.
2. Departures from Keep, and their reasons. Keep has no state where a
   note waits on history it lacks.
   - A departs twice: the person's edits stay on one device, and the
     note is marked. The RFC's reason is that no rule changes, which is
     a reason about the project, not about the person.
   - B departs once: the note is marked and Delete forever is refused.
     The reason the mark exists is stated (the history is gone from the
     server and no client can supply it). Why Delete forever has to be
     refused rather than allowed is not stated in the RFC; it is in
     B147 (the delete names a seq below the waiting row, and the server
     refuses it). The RFC would be clearer with that sentence.
   - C departs by staying silent, with no reason beyond "no work".
3. Lock-in. One of the three producers is "another client". Under A,
   a note touched by a second app stops sending this device's edits,
   so using another client with the same account costs the person
   their sync for that note. That makes A a small push toward one app.
   A server restored from an older backup is the second producer; it
   is the normal way to move or recover a self-hosted server, and A
   freezes notes after it where B does not. B ties the person to
   nothing. Leaving with one's notes is the same under all three:
   this device's own copy of the note stays readable.
4. A fair hosted service. Not relevant to the choice in the main: no
   option makes the operator read content or link it to a person. One
   difference: under B, as today, every edit to such a note is one
   more delta the server stores, because no checkpoint trims it until
   the writer checkpoints. That storage is the same for a hosted and a
   self-hosted server, and it is bounded by the writer's next
   checkpoint, not by the operator.

Verdict: accept. B keeps the server blind and, unlike A, does not
penalise the person for using a second client or restoring a backup.

### cost (agent) 2026-10-08

1. Cost to build.
   - A: B147's plan without its two narrowed reads and without the
     ADR-0024 revision. One step in the drained pull, one retry rule,
     one error code, one shell sentence, the trap.
   - B: A plus two narrowed reads (`gate_hold`, `apply_pulled`) and
     one ADR revision. B147's plan is already written for B, so B
     needs no new preparation. The difference to A is small: two reads
     and their tests (C3), and a revision for the maintainer to read.
   - C: cancel B147 and edit the trap. Almost nothing.
2. Cost to carry.
   - A: one more error code. No new concept.
   - B: one more error code and a second meaning of "held": a hold
     that freezes the note's sending and one that does not. Every
     later reader of "held" in the sync crate must know which one they
     want. One named store read keeps that choice in one place.
   - C: a silent stuck state that the next reader learns only from the
     trap, and that support questions will rediscover.
3. Cost of a failure, per option. Likelihood: this app's client cannot
   produce the state. Another client, the purge call (the core never
   calls it) or a server restored from an older backup (B163) can. The
   restore is the plausible one for a self-hosted server.
   - C: the person sees a note that misses a change, cannot be deleted
     and a sync screen that says synced. Likely to cost trust and a
     user once it happens, hard to diagnose remotely, cheap to revert
     (build A or B later).
   - A: the person is told, but their edits to the note never reach
     other devices while the gap lasts, which may be for ever. To them
     that is lost work, the costliest failure here. It is reverted only
     by building B; edits queued meanwhile then go out.
   - B: the failure is a build error in the narrowed reads. ADR-0024 r3
     shows a delta lets the server delete nothing, and C3 tests the
     exemption on the host. Reverting to A needs no migration.
   - No option leaks data: the report carries no payload (ADR-0024 §9).
4. Cheaper risk or cheaper build. B takes the cheaper risk at a
   slightly higher build cost than A. Its worst outcome is a marked
   note that keeps syncing; A's worst outcome is a person's edits held
   on one device for good. C is the cheapest build and the costliest
   risk.
5. What waits. One task, B147 (v2.1). It also depends on B187 and
   T089, both ready and not yet done, so it cannot start before they
   land whatever the answer. A week of waiting costs B147 nothing
   while those two are open; after that it delays the v2.1 fix by the
   same week.

Verdict: accept. B takes the cheaper risk for two reads and one
revision more than A, and the wait costs little while B187 and T089
are open.

### lead's note 2026-10-08

The user review says B147 claims edits go out today. The lead checked
B147's plan: its V4 row and its code map say that today an outbox row
behind a waiting row is held (`seal.rs` `gate_hold`,
frozen-by-quarantine), so the RFC's "edits stop leaving the device" is
today's behaviour, and B147's "edits keep reaching the other devices"
describes option B. The 2026-10-07 paragraph above, which says no
perspectives existed, describes that day; the four reviews below it
came after RFC004 added the files.
