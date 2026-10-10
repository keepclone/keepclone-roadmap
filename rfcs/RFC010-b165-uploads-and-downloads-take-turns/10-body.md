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
