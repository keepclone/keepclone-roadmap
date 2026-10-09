# How does a picture that can never arrive stop holding every other device off 'Everything is synced'?

# Background

What the person sees. Phone A attaches a photo to a note; the note
syncs at once, the picture's bytes go up later. Before they do, A is
lost, wiped or never comes back online. Phone B gets the note, asks
the server for the picture and is told it is not there. Under F153
(ready, not landed) B's sync screen then reads "Your changes are on
the server. Some pictures are not on this device yet.", lists the
note under "Pictures not on this device yet", and never again says
"Everything is synced" while the note keeps that picture. The rarer
case is the same: A's upload refused as too large by a server whose
limit an operator lowered below what A last read (the core refuses an
oversized photo before it is written into the note, so this is the
only way a 413 happens).

The rules. ADR-0032's 2026-10-06 revision: no surface says "synced"
while a picture is missing, and "a picture that can never arrive
stays the tile's to say, as a picture too large is". ADR-0014 section
6: the server's 404 for a picture means "not yet, never gone", so B
cannot tell a picture still on its way from one that will never come.
In the code at 2c8dc2aa a 404 means wait longer for good (the wait
doubles up to four minutes and never stops), a refusal as too large
is kept on the attaching device alone (`blobs.too_large`), and the
server stores nothing for a 413, so every other device's download
answers 404.

Why it is an RFC. Every default F153 could take breaks ADR-0032's
sentence or guesses: a is true but holds "synced" off for good; b
guesses; c changes the note format (ADR-0034); d changes the server
and the wire. F153's plan builds a and its shape does not depend on
the answer, so this RFC blocks nothing: b, c or d is a task of its
own after F153. The first two agent reviews disagree on whether a is
enough as the answer, so the maintainer's choice is a real one.

# Discussion

The criterion that decides it: whether a device may say something it
cannot know. Under a every device says only what it knows, and the
cost is a headline held off by another device's refusal. Under b a
device gives up after a number of long waits, which is the same
guess for a slow uploader and for a refused one, and its count lives
in memory, so the headline goes off "synced" again after every app
start. Under c the device that knows (the one whose upload was
refused) tells the others through the note, at the price of a note
format change and an edit the person did not make. Under d the
server, which sent the 413, marks the address so every download of
it answers as a deleted picture's does, which is the pattern B172
uses for a deletion (the server's marker, nothing written into the
note); with the deleted answer reused the other device shows the
note without the picture and no reason, with a new answer the tile
can say why. The lost device, the ordinary case, has no answer under
b, c or d: the server cannot know which pictures a note names. The
only way out is by hand: the person removes the picture on another
device, and that delete leaves the marker every device reads. So the
real choice is a alone, a then d, and separately whether the grey
tile on the other device should offer to remove the picture, with
words saying it may never come.

Keep, for comparison, shows the picture's tile as loading and never
says the account is out of sync over one picture; it has no "synced"
headline to hold off.

If a is chosen, ADR-0032's sentence stays as it is and the gap is
named in `core/doc/architecture/attachments.md` and in F153's result
for the next task. If c or d is chosen, the task that builds it
revises the records it touches (ADR-0034 for c, ADR-0014 and the wire
contract for d) on the maintainer's word, and F153's follow-up goes
where the maintainer places it.

# Reviews

### engineering (agent) 2026-10-09

Checked at main `2c8dc2aa`.

