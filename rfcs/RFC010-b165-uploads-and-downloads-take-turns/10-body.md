# May a transfer pass take turns between uploads and downloads?

# Background

ADR-0014 section 8: pictures are "downloaded ... behind anything being
uploaded and anything a drawing is waiting on". A transfer pass has a
budget of about 30 seconds and runs uploads until the budget is spent;
a 1 MiB photo on a 100 kbit/s uplink takes about 84 seconds, inside its
bound, so each pass sends one photo and spends its budget. Twenty such
photos hold every download for about 28 minutes (B165's plan, "Held
for the maintainer"; arithmetic from the bounds, not measured). An
upload that fails on every pass holds downloads back for good.

Google Keep shows another device's picture as soon as it can fetch it,
whatever the phone still has to send.

The sync screen names a picture the server once answered "not stored"
as "Not uploaded by the device that added it", with deleting it as the
way out, until this phone asks again; the wait above makes that longer.
The line is false once the picture is on the server, and B225 fixes it
whatever this RFC answers. Read every option here as if B225 has
landed: the line is no cost of any option.

B165 was prepared on 2026-10-09 for either answer. Option d keeps
ADR-0014 as it is and fixes only the failing-upload half. Options a, b
and c revise section 8; a's revision entry is drafted in B165's
30-plan.md under "Held for the maintainer".

# Discussion

What decides it: whether "recent work first" (ADR-0014's r13) means
this device's new picture goes up before anything else in every pass,
which a keeps, or means uploads always finish before any download,
which only d keeps.

Under a the oldest owed upload is still the first call of every pass,
and no upload waits more than one download per pass; a backlog's k-th
photo waits up to k-1 downloads more than today. Under
d a person with a slow uplink and a few photos sees the other device's
picture as a grey box until every upload has gone up.

Reworked 2026-10-10. The 2026-10-09 reviews counted the false sync-screen
line as an argument for a; it is B225's now, so engineering and user
review again, and cost reviews for the first time. The maintainer leans
to a if it is not too expensive; the cost review is what answers that.

# Reviews

### engineering (agent) 2026-10-09

1. **What each option changes.** a: `keepclone-sync`'s transfer only
   (`TransferPlan`, `next_call`, `after_upload`), ADR-0014 §8's sentence
   with `revised:` and a revision entry, and the budget paragraph of
   `core/doc/architecture/attachments.md`; no wire, schema, message,
   binding or migration. ADR-0032's alternative "the core already
   uploads before it downloads" stays true, since a pass still starts
   with an upload. b: the same, plus a field on `SyncEngine` that lives
   across passes, and attachments.md's "each return to the app tries
   again first" becomes false. c: the same ADR revision, a split of the
   budget, and still a second rule to make one download per pass on a
   slow link. d: no record changes; only the failing-upload half of
   attachments.md and sync.md.
2. **Core or shell.** a puts the order in the core's sync engine, where
   it already is; the native adapter and the Flutter shell do not change.
   The same holds for b, c and d.
3. **Where a's complexity sits.** In one file and one struct: a turn on
   the plan, and a budget check that moves. One subtlety: "after an
   upload, only when no download is owed" needs to know whether a
   download is owed before sending one, and `next_download` pops its
   queue; the owed address must be kept for the next call, not dropped.
   No dependency, no large file, no second name for an existing concept.
4. **The test.** B165's T6 (one pass owing a budget-spending upload and
   a download makes both; red at the base) and T7 (every pass starts
   with an upload, every upload goes) on `FakeServer` with the manual
   clock, both on the host. T8 keeps the two existing budget tests
   unedited, which catches a check moved too far.
5. **Docs and going back.** The ADR-0014 entry, §8's sentence and
   attachments.md's budget paragraph say why: a download per pass so a
   backlog does not hide another device's picture. Going back is one
   field and one check in `transfer.rs` and a further revision entry;
   nothing is stored or sent differently, so no data needs undoing.
   Missing from a's costs in the RFC: with `B166` a download has only a
   no-progress bound, so the "at most one download between two uploads"
   can be minutes on a slow downlink; B165's plan names it under Risks.

### user (agent) 2026-10-09

1. **What the person sees.** Example (arithmetic from the bounds, not
   measured): a phone with twenty 1 MiB photos to send on a 100 kbit/s
   uplink, and a picture added on the laptop. Under d the laptop's
   picture is a grey box on the phone for about 28 minutes, and *Sync
   now* does not help; after F153 the sync screen lists it as not
   uploaded and offers deleting it while it is on the server. Under a it
   fills in the first pass, after one photo (about 1.5 minutes), and the
   phone's photos take one download longer per pass. b looks like a
   except that a pass may start with a download, so a just-attached
   photo can wait behind one. c looks like d on a slow uplink. The app
   says nothing new under any option; a failed upload reads as today.
   Checked in the shell: a failed tile load is cached for the process and
   only the transfer's `AttachmentsArrived` makes it ask again, so the
   grey box really waits on the transfer.
2. **Loss.** No option loses a note, an edit or the order of notes, and
   none brings anything back. A photo whose only copy is on this phone
   is lost if the phone is lost before it goes up; a and b make that
   window longer by one download per pass, and with B166 that download
   can last minutes on a slow downlink. d makes no copy less safe, but
   leaves a picture that is on the server missing on this device.
3. **Seeing the state under a.** The status says uploading while photos
   go, and F153's list drops the laptop's picture in the first pass
   after its wait ends, so the screen stops telling the person to
   delete a picture that is on the server. A failing upload reads as it
   does today; what a cut upload should say is B211's, not this RFC's.
4. **Nothing to learn.** None of the options adds a choice or a
   setting; ADR-0032 already rejected separate upload and download
   buttons. a does nothing behind the person's back that Keep would
   show.
5. **Google Keep.** Keep shows a picture added on another device as
   soon as it can fetch it, and does not hold it behind the phone's own
   uploads; it shows no upload queue at all. a matches that within one
   upload per pass; d differs in a way the person would not want, since
   they see a grey box with nothing they can do about it.

### engineering (agent) 2026-10-10

Read against main `6f0ea8a6`, where `F153`, `B164`, `B166` and `B178`
have landed since B165 was prepared at `9f22fa4a`. B225 is taken as
landed.

1. **What each option changes.** a: `keepclone-sync`'s `transfer.rs`
   only (`TransferPlan`, `next_call`, `after_upload`, the module doc's
   "the free, then the uploads, then the downloads"); ADR-0014 §8's
   sentence, `revised:` and a revision entry; the budget paragraph of
   `core/doc/architecture/attachments.md` ("uploads first, since they
   are the only copy"). No wire, schema, message, binding, migration or
   `Status` field. ADR-0032's "the core already uploads before it
   downloads" and attachments.md's "each return to the app tries again
   first" stay true, since every pass still starts with an upload.
   b: the same, plus a field on `SyncEngine` that lives across passes,
   and both of those sentences become false. c: the same ADR revision,
   a split of the budget, and still a per-pass download rule on a slow
   link. d: no record changes; only the failing-upload half in
   `transfer.rs`, `http.rs`'s `BodyLost` doc, attachments.md and
   sync.md.
2. **Core or shell.** a puts the order in the core's sync engine, where
   it already is. The native adapter, the binding and the Flutter shell
   do not change. The same holds for b, c and d.
3. **Where a's complexity sits.** In one file: a turn on the plan and a
   budget check that moves. One interaction is new since the plan:
   `B178` made `next_download` answer nothing while a drawing waits
   (`Drawings::Waiting`), so the transfer's uploads go on alone. a's
   rule "after an upload, check the budget only when no download is
   owed" must ask the same question `next_download` asks (drawing
   waiting, pulled to the end, `owes_download`), and must not pop the
   address it found: it goes back at the head of `plan.downloads`.
   Asked any other way, a pass with a drawing waiting would run uploads
   past its budget. Still one scope. No dependency, no second name.
   `transfer.rs` is already about 1080 lines; a adds a few dozen, d
   adds about as many for the failing-upload half.
4. **The test.** B165's T6 (one pass owing a budget-spending upload and
   a download makes both; red at the base), T7 (every pass starts with
   an upload, every upload goes) and T8 (the two existing budget tests
   unedited), on `FakeServer` with the manual clock, all on the host.
   Missing, because the plan predates `B178`: a pass owing
   budget-spending uploads and a download while a drawing waits makes
   one upload and ends. It fails if the owed check ignores
   `Drawings`, and it runs on the host too. That is a line for B165's
   step 1, not a reason against a.
