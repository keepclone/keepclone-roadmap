# Plan: B171

## For the lead: the default taken, vetoable

```yaml
fork: where a picture the account deleted is left out
taken: (B) the core. Card.attachments and the editor's Note.attachments
  leave out an address this device holds no bytes for and knows
  deleted_on_account; the shell draws what it is handed
shape: no message-shape change - the same Vec<CardAttachment>, shorter.
  No enum variant goes, no bindings regeneration, runs beside others
veto_to: (A) the shell - only with a new CoreEvent (a shape change and a
  regeneration) and a shell-held set of deleted hashes; see below
```

What a person sees, a note with 3 pictures and one deleted on
another device before this device ever held its bytes:

| | today | (A) shell | (B) core, taken |
|---|---|---|---|
| card | 3 boxes, one a broken glyph (or a grey box that never fills) | 3 boxes, then 2 once a tile's load answers; again on every launch | 2 boxes from the first frame, also after a restart |
| editor collage | the same | the same repack | 2 tiles |
| viewer | "Image n of 3", a page "This image cannot be displayed." | "of 2" once a load answered | "of 2"; open on the deleted one when it goes: steps to the picture in its place, closes if none is left |
| the device holding the bytes | the picture | the picture | the picture, until the edit that removed it arrives |
| "pictures waiting" (status) | untouched | untouched | untouched |