1. **What each option changes.**
   - **a** changes no slice, record or contract beyond F153. One
     wording point: ADR-0032 does not say "must not hold that off".
     It says "A picture that can never arrive stays the tile's to say,
     as a picture too large is" (`doc/adr/0032-...md`:504-505). The
     RFC's reading is fair, but it is a paraphrase.
   - **b** changes the sync slice. `Wait` gains a count of longest
     waits (`transfer.rs`:817-829, `LONGEST_WAIT_MILLIS` = 4 min at
     :56). The status or `Delivery` gains a value, and the shell a
     tile sentence. ADR-0014 §6's "not yet, never gone" gets a second
     reading. `wanted_blobs` is in memory (`engine.rs`:447), so the
     count would reset at every app start. The headline would then
     leave the check again for N × 4 min after each start. Keeping the
     count across starts means a migration.
   - **c** changes ADR-0034's entry. In code that is the Loro map value
     (`loro/document.rs`:402-432) and `AttachmentRef`
     (`model.rs`:702-707). Changing `AttachmentRef` changes the cached
     `Note`'s shape, which needs a migration that empties the note
     index (`model.rs`:714-719). Under ADR-0040's add-wins set, a
     refusal is a second add of the same hash with a newer value: the
     newest add is the one read (`loro/document.rs`:463-476). The
     application slice then has to write a document edit when a
     transfer outcome arrives (`transfer_moved.refused`,
     `transfer.rs`:670-673). That edit moves the note's `updated_at`
     (`loro/document.rs`:479-486). It also needs a new `Delivery` in
     `cards.rs` and revisions of ADR-0032 and ADR-0034.
   - **A claim to correct.** c is not "as B172 does for a deletion".
     B172 learns of a deletion from the server's 410 marker
     (`remember_deleted`, `transfer.rs`:684-690 and :787-795; the row
     becomes `deleted_on_account`). It then subtracts
     `deleted_not_held` in `not_on_device`. It writes nothing into the
     note, and its plan rejects any device writing a removal nobody
     made. The two share only the subtraction step. B172's pattern
     would be a server marker: the account remembers an address it
     answered 413 and answers a GET for it the way it answers a deleted
     one. The server learns nothing new from that, since it already
     saw the address and sent the 413. No option lists this.
   - **Verified.**
     - B treats a 404 as "wait longer", for good. The `_` arm of
       `downloaded` (`transfer.rs`:805-811) calls `wait_longer`. The
       wait doubles up to 4 min and never stops.
     - On A, a 413 is the persisted `blobs.too_large` column
       (`mark_too_large`, `blobs.rs`:238; `transfer.rs`:670-673).
       That row is never sent again (`blobs.rs`:253), and only
       `confirm` clears it (`blobs.rs`:197).
     - `refused_blobs` is something else. It holds downloaded bytes
       that did not hash to their address, and lives in memory for one
       process (`engine.rs`:451-454, `transfer.rs`:778-781). It plays
       no part in a too-large refusal.
     - Nothing today tells another device about a 413. The backend
       throws `BlobTooLargeException` and stores nothing
       (`AttachmentService.kt`:97, :216). A GET for that address
       answers 404, "never stored" (ADR-0014's table).
2. **Where a's rule lives.** a adds no rule. The count is F153's, read
   in the core (`blobs::not_on_device`, `application/status.rs`). The
   shell only renders words. This holds.
3. **Complexity.** a adds no file, no dependency and no second name.
   c would spread across document, sync, application, storage (the
   index migration) and shell. b would spread across sync, status and
   shell.
4. **The test that would catch a built wrong.** None is named yet. It
   would be a host test beside B172's in
   `keepclone-core/tests/application_sync.rs`. The fake answers 404
   for an address a note names. After several longest waits, the
   status is still off "synced" and the note is still listed. A
   second test: a too-large address on the attaching device does not
   hold that device's headline (ADR-0032 2026-09-26). Both run on the
   host.
5. **Docs, and going back.** For a, the gap needs one heading in
   `core/doc/architecture/attachments.md`: "A picture never stored
   holds 'synced' off for good". The reason is that a 404 cannot be
   told from "not yet" (ADR-0014 §6). The task result alone is not
   enough, because long-term knowledge leaves the task. Nothing needs
   undoing to go back. For c, going back would mean a note-format
   field that devices have already written.

**Verdict: accept a, as F153's step.** It costs nothing and breaks no
contract.

Conditions:
- F153 adds the 404 host test from answer 4, so that b or c later turns
  a test red instead of changing behaviour silently.
- The gap is written into `attachments.md`.
- The follow-up task weighs a server marker for the refused address
  against c. Its text drops "as B172 does".

### user (agent) 2026-10-09

1. **What the person sees under each option.**
   - **a.** Device B's headline reads "Your changes are on the server.
     Some pictures are not on this device yet." and never clears. The
     note is listed as "Not downloaded yet.", and its tile is a plain
     grey box. A 404 is not a stall, so F153's retry glyph and its
     "connection stopped" lines do not appear (F153 rows 4 and 9).
     Sync now changes nothing. Device A shows "Too large to upload"
     (`delivery_mark.dart`:31).
   - **b.** The same as a, then after N waits of 4 min the headline
     comes back and the tile reads "Not uploaded from another device".
     The count lives in memory, so this repeats after every app start.
   - **c.** After A's next record pass, B's tile says the picture was
     too large and B's headline comes back. The "Edited" time of the
     note moves on every device, because A wrote an edit.
2. **Can anything be lost or come back unasked?** Nothing is lost under
   any option, because the bytes never reached the server.
   - b can show "Not uploaded from another device" and then fill the
     picture in later, unasked.
   - c changes a note the person did not edit. Its "Edited" time moves,
     and so does its place wherever notes sort by that time.
   - A lost device leaves a counted for good under every option.
3. **Under a, is the state visible, and does the message say what to
   do?** The state is visible, but the message misleads. "Not on this
   device yet" promises that the picture will come, and it never will.
   Nothing says what helps: removing or replacing the picture on A, or
   removing it from the note on B. This is the case ADR-0032 r9 names:
   "a missing picture ... leaves the person with no reason and nothing
   to do". c gives the reason for the refused case, and that is the
   common case.
4. **Does an option ask something Keep never asks?**
   - a teaches the person that "yet" can mean "never".
   - b guesses without saying so.
   - c edits a note without asking.
   - Of the three, c's cost is the smallest and the easiest to explain.
5. **What Keep does.** Per the RFC, Keep shows a loading tile and has
   no headline to hold off. I believe Keep shrinks a photo before
   upload and so never refuses one as too large, but I could not
   verify this. a differs from Keep by keeping a headline off for
   good, with no way out. The person would not want that.

**Verdict: reject a as the answer.** a fails answer 3 for the refused
case, where c does not. a is fine as F153's interim step.

Favoured: **c**, as its own task right after F153. Conditions:
- The tile on the other device names the cause and what to do there,
  for example "Too large to upload from another device".
- The follow-up goes into the working milestone, not
  `--milestone none`. A headline that never clears is permanent for
  this person.