5. **Docs and going back.** ADR-0014's entry is drafted in B165's plan
   and says why: a download per pass, so a backlog does not hide
   another device's picture, and the only copy still goes first. §8's
   sentence and attachments.md's budget paragraph change with it.
   Going back is one field and one check in `transfer.rs`, and a
   further revision entry. Nothing is stored or sent differently, so no
   data needs undoing.

### user (agent) 2026-10-10

Read with B225 landed: the sync screen says nothing false about a
picture on the server, under any option. Figures are arithmetic from
the bounds, not measured. Since `B178`, a picture a note draws is
fetched on its own call beside the transfer, so a picture already on
the server when the note is first drawn fills at once under every
option. What the options differ on is the rest: a picture whose tile
asked before its bytes reached the server, which only the transfer
asks for again and which the tile redraws only when the transfer lands
it; and every picture not yet drawn, which only the transfer fetches.

1. **What the person sees.** Example: a phone with twenty 1 MiB photos
   to send on a 100 kbit/s uplink; the laptop adds a picture, and the
   phone draws the note before the laptop's bytes are up. Under d that
   picture is a plain box on the phone for about 28 minutes, after the
   last photo is up; *Sync now* starts with the same uploads and does
   not help, and closing and opening the note shows the same box.
   Other pictures the laptop added are not on the phone either, so a
   phone taken offline in that time has none of them. Under a the box
   fills in the first pass after its wait ends (at most 4 minutes)
   plus one upload, about 1.5 minutes; the phone's own photos each
   take up to one download longer per pass while downloads are owed.
   b looks like a, except that a pass may start with a download, so a
   photo just attached can wait behind one. c looks like d on a slow
   uplink. No option adds a message: the phone's photos read "Not
   uploaded yet" as today, and a failed upload reads as today.
