# B225 plan

## Open to veto

Prepared under a lead at main `6f0ea8a6`, read and not run, with no
maintainer in the session. Each row is the default taken; the task
follows it unless the maintainer says otherwise. Row 1 changes words
the maintainer picked from F153's frames.

| # | Default taken | Why | The alternative |
| --- | --- | --- | --- |
| 1 | **The card says what the device was told, with no age.** "Not on the server when this device last asked. If the device that added it is gone, delete the picture in the note." Trashed: "Not on the server when this device last asked. The note is in the trash: restore it and delete the picture, or delete the note forever." "This device", not "this phone": every other line of the sync screen says "this device" (lead, after review round 1) | True whenever it is read; RFC008's own rationale ("a device says only what it knows"); keeps RFC008's way out; a string change, easy to undo. Keep says less still: nothing | Keep RFC008's words and ask more often: false between asks, for up to four minutes, and offline for as long as it lasts. Add an age ("… asked, 3 minutes ago"): needs a per-note instant on `Status`, a message change and a binding regeneration |
| 2 | **Delete stays offered as RFC008 has it**, with no count of answers and no time first | The way to Delete (Open note, the tile, the viewer) asks the server again before the viewer opens (checklist step 2 pins it), so a picture on the server is drawn instead. `attachments.md` already rejects a count of waits | Offer it only after N answers or T minutes: a guess, and it hides the only way out from a person whose device is lost |
| 3 | **The sync screen asks nothing when it opens; the waits and the transfer stay** | Row 1 makes the words true without it. Through the transfer an ask still waits behind uploads until B165 lands | Opening the screen ends the not-stored pictures' waits: a new call or a scoped *Sync now*, for a line that is already true |
| 4 | **No `Status` field, message or command changes.** `notes_with_pictures_not_stored` keeps its name (it means "answered not stored"); only its doc comment changes, and the binding is regenerated for the doc it mirrors | Nothing new to carry | The per-note instant of row 1's alternative |
| 5 | **The core changes no code; it gains one pin test.** The first criterion of the filed task, "red at the base", is replaced: the core already reports only what it was told; the false part was the words | Dropping the mark when its wait runs out would need the status to republish on the clock, which ADR-0032 r8 forbids | The core drops the mark when the wait ends |
| 6 | **Frames, not a phone.** The two cards are drawn for the maintainer, light and dark, as F153's frames f and g were. No phone step | The change is two sentences and two pins on the host | An emulator run |

## Analysis

```yaml
the mark (core, not changed):
  keepclone-sync/src/engine.rs:1099 answered_not_stored: wanted_blobs
    wait with waited_millis > 0, no stall; said_of names the notes
  keepclone-sync/src/transfer.rs:963 wait_longer: set by every download
    answer read as "not yet" (404, and Refused)
  transfer.rs:915-958 downloaded: bytes remove the address from
    wanted_blobs, so the note leaves the list
  keepclone-core/src/application/status.rs:99-140: the two Status lists
the ask that the way to Delete makes (core, not changed):
  transfer.rs:678-722 download_start/want_download: only a stall puts a
    drawing off; a 404 wait does not
  keepclone-core/src/application/calls.rs:304-339 bytes/start_drawing:
    a drawing's download goes on its own call, beside the transfer
  attachments.md: a drawing's answer restates the status
the shell:
  mobile/lib/sync/sync_words.dart:166-200 the two sentences and
    pictureMissingSentenceFor; pictures_missing_section.dart draws them
  mobile/lib/notes/pictures/attachment_tile.dart:166-176 a tile loads
    ResizeImage(BlobImage(hash)); ResizeImage evicts a failed load
    (pictures.md trap), so a tile built anew asks the core again
  note_pictures_test.dart:652 a not-stored picture's tile opens the
    viewer, whose Delete removes it
```

## Implementation Strategy

1. Replace the two sentences (row 1) and their doc comments.
2. Pin that the way to Delete asks the server first: in the core, a
   drawing of a not-stored picture asks at once and its bytes take the
   note off the list; in the shell, opening the note asks again after
   an earlier failed load.
3. Make every doc and doc comment say the list is the last answer, not
   the server's present state.

Rejected on the way: rows 1-5's alternatives.

## Claims the tests must prove

The executor picks the mechanism and the mutation for each; each must
fail when what it guards is broken.

```yaml
W1 (mobile/test/sync/sync_words_test.dart and sync_screen_test.dart):
  the not-stored card and the trashed not-stored card say row 1's
  sentences; any other missing note says "Not downloaded yet.". The
  existing tests' names and pinned words change with them
S1 (mobile/test/notes/editor/note_pictures_test.dart):
  opening a note listed as not stored asks the core for its picture's
  bytes again, though a load of that picture already failed in this
  process; when that ask answers bytes, the tile draws the picture.
  Expected green at the base (a pin)
C1 (keepclone-core/tests/application_transfer.rs):
  a picture a drawing was told "not stored", whose bytes then reach the
  account, is fetched by the next drawing of it before its 404 wait
  has run out and while this device owes an upload that spends a
  pass's budget; the status restated with that answer lists its note
  neither as not stored nor as missing. Expected green at the base (a
  pin)
```

If S1 or C1 is red at the base, stop before changing code and report
to the lead: row 2 rests on them.

## Files to Modify

