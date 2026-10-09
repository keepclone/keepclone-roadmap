# Download pictures even while many uploads are waiting

# Abstract

A phone with pictures of its own waiting to go up brings down no
picture another device stored until all of its own are up, and none at
all while one of its uploads keeps failing. Example: on a 100 kbit/s
uplink, 20 photos of 1 MiB take about 28 minutes to go up (arithmetic,
not measured), and all that time a picture added on the laptop stays a
grey box in the note, and *Sync now* does not help. Once `F153` lands,
the sync screen can say of that picture that the laptop never uploaded
it and offer deleting it, while it sits on the server.

# Context

Found in `F150`'s execution (its `50-result.md`, "Findings to file",
`uploads_starve_downloads`). Re-read on main at `9f22fa4a`:

```yaml
core/crates/keepclone-sync/src/transfer.rs:
  1-3      "the free, then the uploads, then the downloads"
  77-90    TRANSFER_BUDGET_MILLIS = 30 s, checked after each call
  398-418  next_call: the next owed upload, and only when none is left,
           the next download
  645-661  after_upload: the budget spent ends the pass Completed, "the
           downloads left for a later pass"
  663-718  record_upload: BlobExchange::Ended (unreachable, 5xx, 429,
           401, 426) and BodyLost end the pass (AfterUpload::Ended)
           before any download
core/crates/keepclone-sync/src/http.rs:185-213: 429 and 5xx on a blob
  call are Ended(ServerUnavailable)
core/doc/architecture/attachments.md:
  471-475  "unreachable / 5xx / 429: the row stays pending, the pass ends"
  511-523  "leaves the rest to the next pass, in the same order: uploads
           first, since they are the only copy"
doc/adr/0014-attachments-as-content-addressed-blobs.md:353-359 (§8):
  what is named and not held is downloaded "behind anything being
  uploaded and anything a drawing is waiting on"
```

**Who sees it.** A picture a note shows is fetched by the drawing
itself, at once, beside the transfer (`AttachmentBytes`, parked on its
own call). The transfer matters when that fetch failed: the device was
offline when the note was drawn, or the account answered "not stored
yet" because the laptop had not uploaded it. A failed load stays in
Flutter's image cache, and the tile fills only when a transfer brings
the bytes and raises `AttachmentsArrived`
(`mobile/doc/architecture/pictures.md`, "A failed image load stays in
the cache"). Pictures no note on screen asked for, the full copy ADR-0014
§8 keeps for offline use, wait the same way. *Sync now* ends the
pictures' waits and makes a transfer due, and that transfer starts with
the uploads too.

**Two cases.**

- **A backlog.** Each pass sends uploads until its 30 s budget is
  spent, and the next starts with the uploads again. A download waits
  until no upload is owed: minutes on a slow uplink.
- **An upload that fails on every pass.** An upload that ends for the
  route or the server ends the pass before any download, and is the
  oldest owed next time. Cases: a 4 MiB photo on a 100 kbit/s uplink,
  cut by its grown bound after about 4 minutes on every pass (`B211`'s
  figures); a proxy or a server that answers a large `PUT` with a 5xx
  and serves `GET`s. No picture from another device then arrives for
  as long as the link stays.

**RFC008 makes it worse.** `F153` adds, by RFC008's answer, a status
list of pictures the account answered "not stored", and a sync-screen
line for their notes: "Not uploaded by the device that added it. If
that device is gone, delete the picture in the note." An address
leaves that list only when its bytes land or the account answers
deleted. A picture told "not stored" once, and uploaded by the laptop a
minute later, stays on the list for as long as this phone's uploads
hold the transfer, and the screen points the person at deleting a
picture the server holds.

**Google Keep** shows a picture added on another device when the note
is opened, whatever the phone still has to upload. Nothing a person
does there makes their own pending uploads hold it back.

Decided (preparation under a lead, 2026-10-09; each is a row in
`30-plan.md`, "Open to veto"):

- Decided: **an upload that ends for the route or the server ends that
  pass's uploads, not the pass.** The pass goes on to its downloads (a
  `GET` may work where a `PUT` stalls) and ends with that upload's
  outcome, unless a later call ends it with its own. The status reads
  as today: a transfer's failure is cleared only by a transfer that
  completes (ADR-0032, 2026-09-14), and how a cut upload reads is
  `B211`'s. A 401 or a 426 ends the pass at once, as today.
- Decided: **a drawing's own download is not changed.** It already goes
  out at once beside the transfer; the open question of letting a
  download a view shows jump the queue is closed by that.
- Decided: **the budget, the 5 s interval, the download order (wanted
  first, then the most recently updated note's) and the uploads' order
  (oldest first) do not change.**

# Open questions

- **H1, held for the maintainer: may a pass take turns between uploads
  and downloads?** Fixing the backlog changes ADR-0014 §8's "behind
  anything being uploaded", a record whose rationale holds preference
  claims (r13), so the change is the maintainer's. Options and the
  recommendation are in `30-plan.md`, "Held for the maintainer". If the
  answer is no, the second acceptance criterion and the ADR revision
  drop out, and the failing-upload half is built alone.

# Goal

An upload backlog, or one upload that keeps failing, does not keep the
pictures other devices stored from coming down, and an upload is still
never dropped or starved in turn.

# Acceptance Criteria

- A pass whose upload ends unreachable, in a 5xx or a 429, or with its
  body lost, and which owes a download, makes that download in the same
  pass. The upload stays owed, and the transfer reads as failed as it
  does today. Red at the base.
- With more uploads owed than one budget carries and a download owed,
  the download is made in the first pass, and every pass still sends an
  upload first. Red at the base. (On H1's answer.)
- A picture the account answered "not stored", whose bytes then reach
  the account, comes off `F153`'s list of such pictures in the first
  pass after its wait ends, whatever this device has to upload. Red at
  the base. (On H1's answer; with no, only behind a failing upload.)
- `core/doc/architecture/attachments.md` states the order and what a
  failed upload ends; ADR-0014 carries a revision entry for §8 (on H1's
  answer).
- The core gate in `core/CLAUDE.md` is clean. No message, binding,
  migration or shell change.

# Evidence

- `F150`'s `50-result.md`, "Findings to file"
  (`uploads_starve_downloads`)
- At main `9f22fa4a`: `core/crates/keepclone-sync/src/transfer.rs:1-3,
  77-90, 398-418, 645-718`; `http.rs:185-213`;
  `core/crates/keepclone-core/src/application/calls.rs:146-148, 211-224`
  (a drawing's download is parked on its own call);
  `core/doc/architecture/attachments.md:471-475, 511-523`;
  `mobile/doc/architecture/pictures.md`, "A failed image load stays in
  the cache"; ADR-0014 §8 (lines 353-359); ADR-0032's 2026-09-14
  revision (a transfer's failure)
- `B211`'s abstract: a 4 MiB photo on a 100 kbit/s uplink is cut after
  about 4 minutes, on every pass
- RFC008 (accepted, option a) and `F153`'s `30-plan.md`, "RFC008's
  answer", R1-R2
- Depends on `F150` (done): the stepped pass and its 30 s budget