2. **Loss.** No option loses or brings back a note, an edit or the
   order of notes. A photo whose only copy is on this phone is lost if
   the phone is lost before it goes up. a and b make that window
   longer by up to one download per pass while downloads are owed, and
   since `B166` one download on a slow downlink can take minutes. d
   keeps the window as it is and makes no copy less safe, but leaves a
   picture that is on the server missing on this phone. Under d the
   plain box opens the viewer's dark page with Delete for longer; a
   delete there is the person's own act, not a loss unasked.
3. **Seeing the state under a.** The phone's own photos keep their
   "Not uploaded yet" mark until each goes up, and the status says
   pictures are still going. The other device's picture fills without
   a message, which is what the person expects. A failing upload reads
   as today; what a cut upload should say is B211's, not this RFC's.
4. **Nothing to learn.** None of the options adds a choice or a
   setting; ADR-0032 already rejected separate upload and download
   buttons. a does nothing behind the person's back that Keep would
   show.
5. **Google Keep.** As B165 and the RFC record it (not checked on a
   device here), Keep shows a picture added on another device as soon
   as it can fetch it, does not hold it behind the phone's own uploads,
   and shows no upload queue. a matches that within one upload per
   pass. d differs in a way the person would not want: a box that
   stays empty while the picture is on the server, with nothing they
   can do about it.

### cost (agent) 2026-10-10

The maintainer leans to a "if it is not too expensive". Short answer:
it is not. a adds about a quarter to a third of B165's work, one ADR
entry already drafted, and one rule in one function. Its risk is a
longer window in which the phone holds a photo's only copy: seconds in
the common case, about double in the worst case below, and cheap to
revert. Read on main `6f0ea8a6`, where `F150`, `F153`, `B164`, `B166`
and `B178` have landed, and B225 taken as landed. Every figure below is
arithmetic from the bounds in `ports.rs` and `transfer.rs`, not
measured.