```yaml
mobile/lib/sync/sync_words.dart: pictureNotStoredSentence,
  pictureNotStoredInTrashSentence, their doc comments
mobile/lib/sync/widgets/pictures_missing_section.dart: the class doc
  (line 19) if it states the other device did not upload
mobile/test/sync/sync_words_test.dart, sync_screen_test.dart: W1
mobile/test/notes/editor/note_pictures_test.dart: S1 (its fake core
  may need to count asks and answer bytes on a later one)
core/crates/keepclone-core/tests/application_transfer.rs: C1
core/crates/keepclone-core/src/application/messages.rs: the doc of
  notes_with_pictures_not_stored (1513-1522); then the binding
  regenerated, which carries that doc into
  mobile/packages/keepclone_core/lib/src/rust/
core/crates/keepclone-core/src/account/attachments.rs:130, doc only
core/crates/keepclone-sync/tests/attachments.rs:1685, 1726, doc only
core/doc/architecture/attachments.md: "A picture never stored keeps
  "synced" off for good" (about 437-447): what the card says, that the
  list is the last answer, and that the way to Delete asks again. A
  heading stating that claim, with a trap block binding
  keepclone-sync/src/engine.rs and mobile/lib/sync/sync_words.dart
core/doc/architecture/application-api.md: the field's entry (about
  1661-1667)
mobile/doc/architecture/sync.md: the not_stored row (about 688-695)
  and the paragraph headed "A picture the server does not hold says
  who has it, and the way out" (about 713-726), heading included
mobile/doc/architecture/pictures.md: the RFC008 paragraph (about
  162-169) if it repeats the claim
```

No other file. Nothing under `keepclone-sync/src`, `keepclone-core/src`
except the two doc comments, `backend/`, `frontend/`.

## Task Checklist

1. Check the assumptions below against the tree; log any that broke.
2. S1 and C1 written, both green at the base, each seen to fail under
   a mutation of the premise it guards. If either is red, stop (above).
3. The two sentences and their doc comments (row 1); W1 updated.
4. The docs and doc comments listed. Then grep `core/`, `mobile/lib`,
   `mobile/doc` and `doc/` for "device that added", "has not uploaded",
   "not uploaded by" and "who has it", and fix what states the other
   device's upload as a fact.
5. Regenerate the binding (`doc/toolbox.md`, the
   `flutter_rust_bridge_codegen generate` row) and commit what it
   writes; a doc-only diff is expected there.
6. Frames (row 6): the sync screen with one not-stored card and one
   trashed not-stored card, light and dark, at font scale 1 and 2,
   drawn by a throwaway widget test over the real `SyncScreen` on the
   fake core, as F153's result describes; saved in this task's
   directory, the test not committed.
7. The product checks below.

## Boundaries

- **B165 owns when the phone asks again for a picture through the
  transfer**: the order of uploads and downloads, the budget, the
  waits. **B225 owns what the sync screen says of a picture the server
  answered "not stored", and pins that the way to Delete asks first.**
  B225 does not touch `transfer.rs`; B165 does not assert the card's
  words. Either may land first.
- **When a note enters or leaves the not-stored list does not change**:
  `answered_not_stored`, `said_of`, `wait_longer`, `downloaded`,
  `FIRST_WAIT_MILLIS`, `LONGEST_WAIT_MILLIS`, `end_picture_wait(s)`.
- **No `Status` field, message, command or binding signature changes**
  (row 4); only doc comments, and the generated code they reach.
- **The headline, the picture count, the stall lines, the owed
  pictures' section and every axis stay** (ADR-0032).
- **The tile, its retry glyph, `TryPictureAgain`, the viewer and its
  Delete confirmation stay.** S1 pins them; it does not change them.
- **No word but the two sentences changes** on any screen.

## Definition of done

Product checks the paths imply (`doc/toolbox.md`):

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test --no-fail-fast
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
  # and the toolbox row's hash check, run twice
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

Not run: the backend suite, the wasm build, `tool/measure`. No phone
step (row 6).

Assumptions about the tree, to check before the first edit:

- A drawing's download of an address with a grown 404 wait is sent at
  once: `download_start` consults only `stall_put_off`.
- A drawing's answer restates the status, so the sync screen reads the
  list without the note once bytes land.
- The editor's tile for a picture with no bytes loads through
  `ResizeImage(BlobImage)`, and a failed load leaves no entry in the
  image cache that a tile built anew is handed.
- "Open note" on a sync screen card opens the note's editor, where the
  tiles draw.
- The two sentences are read only through `pictureMissingSentenceFor`
  and pinned only in `sync_words_test.dart` and `sync_screen_test.dart`.
- `B165` (backlog) adds tests to `application_transfer.rs` and edits
  other sections of `attachments.md`; whichever lands second rebases.

## Risks

- **No age on the line.** Offline or after a long time in the
  background, "when this device last asked" can be hours ago. The
  headline then says offline; the frames show the maintainer the
  words.
- **The pins pass for the wrong reason**: a fake that answers bytes on
  the first ask, or a test that never had a failed load. Each must be
  seen to fail when its premise is broken (step 2).
- **A download answered with a refusal other than 404** (a 403 from a
  proxy) is read as "not yet" (`transfer.rs`, `_ => wait_longer`), so
  the card says "not on the server" of what the server refused. The
  same at the base and under RFC008's words; out of scope.