The old client did (A)'s shape, but its answer came from a drawing and
it re-emitted every read model (`frontend/doc/architecture/
attachment-grid.md:115-154`, `attachments.md` "A drawn attachment list
is not the note's list"). Here that route is closed: on a phone the
transfer pass downloads every named picture (`account.rs:161`,
`keeps_every_attachment`) and learns a deletion silently — its
`Deleted` answer writes `deleted_on_account` and raises no event
(`transfer.rs:after_step` rebuilds only when `undelivered` moved). A
tile that loaded before that holds a failed stream in the image cache
and never asks again. So (A) needs a new event, a shell-side set
applied before `NoteCardMetrics` predicts, and still re-measures after
every launch — the flicker `blobs.rs`'s `DeletedOnAccount` doc says the
persisted state exists to prevent. (B) reads the persisted row on every
answer, as `delivery` already is, so the list's prediction is exact from
the start and both shells (ADR-0038) get it once. ADR-0031 (a card
comes from the core) and ADR-0014's table already say it; nothing is
revised.

## Analysis

```yaml
core, at 0607bb0f:
  application/cards.rs:46 attachments_of(attachments, undelivered)
    - one function for Card and Note (editor.rs:776); maps every
      AttachmentRef, delivery from UndeliveredAttachments (one read)
  account/attachments.rs:44 UndeliveredAttachments {owed, too_large}
    read by engine.undelivered_blobs (sync blobs.rs:273, state=pending)
  account/attachments.rs:241 held_bytes: bytes first, then
    DeletedOnAccount -> AccountError::BlobDeleted
  sync blobs.rs:187 remember_deleted keeps the bytes; the row is
    written for an address never seen, so it survives a restart
  sync transfer.rs:770 a download's Deleted; :662 an upload's 410
  application/transfer.rs:171-228 delivery_moved compares undelivered
    before/after; views rebuilt only then; open notes marked by
    mark_open_notes_naming(uploaded, refused) only
  application/calls.rs:146, 247-263, 318 AttachmentBytes: a drawing's
    download answer is a parked reply and raises no event
mobile, at 0607bb0f:
  lib/notes/pictures/blob_image.dart:70-96 drawsBroken, reportBroken:
    BlobDeleted | BlobAddressMismatch -> glyph, logged severe
  lib/notes/pictures/attachment_tile.dart:98-104, 163-198 _Broken
  lib/notes/pictures/attachment_viewer.dart:274, 283-320 _Broken
  lib/notes/editor/note_pictures.dart:89 viewer list from the Note,
    rebuilt; attachment_viewer.dart didUpdateWidget already steps or
    closes on a shortened list
  doc/architecture/pictures.md:140 the table row
```

## Implementation Strategy

1. **Core: the read side leaves the picture out.** Beside
   `undelivered`, each Card/Note answer reads, in one go, the addresses
   that are `deleted_on_account` with no bytes held; `attachments_of`
   drops them. A `deleted_on_account` row with bytes (the device that
   attached it, or one that had downloaded it) is kept: ADR-0014's
   first row. The engine owns the query (`keepclone-sync` blobs), the
   facade names the set.
2. **Core: learning a deletion moves the views and the open notes.**
   Whichever way it is learnt — a transfer pass's download, an
   upload's 410, a drawing's `AttachmentBytes` download — the views
   whose cards named it are rebuilt and an open note naming it is
   reported changed, in the same events as the step that learnt it.
   The transfer's before/after comparison widening to the new set is
   the obvious route; the drawing's path has no events today and gains
   them.
3. **Core: the drawn list is not the note's list.** Every write keeps
   reading the document's `attachments`; nothing builds a write from a
   `CardAttachment` list. A trap block in
   `core/doc/architecture/attachments.md` says so, binding `cards.rs`
   and `editor.rs`.
4. **Shell: `BlobDeleted` is no longer a glyph.** A tile or viewer
   page whose load answers it (the moment between the answer and the
   list dropping it) draws the placeholder / the black page and logs
   nothing severe. `drawsBroken` keeps `BlobAddressMismatch` alone.
5. Docs: the pictures.md table, the `_Broken` comments, `drawsBroken`'s
   doc, `CardAttachment`/`Card.attachments` doc in `messages.rs`, and
   the core's attachments.md section on what a card is handed.

Rejected: (A) above; a `Delivery::Deleted` variant (a shape change, a
regeneration, and the shell would still have to pack without it);
freeing the bytes on `Deleted` (ADR-0014 §6: they stay until the edit).

## Files to Modify

```yaml
core/crates/keepclone-sync/src/blobs.rs: the gone-addresses read
core/crates/keepclone-sync/src/engine.rs: exposes it
core/crates/keepclone-core/src/account/attachments.rs: the set beside
  UndeliveredAttachments; open notes marked when a deletion is learnt
core/crates/keepclone-core/src/application/cards.rs: attachments_of
  leaves them out
core/crates/keepclone-core/src/application/editor.rs: read_note passes it
core/crates/keepclone-core/src/application.rs: the views' read (~554)
core/crates/keepclone-core/src/application/transfer.rs: moved includes it
core/crates/keepclone-core/src/application/calls.rs: a drawing's
  Deleted answer raises the same events
core/crates/keepclone-core/src/application/messages.rs: doc only
core/crates/keepclone-core/tests/application_sync.rs: the core tests
core/doc/architecture/attachments.md: the section and its trap
mobile/lib/notes/pictures/blob_image.dart: drawsBroken, its doc
mobile/lib/notes/pictures/attachment_tile.dart: _Broken's comment
mobile/lib/notes/pictures/attachment_viewer.dart: _Broken's comment
mobile/test/notes/pictures/{blob_image,attachment_tile,
  attachment_viewer}_test.dart
mobile/test/notes/list/: the card test (file of the executor's choice)
mobile/doc/architecture/pictures.md: the table, one paragraph
```

## Task Checklist

1. Baseline: run the gate below before the first edit.
2. Core tests first, seen red (named with `deleted_on_the_account`):
   - a card and the open note naming a picture whose download answered
     deleted, on a device without its bytes, list the other two only;
   - the same after the account is opened again from the same storage,
     with no download sent first;
   - a device holding the bytes of a picture answered deleted (its
     upload's 410) still lists it;
   - a transfer pass that learns the deletion raises the views' change
     and the open note's change; so does a drawing's `AttachmentBytes`;
   - an edit to that note afterwards keeps the entry in its document
     (the next write and a copy name what the record named).
3. Core change (Strategy 1-3), `cargo fmt`, clippy, tests.
4. Shell tests, seen red: `drawsBroken`/`reportBroken` on `BlobDeleted`
   is false/silent; a tile answered `BlobDeleted` draws the placeholder
   in its box and no "This image cannot be displayed"; the existing
   mismatch tests stay; the viewer's page answered `BlobDeleted` shows
   no sentence; a viewer open on a picture whose list comes back
   without it steps to the one in its place and counts "of 2"; a card
   re-emitted with one attachment fewer draws 2 tiles at the height
   `NoteCardMetrics` predicts for it.
5. Shell change (Strategy 4), then the docs (Strategy 5).
6. Gate; `50-result.md` carries the device step below for the next APK
   batch.

Device step (next batch, two emulators and the host stack):

```yaml
setup: A and C signed in; a note on A with 3 pictures, synced to C
act: delete one picture on A, from the viewer
expect_C: 2 tiles on card and in the editor, no glyph, no grey box
  left over; viewer "of 2"; after a restart of C still 2, no flicker
expect_A: the picture goes on the delete, as today
note: the window this task closes - C learning the deletion before the
  edit - is one flush wide and is proven by the core tests, not here;
  the step is a regression check of the ordinary path
```

## Boundaries

- `BlobAddressMismatch` keeps its glyph and its severe log, tile and
  viewer; `B110` owns their colours.
- No wire change, no `CoreEvent`/`Command`/`Reply` shape change, no
  bindings regeneration (`mobile/lib/core/core_bindings*` untouched). A
  step that finds it needs one stops and asks.
- ADR-0014 is not revised; `frontend/` is not touched (read-only).
- The document's `attachments` stays whole: no write, copy, free or
  upload reads the filtered list. The free still follows what notes
  name (ADR-0014 §8); the `deleted_on_account` row, its bytes and its
  lifetime do not change.
- `Delivery` and the delivery mark do not change; the status's pictures
  sections (`notes_with_refused_attachments`, the waiting notes,
  `attachments_not_on_device`) are untouched.
- `AttachmentBoxPlan`, `NoteCardMetrics` and the viewer's shortening
  logic are not changed: a shorter list is already what they handle.

## Definition of done

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings  # clean
cd core && cargo test                                 # all green
cd core && cargo test -p keepclone-core deleted_on_the_account  # >= 5 pass
cd mobile && fvm dart format .                        # no change
cd mobile && fvm flutter analyze                      # no issues
cd mobile && fvm flutter test                         # all green
grep -n "Failure_BlobDeleted" mobile/lib/notes/pictures/blob_image.dart  # nothing
grep -n "blobDeleted.*broken_image" mobile/doc/architecture/pictures.md  # nothing
cairn arch check                                      # clean
```

## Risks

- **A rebuild per deletion learnt on a first sync**: a full-copy pass
  over an account with many deleted pictures rebuilds the views per
  step that learnt one. Shows as a slow first sync in the `live_sync`
  or attachments measurements; batching per step is the answer, not a
  skipped rebuild.
- **The filtered list leaking into a write** would queue a delete
  nobody chose. Shown by the "edit afterwards keeps the entry" test.
- **Height prediction and layout disagreeing** if any shell path packs
  from something other than `Card.attachments`; the card test shows it.