1. **Build.** B165's plan is written for both answers. Shared by a and
   d: the failing-upload rule (strategy 1), the fake's upload failure,
   T1-T5, T8, C1, C2's failing-upload half, and the failing-upload
   docs in `attachments.md`, `sync.md` and `http.rs`. a only: strategy
   2 (a turn on `TransferPlan`, `next_call`, the budget check in
   `after_upload`), T6, T7, C2's backlog half, ADR-0014 §8's sentence
   with `revised:` and the drafted entry, the budget paragraph and the
   module doc. That is 2.5 of B165's 10 claims and a few dozen lines of
   code: about a quarter to a third more agent work than d (an
   estimate from the plan, not a count of tokens). One more piece
   since the plan: the owed-download check must read `B178`'s
   `Drawings`, with one host test for it. Maintainer time under a:
   reading an eight-line revision entry, which `doc/adr/00-RULES.md`
   gives to the maintainer anyway, and a slightly longer B165 review.
   d: none beyond answering this RFC. b costs more than a (state across
   passes, two doc sentences made false); c costs a plus a budget split.
2. **Carry.** Under a the next reader of `transfer.rs` holds one rule
   more: "a pass starts with an upload, then takes turns while both are
   owed; the budget is checked after a download, and after an upload
   only when none is owed". It sits in `next_call` and `after_upload`,
   and the tasks that later touch that file (`B167`, `B211`, `B214`,
   `B179`, `B189`) read it there. d keeps "uploads, then downloads",
   which is simpler, but leaves the backlog case as a known limit in
   shipped behaviour. The project treats such a limit as a bug, so d
   likely carries a second task for the same case later.
3. **Failure and risk.** Bounds: an upload's floor is 16 KiB/s
   (`slowest_upload_bytes_per_second`); since `B166` a download has
   only a 30 s no-progress bound, so its time is its size over the
   downlink. 1 MiB takes about 84 s at 100 kbit/s and 8.4 s at
   1 Mbit/s; 10 MiB, the server's cap, about 14 minutes at 100 kbit/s.
   Passes run back to back while one costs more than the 5 s interval.

   | Case: 20 own 1 MiB photos, 100 kbit/s up | 20th photo up, d | 20th photo up, a |
   |---|---|---|
   | one picture owed down, any link | about 28 min | 28 min plus one download: about 28.1 min at 1 Mbit/s down, 29.4 min at 100 kbit/s |
   | 19 or more owed, 1 MiB each, 1 Mbit/s down | about 28 min | about 30.6 min |
   | 19 or more owed, 1 MiB each, 100 kbit/s down (or 10 MiB at 1 Mbit/s) | about 28 min | about 55 min |
   | 19 or more owed, 10 MiB each, 100 kbit/s down | about 28 min | about 4.9 hours |

   The k-th photo waits min(k-1, owed downloads) downloads more; the
   first photo of every pass waits nothing more. A stalled download
   costs up to its own time plus 30 s once, and is then put off at
   least twice that, so it does not come back in the next pass. With
   no background sync (ADR-0021) the app must also be open that much
   longer in total. What a failure costs: under a, a photo lost for
   good if the phone is lost, broken or wiped inside the added window.
   That needs a slow uplink, a backlog of own photos, owed downloads
   and a lost phone at once: rare, and not measured. Reverting is one
   field and one check; nothing stored or sent changes. Under d, every
   person in that situation sees another device's picture missing for
   the whole backlog, with nothing to do about it: no data lost, but
   it reads as "pictures do not sync", which is a reputation cost Keep
   does not have.
4. **The cheaper risk.** a takes a rare, cheap-to-revert risk of a
   longer only-copy window in place of d's certain, visible failure in
   the same situation. In the common shapes (a few pictures owed, a
   downlink faster than the uplink) a's added window is seconds to a
   minute or two. Only the worst row, a first sync of large pictures
   over a slow downlink while the phone sends its own, comes near a
   real exposure, and that case is slow under every option. So a takes
   the cheaper risk, not only the cheaper build per user served; d has
   the cheaper build alone.
5. **Waiting.** RFC010 blocks one task, B165 (v2.1); no task depends on
   B165. Everything B165 waited on has landed, so this answer is the
   only thing holding it. A week of waiting keeps both halves unbuilt,
   including the failing-upload half that every option builds: one
   upload that fails on every pass holds every download for good, on
   every phone it happens to. `B167` plans around B165 landing after it
   and does not wait.
