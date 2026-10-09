# F153 plan

## Open to veto

Prepared under a lead at `2c8dc2aa`, with no maintainer in the
session, against main plus what `B149`'s and `B172`'s plans say they
add (below).
Each row is the default taken; the task follows it unless the
maintainer says otherwise. The words are the maintainer's to pick from
the frames the executor draws (Checklist step 9); the rows give the
words to draw.

| # | Default taken | Why | The alternative |
| --- | --- | --- | --- |
| 1 | The headline, the tooltip and the semantics value, healthy and idle with nothing owed and a picture that can still arrive not on this device: **"Your changes are on the server. Some pictures are not on this device yet."** | Answers the two questions in their order (r9) without the word "synced", which the revision keeps for both-yes; no number, so the tooltip says one fact and the screen line says how many | "Pictures are still coming to this device"; or the count in the headline ("19 pictures are not on this device yet") |
| 2 | Its glyph: `Icons.cloud_download_outlined`, calm, **not pulsing** | The app bar already shares one arrow between "waiting" and "going out" with the pulse telling them apart (`sync_status_action.dart:95-100`); the down arrow does the same for pictures. ADR-0032's table asks only "not the check" | `Icons.cloud_queue` (the plain cloud, today's "nothing read yet") or `Icons.cloud_sync_outlined` |
| 3 | Order: anything owed outward wins (the up arrow and "… waiting to be sent"); the picture headline only when nothing is owed; activity (downloading, uploading) wins over both as today | r9's order: question 1 first | The picture headline whenever pictures are missing |
| 4 | The picture line on the sync screen, under the outbound line, word for word: the count as today ("1 picture is not on this device yet." / "**N** pictures are not on this device yet."), falling as pictures land; **and only while a missing picture's download failed and the device is not offline**, two more lines: **"The connection stopped while they were downloading. They will download when the connection is better."** and **"Tried just now."** / **"Tried 5 minutes ago."** (`relativeTime`) | The maintainer's own example sentences. Offline, the headline already says why; with no failure, the falling count is the proof the decision asks for | "Downloading pictures: 7 of 19" with the total remembered by the screen while it is open (a screen-local number, as the countdown is, §7); the status carries no total and a new picture would move it |
| 5 | A section **"Pictures not on this device yet"**, after *Pictures waiting to go out* and before *What is set aside*: one card per note, titled as the owed cards are (`recordTitleFor`), sentence **"Not downloaded yet."**, with *Open note*. A trashed note is listed, as the owed list lists one | `where_to_look`; mirrors the owed section and its tile words ("Not uploaded yet"); the transfer fetches a trashed note's pictures too | One card per note saying whether its download failed; that needs the note-to-picture link on the status |
| 6 | A picture that can never arrive is not missing. `B172` (lands first) leaves out an address `deleted_on_account` with no bytes here; this task adds one whose bytes did not hash (`refused_blobs`, for the session, as the tile's broken glyph is): neither is counted, names a note or holds the headline. A picture the account answers "not stored yet" (404) stays counted: H2 | ADR-0032 r2026-10-06: "A picture that can never arrive stays the tile's to say"; `B172`'s row 6 leaves the mismatch to this task. A 404 cannot be told from "not yet" (ADR-0014 §6) | Count a mismatch too, as `B172` leaves it: the headline then stays off the check for the session over a picture whose tile already says it cannot be displayed |
| 7 | `Status` gains three fields: `notes_with_pictures_not_on_device: Vec<String>` (note ids, note-id order), `stalled_pictures: Vec<String>` (addresses still named and not on this device whose download stalled, address order) and `last_stall_at: Option<i64>` (when the latest of them stalled). Off every axis | §7 and r8: ids and one instant that move when a picture stalls, lands or goes, never with the clock. One instant is all the line says; the tile needs the addresses | A `StalledPicture { hash, last_tried_at }` per picture; nothing reads a time per picture |
| 8 | The retry is a new command, **`TryPictureAgain { hash }` → `Done`**: it ends that one picture's waits (a stall's and a 404's), keeping their length, as `SyncNow` does for all (`B114`). The tile then evicts its image and draws again, so its `AttachmentBytes` goes out at once as a parked call of its own | Reuses the drawing's download, which is already "ahead of the others" and at once; no new reply shape; the length kept means a picture that fails again waits twice as long for the schedule, as `B114` decided | `AttachmentBytes { hash, asked_by_person }`, one round trip, but an existing command's shape changes and the tile's image path forks |
| 9 | The retry glyph is drawn **on the note's own tiles only** (a tile that has a tap, the editor's): `Icons.refresh`, centred as the broken glyph is, colours as `_Broken`'s. On such a tile a tap anywhere tries the picture again instead of opening the viewer. Semantics: button, label **"Image did not download, try again"**. Cards keep the plain box. While a try is out the tile shows the plain box | `one_picture` says "on its grey box in the note"; a card's collage takes no tap; a viewer of a grey box shows nothing; Keep's tile retries on tap | The glyph on cards too, with the tap still opening the note |
| 10 | A drawing's download that lands bytes raises `AttachmentsArrived { hashes: [hash] }`, as a pass that lands them does (no shape change) | Folded-in finding: today only a transfer raises it (`transfer.rs`:207, `calls.rs`:326-333), so after a retry from the editor the card behind it keeps its failed load for the life of the process (`pictures.md`, "A failed image load stays in the cache") | The tile announces the arrival in the shell; but each route mounts its own `PictureArrivals`, so the list's never hears |
| 11 | *Sync now* shows busy (the spinner it shows today, in its place) **while the status reports activity** (healthy and not idle, the icon's pulse rule) **and from a tap until its record pass ends, as built**; never because a scheduled pass is in flight | The decision ties busy to the icon's pulse; the tap's own spinner is kept so a tap is seen, and `golden_path_check.py`'s `step_sync` settles on it | Activity alone: a tap with nothing to move shows nothing, and the golden-path script's settle rule must change |
| 12 | Uploads get no retry glyph: the tile keeps "Not uploaded yet", the note stays under *Pictures waiting to go out*, and *Sync now* is the retry. A slow upload that reads "Offline" stays so until `B211` | An upload's wait is short (2 s to 4 min) and *Sync now* already sends a transfer at once; how a cut upload reads is `B211`'s open question | The same glyph on an owed picture's tile |
| 13 | The stall's time is kept on the stall's own entry in `stalled_blobs`, written when the stall is recorded; in memory, as the wait is, so a restarted app shows no failure until one happens again | `ask_again_at - waited_millis` is not it: *Sync now* moves `ask_again_at`. In memory because the wait is (`attachments.md`, the stall trap) | A column on the blob row (a migration, 0012) |
| 14 | ADR-0032: only `built`/`built_note` and its `doc/adr/README.md` row move, as `B114` and `B149` moved them; the decision, revisions and table stay as written. **Held below** because an ADR edit is the maintainer's | Nothing decided changes; every default above sits inside the 2026-10-06 revision | — |

## Held for the maintainer

**H1. May the task rewrite ADR-0032's `built_note` (and `built`)?**
Nothing in the decision changes; only the record of what is built. The
note today names this task's parts as unbuilt; after it (and `B149`)
they are built. Proposed, as the executor finds the tree:

```yaml
built: full
# built_note removed
```

or, if anything else of the record is still unbuilt when the task
ends (the executor checks; `mobile/doc/architecture/sync.md` names a
full account's storage bar as not drawn, `F123`):

```yaml
built: partial
built_note: >-
  <only the parts still unbuilt, each with its task id>
```

Example of what changes for a reader: `cairn adr list` stops showing
ADR-0032 as partly built over this task. Recommendation: allow it, as
the lead allowed `B114` and `B149` the same edit; the record otherwise
says something false the day this lands.

**H2, answered 2026-10-09 by RFC008: option (a), with "says so" folded
in; see "RFC008's answer" below. The question as it was put:**

**H2. A picture that never reaches the account keeps every other device
off "Everything is synced", for good.** ADR-0032 r2026-10-06 says no
surface says "synced" while a picture is missing, and that a picture
that can never arrive must not hold that off. ADR-0014 §6 says a 404 is
"not yet, never gone", so a device cannot tell a picture still on its
way from one that will never come. Two ordinary cases never come:

```yaml
example: phone A attaches a 30 MB photo; the server refuses it as too
  large (413). A marks it "Too large to upload" on its tile and says
  nothing more. Phone B syncs the note, asks for the picture, is told
  404 for ever. B's sync screen then reads "Your changes are on the
  server. Some pictures are not on this device yet." and never again
  "Everything is synced"; the note's tile on B is a plain grey box.
also: A is lost or wiped before its picture went up.
```

Options:

| | What B shows | Cost |
| --- | --- | --- |
| a | As above: counted, the note listed, a plain box. True as far as B knows | B never says "synced" while that note keeps the picture |
| b | After the 404 wait has reached its longest (4 min) some number of times, B stops counting it and the box says "Not uploaded from another device" | A guess: a slow uploader behind it would be dropped from the headline too early; changes ADR-0014 §6's reading |
| c | The attaching device writes "refused as too large" into the note's entry for that picture, so every device reads it and leaves it out, as `B172` does for a deletion | A note-format change (ADR-0034's entry) and its own task; covers too-large, not a lost device |

Recommendation: **(a) in this task**, since it says nothing false and
needs no new rule, and file (c) as a task of its own for the
maintainer to place; (b) only if a lost device turns out to matter.
The executor builds (a) unless the maintainer says otherwise; nothing
in the plan's shape depends on the answer.

## RFC008's answer (added 2026-10-09, after the host gates were green)

The maintainer chose (a) and folded in what the user review found
wrong with it: "not on this device yet" promises a picture that may
never come and offers no way out. A lost device, the ordinary case,
has no other answer: the server cannot know which pictures a note
names. (b), (c) and the server marker (d) are not built and not filed.

```yaml
R1 core: the status names the pictures the account answered "not
   stored" and that have not arrived, by address in address order,
   beside stalled_pictures and in memory as it is. The transfer
   already knows them: wanted_blobs holds a Wait with waited_millis
   above 0 only after Downloaded::NotYetStored. A picture leaves the
   list when its bytes land, the account answers deleted, or no note
   names it. A message change, inside F153's message slot.
R2 shell: the sync screen's line for a note holding such a picture
   says the device that added the picture has not uploaded it, and
   that if that device is gone, deleting the picture in the note is
   the way out. Proposed words, for the frames: "Not uploaded by the
   device that added it. If that device is gone, delete the picture
   in the note." A note with a stalled picture keeps the stall's line.
R3 the way out: the grey tile in the editor opens the viewer
   (_openPicture), whose Delete removes the picture. A widget test
   pins it for a picture with no bytes here; if the viewer refuses a
   picture with no bytes, that is fixed here.
R4 tests: a host test beside B172's in
   keepclone-core/tests/application_sync.rs - the fake answers 404 for
   an address a note names; after several longest waits the status is
   still off "synced", the note is listed and the address is in R1's
   list; a test that a too-large address on the attaching device does
   not hold that device's headline (ADR-0032 2026-09-26).
R5 docs: core/doc/architecture/attachments.md gains the heading "A
   picture never stored keeps 'synced' off for good", saying why (a
   404 cannot be told from "not yet", ADR-0014 §6) and what the person
   is told; application-api.md names R1's field.
R6 frames: R2's line is drawn with the other sync-screen states for
   the maintainer to pick the words.
```

Boundaries stay: no 404 is reclassified; `wait_longer`, `wanted_blobs`
and ADR-0014 §6's "not yet" are read, not changed.

Defaults the executor took for R1-R6, open to veto:

| # | Default taken | Why | The alternative |
| --- | --- | --- | --- |
| R-a | (lead's decision 2026-10-09, not reviewed) `Status` carries the **notes**, `notes_with_pictures_not_stored: Vec<String>` (note-id order), not the addresses R1 names; the engine's answer keeps the addresses (`BlobsNotOnDevice::not_stored`) | R2's only reader is the card per note, and the status carries no note-to-picture link; addresses alone could not say which card | Both on the status: addresses (nothing reads them) and the notes |
| R-b | "Not stored" is a wait that has grown (a 404, or another refusal the download reads as one, both `wait_longer`) on a picture that has not stalled; a note naming any stalled picture is left out, whatever else it names | R2: "A note with a stalled picture keeps the stall's line"; a stall shows the server holds that picture | A picture-level rule only, so a note with one of each says "not uploaded" |
| R-c | (lead's decision 2026-10-09, not reviewed) A trashed note stays listed; its card says "Not uploaded by the device that added it. The note is in the trash: restore it and delete the picture, or delete the note forever." The untrashed card keeps R2's words | A trashed note's editor is read-only, so "delete the picture in the note" cannot be done there (review round 1) | Leave trashed notes out of the list, as the too-large list does |
| R-f | (lead's decision 2026-10-09, not reviewed) `Status.trashed_notes_with_pictures_not_stored` (note-id order) says which not-stored notes are in the trash, read by key from their index entries (`Account::trashed_among`), the open note from its session, and nothing while no note is not stored. **The Boundary "the status reads no note it does not read today" is waived for this one read.** A message change; bindings regenerated | The shell reads no note on the sync screen, so only the core can say a note is in the trash | A view of the trash opened by the sync screen; or one sentence for both cases |
| R-d | The tile draws nothing new for a not-stored picture: the plain box, which opens the viewer | The same answer comes for a picture on its way; R3 asks only that the viewer's Delete is reached | A glyph or a sentence on the tile |
| R-e | R4's 404 test is the one in `application_transfer.rs` (where the stall helpers are), extended; the too-large test is in `application_sync.rs` beside the too-large tests | The 404 test already existed there | Move it to `application_sync.rs` |

## Assumptions about `B149` and `B172` (re-check once they land)

This plan is written against main at `2c8dc2aa` plus what `B149`'s and
`B172`'s `30-plan.md` say they add. **Rebase onto both** (`B149`
rebases onto `B099`) before the first edit, and check:

```yaml
A1: a transfer pass whose download stalls ends Completed, and the
    status after it is neither is_offline nor last_attempt_failed, so
    a stall reads healthy and this task's headline and line show
A2: the stall's mark is still stalled_blobs (B149's row 2: no new
    field, outcome or message); this task adds the time to it
A3: a drawing's AttachmentBytes inside the put-off still answers
    Offline with no request (B149's row 5); TryPictureAgain ending the
    wait is what lets the tile's next ask go out
A4: B149 dropped "a stall still reads as offline (B149)" from
    ADR-0032's built_note; the rest of the note is this task's
A5: B149's tests sit in keepclone-core/tests/application_transfer.rs
    beside the stall helper, and keepclone-sync/tests/attachments.rs's
    stall tests; this task's go beside them
B1: blobs::not_on_device leaves out deleted_not_held, removed from its
    finished `missing` set in one place, the query and read_apart
    unchanged (B172's rows 1-2); this task's note list and stalled
    list are read off that same filtered set
B2: refused_blobs (bytes that did not hash) and 404'd addresses are
    still counted after B172 (its row 6); this task leaves out the
    first (row 6) and keeps the second (H2)
B3: a drawing's download answer restates the status in calls.rs's
    Waiting::Bytes arm (B172's row 3); this task adds the arrival event
    there, before the status in the fixed order (views, open note,
    arrivals, status)
B4: B172's tests sit in application_sync.rs ("a picture the account
    deleted") and attachments.rs's pin test, whose walk reference
    leaves out deleted_not_held; S3 extends that reference to notes
```

A broken one is a line in `40-log.md`; one that moves a default above
comes back to the lead.

## Analysis

What happens at `2c8dc2aa`:

```yaml
headline: sync_words.dart:260-271 _healthySentence - idle, nothing
  queued, flag clear -> "Everything is synced"; never reads
  attachmentsNotOnDevice
glyph: sync_status_action.dart:88-106 _glyphFor - idle, flag clear ->
  cloud_done_outlined
picture line: sync_screen.dart:143,159 picturesNotOnDevice(count),
  sync_words.dart:121-125; the count alone
owed section: sync_screen.dart:104-114 + widgets/pictures_owed_section.dart,
  notes from Status.notes_with_pictures_owed, cards via RowCard and
  OpenNoteButton (widgets/row_card.dart)
button: sync_screen.dart:289-334 _SyncNowButton - its own _syncing,
  from the tap until presence.syncNow() resolves (the record pass's
  end, mobile sync.md "Sync now resolves on the schedule")
the count: status.rs:121-123 -> account/attachments.rs:499 ->
  engine.rs:986-995 -> blobs.rs:663-697 not_on_device: one query over
  note_index_addresses with each row's record_id, plus the notes read
  apart; returns the number of distinct addresses with no bytes. At
  2c8dc2aa it reads no blob row's state; after B172 it leaves out
  deleted_not_held (B1). It never reads refused_blobs
stall mark: engine.rs:447-454 (wanted_blobs, stalled_blobs,
  refused_blobs, in memory); transfer.rs:841-856 put_off_stalled
  writes Wait { ask_again_at, waited_millis }; transfer.rs:868-874
  end_picture_waits (B114), what SyncNow calls (record.rs:106-114)
drawing: Command::AttachmentBytes, parked (session.rs:659-666 parks,
  calls.rs:146, calls.rs:326-333 answered); download_start
  (transfer.rs:559-586) answers a stalled address without a request;
  a landed download raises no AttachmentsArrived (only
  application/transfer.rs:207 does)
tile: attachment_tile.dart:47-85 - Semantics 'Image'/'Open image', the
  tap opens the viewer where onTap is set (the editor); _Placeholder
  :167-187, _Broken :199-237 is the glyph pattern; PictureSource
  carries a StatusPresence (picture_source.dart), and
  PictureMarkBuilder (delivery_mark.dart) is the precedent for a tile
  listening to it only while it matters
failed loads: a failed BlobImage load stays in the ImageCache; only
  RedrawnOnArrival (picture_arrivals.dart) evicts and re-keys
  (mobile pictures.md, trap)
```

The status is restated after every writing command, a keystroke
included (`application-api.md`, the count's trap). So whatever this
task adds to `Status` must come from the query the count already runs
and from the engine's memory, never from a note decode or a second
walk.

## Implementation Strategy

1. **Core, the picture set.** `not_on_device` answers, from its one
   query and the notes read apart, the addresses not on this device
   and the notes naming each, leaving out `deleted_not_held` as
   `B172` made it do; the engine leaves out `refused_blobs` (row 6).
   `B172`'s query and its one filter on the finished set stay as they
   are. The count, the note list and the stalled list are
   read off that one answer. Shape is the executor's (a small struct
   returned in place of the `usize`).
2. **Core, the stall's time.** `put_off_stalled` records when the stall
   was written; `end_picture_waits` leaves it. The engine answers the
   stalled addresses and the latest time among those still missing.
3. **Core, the status.** `Status` gains rows 7's three fields, filled
   in `status_over` (`status.rs`); `attachments_not_on_device` follows
   row 6's rule. Doc comments say what each is and that none moves an
   axis.
4. **Core, the retry.** `Command::TryPictureAgain { hash }`: a string
   that is not an address is refused as `AttachmentBytes` refuses one;
   otherwise the engine ends that address's waits (both maps, length
   kept) and answers `Done`. Routed in the open phase as
   `AttachmentBytes` is, not parked.
5. **Core, the arrival.** A drawing's download that stores bytes raises
   `AttachmentsArrived { hashes: [hash] }` with its answer (row 10).
6. **Bindings.** Regenerate (toolbox rows, below); the Dart extension
   method `tryPictureAgain(hash)` beside `attachmentBytes` in
   `lib/core/core_editor.dart`; the fake core answers it.
7. **Shell, the words and glyph.** `sync_words.dart`: the healthy idle
   case for missing pictures (rows 1, 3), the reason and tried lines
   (row 4), the section heading and card sentence (row 5).
   `sync_status_action.dart`: the glyph (row 2).
8. **Shell, the screen.** The picture lines in `_Summary`; the new
   section (a widget beside `pictures_owed_section.dart`); the button
   (row 11), reading the presence's status.
9. **Shell, the tile.** Where the tile has a tap and its address is in
   `stalled_pictures`, it listens to the presence (as
   `PictureMarkBuilder` does, only while the picture is not drawn) and
   draws the retry glyph; a tap sends `tryPictureAgain`, then evicts
   and re-keys its image as `RedrawnOnArrival` does, showing the plain
   box until the load answers. A refused try is logged and the glyph
   stays.
10. Docs, listed under Files; tests for the claims below; frames;
    emulator.

Rejected on the way:

- **A new `Failure` for a stalled drawing** (`B149` left the tile's
  refusal to this task). The status already says which pictures
  stalled, for the screen; a second source on the tile could disagree
  with it. The drawing keeps answering `Offline`.
- **The retry through the transfer** (end the wait, make a transfer
  due). On a slow link a transfer is usually out for up to 2 min; the
  tapped picture would wait behind it, not go "at once".
- **A count of stalled pictures, or a time per picture, on the
  status.** Nothing reads them (row 7).
- **A per-note "failed" flag on the cards.** Needs which note names
  which stalled address on the status; the line already says it once.

## Claims the tests must prove

The executor picks the mechanism and the mutation for each; each must
fail when what it guards is broken.

```yaml
sync and core picture set (keepclone-sync/tests/attachments.rs;
keepclone-core/tests/attachments.rs's pin test, B172's):
  S1: a note naming only a deleted-not-held address is not listed;
      B172's count claims still hold on the new answer
  S2: an address whose bytes did not hash is not counted, and names no
      note, for the rest of the process; a 404'd address is counted and
      its note listed (H2's (a))
  S3: the answer names each note naming a missing address once, the
      open note read from the kept copy, a note the index misses
      included; it agrees with a walk of every note (the pin test's
      walk reference, extended to notes)
  S4: a stalled download's time is the clock after the call, a second
      stall moves it, Sync now's end_picture_waits does not, and a
      landed download takes the address off the stalled list
  S5: ending one address's waits asks for it on the next drawing and
      leaves every other stalled address put off; the length is kept,
      so it stalls again into twice the wait
core (keepclone-core/tests, beside B149's stall helper):
  C1: healthy, nothing owed, pictures missing -> Status names their
      notes and the count; with one stalled, stalled_pictures names it
      and last_stall_at is its time; none of the three moves health,
      loudness, remedy, severity or queued
  C2: TryPictureAgain on a picture inside its stall wait, then
      AttachmentBytes -> a request goes out; AttachmentBytes alone
      inside the wait sends none; a scheduled transfer still skips the
      other stalled pictures
  C3: TryPictureAgain with a string that is not an address is refused
      and ends no wait; on an address with no wait it answers Done
  C4: a drawing's download that lands bytes raises AttachmentsArrived
      naming that hash; one that fails raises none
  C5: a keystroke in an open note with pictures missing decodes no
      note row (application_index.rs's guard holds with the new
      fields)
mobile (test/sync, test/notes/pictures):
  M1: online, nothing owed, pictures missing -> headline, tooltip and
      semantics value are row 1's sentence and the glyph row 2's; the
      same with none missing -> "Everything is synced" and the check;
      owed work with pictures missing -> the outbound sentence (row 3)
  M2: the picture line shows the reason, help and tried lines only
      while stalled_pictures is non-empty and the device is not
      offline; the count line follows the count
  M3: the section lists one card per note; Open note opens that note
  M4: the button is a spinner while the status is healthy and active,
      a button while idle, and a spinner from a tap until syncNow
      resolves; a scheduled pass in flight with an idle status shows
      the button
  M5: a note's tile whose address is in stalled_pictures draws the
      glyph with row 9's label; a card's tile does not; a tap sends
      TryPictureAgain for that hash and loads the bytes again, with no
      glyph while the try is out
```

## Files to Modify

```yaml
core/crates/keepclone-sync/src/blobs.rs:
  not_on_device - the answer gains the notes (B172's filter kept)
core/crates/keepclone-sync/src/engine.rs:
  attachments_not_on_device's answer and refused_blobs; the stalled
  list and its time
core/crates/keepclone-sync/src/transfer.rs:
  Wait or the stall entry gains its time (put_off_stalled); an
  end_picture_wait(address) beside end_picture_waits; the doc comments
  that say the tile's retry is not built
core/crates/keepclone-sync/src/lib.rs: re-exports, if a type is added
core/crates/keepclone-core/src/account/attachments.rs:
  the forwards (attachments_not_on_device's answer, the stalled list,
  end_picture_wait)
core/crates/keepclone-core/src/application/messages.rs:
  Status's three fields, Command::TryPictureAgain, docs
core/crates/keepclone-core/src/application/status.rs: status_over
core/crates/keepclone-core/src/application/session.rs:
  route TryPictureAgain in the open phase
core/crates/keepclone-core/src/application/calls.rs:
  the drawing's landed download raises AttachmentsArrived (row 10)
core/crates/keepclone-core/src/application/<dispatch file>:
  TryPictureAgain's handler, where AttachmentBytes is dispatched
core/bindings/flutter/** and mobile/packages/keepclone_core/lib/src/rust/**:
  regenerated, never hand-edited
core/crates/keepclone-sync/tests/attachments.rs: S2, S4, S5
core/crates/keepclone-core/tests/attachments.rs: S1, S3 (B172's pin
  test and its walk reference)
core/crates/keepclone-core/tests/application_transfer.rs: C1-C4
core/crates/keepclone-core/tests/application_index.rs: C5, if the
  guard there does not already cover it
mobile/lib/core/core_editor.dart: tryPictureAgain
mobile/test/support/fake_core_client.dart: answers it
mobile/lib/sync/sync_words.dart: rows 1, 3, 4, 5
mobile/lib/sync/widgets/sync_status_action.dart: row 2
mobile/lib/sync/sync_screen.dart: the picture lines, the section, the
  button (row 11)
mobile/lib/sync/widgets/pictures_missing_section.dart: new, beside
  pictures_owed_section.dart
mobile/lib/notes/pictures/attachment_tile.dart: row 9
mobile/test/sync/status_fixture.dart: the three fields
mobile/test/sync/*_test.dart, mobile/test/notes/pictures/*_test.dart: M1-M5
core/doc/architecture/application-api.md:
  the vocabulary (TryPictureAgain), "The status" (the fields, the
  rule for a picture that can never arrive), the count's trap if its
  claim moves
core/doc/architecture/attachments.md:
  the facade's surface (attachments_not_on_device's answer), a
  sentence on a picture whose bytes did not match beside B172's on a
  deleted one, the stall trap's last paragraph ("The same revision's retry
  on the picture's tile is not built")
mobile/doc/architecture/sync.md:
  "What the core answers", "The spinner waits for the record pass"
  (its last sentence names F153), the owed-section page's neighbour
  for the new section, the headline table (about :560-576)
mobile/doc/architecture/pictures.md:
  "A tile, and what it shows" (the retry glyph row and the tap)
doc/adr/0032-what-the-app-says-about-sync.md: built/built_note only,
  on H1's answer
doc/adr/README.md: ADR-0032's row, the same
```

No other file. No migration (row 13). Nothing under `backend/` or
`frontend/`.

## Task Checklist

1. Rebase onto `B172` and `B149` once both have landed; check A1-A5,
   B1-B4 and the tree assumptions below; log any that broke.
2. Core picture set and its rule (S1-S3), red first where the base
   differs (S2, S3).
3. The stall's time and one address's wait (S4, S5).
4. `Status` fields and `TryPictureAgain` (C1-C3), the arrival (C4),
   the keystroke guard (C5).
5. Regenerate the bindings; the Dart method and the fake.
6. Shell words, glyph, screen, section, button (M1-M4).
7. The tile's glyph and retry (M5).
8. Docs as listed; grep `core/doc`, `mobile/doc`, `doc/` and the
   comments for "F153", "not built", "tile's retry" and "Everything is
   synced" for any sentence the change made false.
9. **Frames for the maintainer.** A throwaway widget test over the real
   `SyncScreen`, the app bar's action and a note's tile on the fake
   core, as `F143`'s and `B110`'s were drawn, not committed, into
   `artifacts-<short sha>/` in the task directory: (a) healthy,
   nothing owed, 19 missing, none failed; (b) the same with failures,
   tried 5 minutes ago; (c) offline with pictures missing; (d) owed
   work with pictures missing; (e) the editor's tile with the retry
   glyph on Default and on a coloured note (Fog), light and dark;
   (a) and (e) also at the largest system font scale. The paths go in
   `50-result.md` beside the words they show.
10. Gates; then the emulator step.

## Boundaries

- **No axis moves for a missing picture.** `health_of`, `loudness_of`,
  `remedy_of`, `severity_of`, `queued`, `has_undelivered_work` and the
  badge (`_OwedMark`) read none of the new fields.
- **`B149`'s and `B114`'s rules stay**: how a stall ends a pass,
  `put_off_stalled`'s lengths, `FIRST_STALL_WAIT_MILLIS`,
  `LONGEST_STALL_WAIT_MILLIS`, `end_picture_waits`' effect on the
  waits, `SyncNow`'s handler. This task adds a time beside the wait
  and one address's ending; it changes no length.
- **The drawing's answers stay**: `download_start`'s put-off and the
  `Offline` refusal (rejected above). Only the arrival event is added.
- **`TRANSFER_BUDGET_MILLIS`, the download order and how many
  downloads go at once are not touched** (`B166`, `B178`).
- **Uploads**: no change to `record_upload`, the upload's waits, the
  owed list, `delivery_mark.dart` or how a cut upload reads (`B211`).
- **The status reads no note it does not read today**: no second walk,
  no decode, no `note_index.rs` change (`T093`'s).
- **No `Status` number moves with the clock** (§7): no countdown, no
  "seconds since".
- **The card's collage stays inert**: the card's tile draws no glyph and
  takes no tap (row 9).
- **ADR-0032's prose, revisions and table stay as written**; its
  `built`/`built_note` move only on H1.
- Not `application-api.md`'s cost table (`T093`) or its
  refused-transfer paragraph (`B099`).
- **`B172`'s rule stays as it lands**: `deleted_not_held`, its one
  filter on the finished set, the `CROSS JOIN` and `read_apart` as
  `T092` measured them; the restate in the `Waiting::Bytes` arm.
- **No 404 is reclassified** (H2): `wait_longer`, `wanted_blobs` and
  ADR-0014 §6's "not yet" stay.

## Definition of done

Product checks the paths imply (`doc/toolbox.md`):

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate 2>&1 | grep 'randomly pick one' | …
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
cairn adr check
```

`core/doc/architecture/bindings.md` says whether a message change also
asks for the wasm build (`wasm-pack build bindings/wasm …`); the
executor reads it and runs that row if it does.

**The emulator step**, the acceptance criterion's, through the rows
"`cd core && cargo ndk -t arm64-v8a -t x86_64 -o <jniLibs> build
--release -p keepclone-flutter`", "`cd mobile && fvm flutter build apk
--debug`", "The shell on the emulator, against the packed release
library" and "Driving the emulator by hand", with a stack of its own
(`backend/README.md`). The link shaped as `B169`'s result says (`tc` on
`eth0` under `adb root`). A fresh join owing many pictures; read and
frame: the headline (not "Offline", not "Everything is synced"), the
count falling, the section; open a note from it; a tile that stalled
shows the glyph; tap it and see the request go (the tile fills, or the
log says the call went). Then lift the shaping and see "Everything is
synced" once every picture is here.

**Device.** The emulator is needed and enough: `B169` reproduced the
stalls there and every surface here is on screen. No phone is needed;
the task can finish without one. The frames (step 9) cover the states
the emulator cannot be held in (offline with pictures missing, a
coloured note at large font).

**Message change.** Yes: `Status` gains three fields and `Command`
gains `TryPictureAgain`; the bindings are regenerated. It lands alone
in the message slot, after `B172` and `B149` (neither changes a
message). **No migration.**

Assumptions about the tree at `2c8dc2aa`, to check before the first
edit:

- `blobs::not_on_device` is the count's only source, and its query
  already reads each address's `record_id`.
- `stalled_blobs` is written only by `put_off_stalled` and cleared only
  on a landed or deleted download (`transfer.rs:786-795`).
- A drawing's download records nothing in `SyncState` and raises no
  event but `deletion_learnt`'s (`calls.rs:326-333`).
- Nothing outside the sync slice and its tests reads
  `Status.attachmentsNotOnDevice` (`mobile/lib`, `mobile/tool`).
- `golden_path_check.py`'s `step_sync` makes its pictures on the device
  it checks, so "Everything is synced" still comes; and it settles on
  the tap's spinner, which row 11 keeps.
- `fixtures/golden-path.json` carries no `Status`, so a new field does
  not break its replay.

## Risks

- **The retry cannot succeed on the link that stalled it.** Without
  `B166` a 2-minute bound still cuts a large picture at 160 kbit/s, so
  the tap stalls again and "Tried just now" is what the person sees.
  That is the decided proof the tap was honoured, not a defect; the
  emulator step records which it was.
- **A retry and a transfer fetch the same picture at once.** Ending the
  wait lets the next transfer ask too, beside the tile's call
  (`B169`'s concurrency, `B178`'s subject). Shows as two GETs for one
  hash; not fixed here, logged if seen.
- **The tile's own image flashes** when its own landed download raises
  the arrival that re-keys it (row 10). What would show it: the box
  between the picture and the picture again in M5 or on the emulator;
  the executor keeps a tile that already drew from loading again.
- **`notes_with_pictures_not_on_device` is long on a first join** (one
  id per note with a picture). The section is a lazy sliver; the status
  restates it by value. C5 and the keystroke guard are what show a cost.
- **A restart forgets every failure** (row 13): the line and the glyph
  come back only after the next stall.
- **The busy button blocks a tap while pictures land fast**: on a quick
  link the activity floor can hold the spinner through a whole first
  download. Decided ("a tap joins only a pass with nothing to move");
  the tile's retry stays available.

## Shared with other tasks

```yaml
B149 (ready; lands first, F153 rebases onto it):
  transfer.rs downloaded()/download_step (B149) beside put_off_stalled
  and end_picture_waits (F153); attachments.md's stall trap and
  download paragraph; application-api.md "The status";
  application_transfer.rs and keepclone-sync attachments.rs tests;
  ADR-0032's built_note and its README row
B099 (in progress; under B149): attachments.md, application-api.md
  (the refused-transfer paragraph, which F153 stays out of),
  keepclone-sync attachments.rs
T093 (in progress): application-api.md's cost table and note_index.rs;
  F153 touches neither
B172 (ready; lands before F153, which rebases onto it): blobs.rs
  not_on_device (B172 the filter, F153 the answer's notes),
  calls.rs's Waiting::Bytes arm (B172 the restate, F153 the arrival),
  keepclone-core tests/attachments.rs's pin test, attachments.md "A
  picture the account deleted is drawn nowhere", application-api.md
  the count's trap
B211 (backlog): what a cut upload reads; F153 changes no upload path
B166, B178 (backlog): transfer.rs bounds and concurrency; untouched
```

## Noticed

- `Status.attachments_not_on_device` counts every picture the notes
  name on a device that keeps only what it draws (the browser, ADR-0014
  r13); no shell there yet (`F099`, v2.2).
