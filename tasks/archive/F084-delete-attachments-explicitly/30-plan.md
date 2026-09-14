# Plan: F084 - delete an attachment when it is removed, and stop guessing

Everything decided is in `10-description.md` ("Decided in preparation").
This file says where it lands. Line numbers are as of `06721ea` and will
drift; the symbols will not.

## Analysis

### The server, today

```yaml
backend/src/main/kotlin/com/keepclone/backend/attachment/:
  AttachmentController.kt: PUT, GET /blobs/{hash}; GET /blobs (list); POST /blobs:collect
  AttachmentService.kt: >-
    upload (readCapped, digest, store: `existing` then upsert, ceiling only
    for a new blob), download (404 BlobNotFoundException), list, collect
    (AccountSequence.hasAdvancedSince -> 409, deleteOlderThan grace, existing
    -> kept). AccountSeqMovedException lives here
  BlobsRepository.kt: >-
    upsert (on conflict do update set created_at = now(), returns xmax = 0),
    findBytes, page, storageFigures (count(*), sum(size_bytes)),
    deleteOlderThan, existing
  AttachmentProperties.kt: maxBlobSize, collectionGracePeriod, listPageSize
  dto/AttachmentDtos.kt: >-
    codes (BLOB_NOT_FOUND, ACCOUNT_SEQ_MOVED, BLOB_TOO_YOUNG), BlobSummaryDto,
    BlobPageDto, CollectBlobsRequest/Response, KeptBlobDto
  AttachmentBlobStorage.kt: BlobStorage port; KDoc names AccountSequence
backend/src/main/kotlin/com/keepclone/backend/account/:
  AccountSequence.kt: hasAdvancedSince - used by collect and nothing else
  AccountRepository.kt: lockAndReadLastSeq (only AccountSequence); lockAndReadStorageLimit's KDoc points at it
  StorageCeiling.kt: ~62 "the mode `AccountSequence` argues"
  AccountStorage.kt: ~26 the port inversion argued from "attachment/ imports account/ for [AccountSequence]"
backend/src/main/kotlin/com/keepclone/backend/config/ApiExceptionHandler.kt: 404 blob_not_found, 409 account_seq_moved
backend/src/main/resources/application.yml: ~96-105 collection-grace-period, list-page-size
backend/src/main/resources/db/migration/V2__attachment_blobs.sql: >-
  bytes not null, created_at for the grace rail. Applied: never edited
backend/src/test/kotlin/com/keepclone/backend/attachment/: AttachmentApiTest (list-page-size=2), BlobCollectionTest
backend/src/test/kotlin/com/keepclone/backend/account/StorageCeilingApiTest.kt: collect never refused
backend/src/test/kotlin/com/keepclone/backend/support/ApiTestClient.kt: list/collect helpers
backend/tool/smoke_test.py: header lines ~18-20, section "9c. attachments" (~626-)
```

### The client, today

```yaml
frontend/lib/sync/domain/:
  blob_collector.dart, blob_reclaim.dart: the sweep and its result
  blob_transport.dart: >-
    StoredBlob, CollectionOutcome, BlobProposalStale; storedSet, collect;
    download answers null for blob_not_found
  blob_service.dart: attach, open (null -> BlobUnavailable), copyHeld, uploadPending
  blob_store.dart: heldAmong, returnToPending (sweep only); nothing ever removes bytes
  record_handler.dart: referencedBlobs, holdsUnappliedVersion (sweep only); blobsIn stays (F085's)
  record_gateway.dart: referencedBlobs, anyDomainHoldsAVersion
  sync_engine.dart: >-
    CollectOrphanedBlobs typedef and field; _flush: _replayHeld,
    _fetchFirst, pull, _deliverPendingBlobs, rejoin, _collectOrphanedBlobs,
    push, _purgeSuperseded, _purgeFinishedRecords. _forget is one
    transaction over gateway.forget, syncRepository and quarantine, and is
    what a tombstone, a finished purge and the rejoin pass all run
  rejoin_reconciler.dart: prepared (seals) before the transaction; resolve then forgetRecord inside
frontend/lib/sync/data/:
  attachment_api_client.dart: list, collect, accountSeqMoved, blobTooYoung
  dto/attachment_dtos.dart: the list and collect DTOs
  blob_repository.dart: heldAmong; forget exists and is unused
  blobs_table.dart: uploadedAt comment names the sweep
  sync_repository.dart: saveLastBlobSweep / loadLastBlobSweep
frontend/lib/core/database/key_value_table.dart: the two sweep keys
frontend/lib/database/app_database.dart: tables list; schemaVersion 1; clearAccountData deletes every table
frontend/lib/sync/sync_module.dart: builds the collector, lastReclaim, reportReclaim, reclaimNow
frontend/lib/sync/presentation/sync_screen.dart: _Reclaim; sync_status_text.dart: reclaimedFor
frontend/lib/notes/domain/note_service.dart:
  detach: ~450, "the bytes stay"
  keepMineOf / _emptyAndTrash / _chosen: ~1096-1150
  forget: ~1233, called through NoteRecordHandler.forget by SyncEngine._forget
  referencedBlobs, isHoldingAnyVersion: ~630-646, sweep only
  watchNotes ~152, watchAttachments ~464: straight from the repository
frontend/lib/notes/domain/note_record_handler.dart: referencedBlobs, holdsUnappliedVersion overrides
frontend/lib/notes/data/note_repository.dart: referencedBlobHashes (sweep only); removeAttachment, replace, forget
frontend/lib/notes/notes_module.dart, frontend/lib/app.dart: >-
  BlobStore is built inline in app.dart's SyncModule(...) call; NotesModule
  gets only `blobService: () => _syncModule.blobService`
frontend/lib/notes/presentation/attachments/:
  attachment_viewer.dart: the delete button calls onRemove directly, tooltip "Remove"
  blob_image.dart: blobCanStillArrive - BlobUnavailable and BlobAddressMismatch draw a broken glyph
frontend/lib/notes/presentation/notes_list/layout/note_card_metrics.dart: collage memo keyed on the NoteListItem
frontend/lib/notes/presentation/note_editor/note_editor_screen.dart: _AttachmentGrid from session.attachments; _openAttachment wires onRemove
frontend/lib/notes/domain/editor_session.dart: watchAttachments, detachBlob
frontend/test_live/live_backend_sync_test.dart: ~865-930 listing and collect tests; engine built with collectOrphanedBlobs
```

### Checked, and holding

```yaml
rejoin_restore: >-
  RejoinReconciler.run seals in _prepared, then in one transaction
  resolveDeleted writes the copy and _forgetRecord forgets the original.
  Forget queues deletes and a later flush sends them, so the seal always has
  its bytes. The copy's addresses are new, so none of them is queued
held_release: >-
  _release writes the held version over the note; what it drops moved to the
  copy. Out of scope: releasing is applying a version, and applying runs
  nothing
fork: >-
  the pull applies the account's version over a note whose edit is queued,
  and the gate's copy takes over a picture only that edit named. Applying
  runs nothing, so those bytes are still here when the copy names them
sign_out: >-
  clearAccountData deletes every table, the new one included. A revoked
  session keeps local data, so its queued deletes go out after rejoining
```

## Implementation Strategy

### Server

**A marker is a row of `attachment_blobs` in an explicit deleted state.**
`V5` adds a `deleted` boolean. For a marker, `bytes` is null and `size_bytes`
is 0; a check constraint ties the three together. `V5` also drops
`created_at`, which only the grace rail read. Its comments say what a marker
is and why it is a row (ADR-0013's blanked final row is the precedent), and
that nothing bounds how many there are.

```text
DELETE /attachment/blobs/{hash}   204 always: a stored blob becomes a marker,
                                  a marker stays one, an address never stored
                                  gets one. Never asks StorageCeiling.
                                  400 hash_malformed for a bad address.
GET    /attachment/blobs/{hash}   marker -> 410 blob_deleted
                                  never stored -> 404 blob_not_found
PUT    /attachment/blobs/{hash}   marker -> 410 blob_deleted, nothing stored,
                                  ceiling not asked
                                  stored -> 200 as before (a replay), no update
                                  new -> ceiling, insert, 201
GET /attachment/blobs, POST /attachment/blobs:collect   gone
```

- The delete is one upsert of the marker. The primary key serialises a
  delete racing an upload. Either the upload inserts first and the delete
  overwrites it, or the delete inserts first and the upload's insert
  conflicts and is refused.
- The upload reports inserted, already held or deleted from the statement
  that writes, or from a read of the conflicting row. It no longer touches
  the row it conflicts with.
- `storageFigures` counts only live rows. Its sum over `size_bytes` is
  unchanged (a marker is 0), and the statement still never names `bytes`.
- `BlobDeletedException` is mapped to 410 in `ApiExceptionHandler`, with a
  KDoc on why 410 is not 404: it tells a device to stop asking, not to
  upload again.

**Removed with the sweep:** list, collect, `AccountSeqMovedException`,
the list and collect DTOs and codes, `page`, `deleteOlderThan`,
`collectionGracePeriod`, `listPageSize`, `AccountSequence`,
`lockAndReadLastSeq`, the persistence trap "The collection rail is a lock,
not a comparison", and `BlobCollectionTest`. `StorageCeiling.roomFor`,
`lockAndReadStorageLimit`, `AccountStorage` (the port inversion, now argued
from `StorageCeiling` and `AccountFullException`) and
`AttachmentBlobStorage` state their own lock reasoning.

### Client

```text
SD  a picture removed on this device
viewer        EditorSession   NoteService (one transaction)      next flush: step one      server
 Delete this ─▶ detachBlob ──▶ removeAttachment, markDirty
 image? Delete                 _deleteDropped(before)
                                 dropped - named by any note
                                 -> pending_blob_deletes += h
                                 -> blobs row h forgotten
                                                                 bytes h removed
                                                                 DELETE h ──────────────────▶ 204
                                                                 ledger row h forgotten
                                                                 ... pull, gate, push the edit
```

**The drop rule is one helper in `NoteService`, and three acts call it.**
Each act reads the note's addresses before it writes, then, inside the
same transaction, hands them to the helper. The helper queues every
address that is no longer on the note and that no note names at that
point.

```yaml
detach: the removed picture
keepMineOf: >-
  after the original takes the copy's content: pictures only the original
  had. After the copy is emptied: nothing, because the original names them
  now
forget: >-
  every address the note named, read before the rows go. That covers a
  pulled tombstone, a finished purge (delete forever, the trash window) and
  the rejoin pass, because all three are SyncEngine._forget ->
  NoteRecordHandler.forget -> NoteService.forget
not_called_by: applyRemote, _release, _writeConflictCopy, keepBoth, resolveDeleted, trash, restore
```

"Named by any note" is one repository query over `note_attachments`,
trashed notes included, run inside the transaction. No list of what moved
is kept anywhere.

**Queuing goes through `BlobStore`, which is not per-session.** `app.dart`
builds one `BlobStore` and hands it to both `SyncModule` and
`NotesModule`; `NoteService` takes it as a required dependency, for the
reason `SyncEngine`'s `deliverPendingBlobs` is required. A composition that
queued nothing would free no storage, with nothing on screen saying so. The
notes slice already reaches `sync/domain/**`, so no new edge appears.
Queuing does two things in the caller's transaction:

- inserts `pending_blob_deletes(ciphertext_hash)`
- forgets the `blobs` row at that address

A pending upload therefore leaves the pending set in the same commit, and
the gate's `blobsNotYetStored` stops matching it.

**The flush sends deletes first.** A new required `DeliverBlobDeletes`
callback replaces `CollectOrphanedBlobs` and runs as the first step of
`_flush`, before `_replayHeld`. It is wired to a `BlobService` method. The
KDoc says why it comes first: on a full account, pushing the edit adds a
version, so room is freed before it. That method takes each queued address
in turn:

1. Remove the local bytes, if there are any.
2. Send `DELETE`.
3. Forget the ledger row.

Being offline, a timeout or a 5xx stop the pass and leave the rows queued,
as `uploadPending` does. `SessionRejected` is rethrown. A delete that
reached the server has no failure of its own to report, because the server
answers 204 for every address.

**A 410 is remembered, and the notes read models leave that address out.**

- `HttpBlobTransport.download` tells `blob_deleted` apart from
  `blob_not_found`.
- `BlobService.open` throws a new `BlobDeleted` and adds the address to a set
  `BlobStore` keeps in memory. The set is published as a stream and never
  shrinks.
- `NoteService.watchNotes` and `watchAttachments` drop entries whose address
  is in the set, and emit again when it grows. From there the card metrics,
  the editor grid and the viewer all lay out without the picture.
- While the download is out, the tile keeps its reserved box, as today.
- `blobCanStillArrive` never sees `BlobDeleted` draw a broken glyph.
  `BlobUnavailable` (404) still draws one.
- **In memory** (confirmed by the maintainer). A restart asks once more per
  picture and collapses again. A durable table would need a rule for when a
  row may go.
- **The filter decides only what is drawn.** The filtered watches feed the
  card, the editor grid and the viewer, and nothing else. Every write reads
  the note's list from the table, as each one does today:
  - `NoteService.detach` (`removeAttachment`)
  - `keepMineOf` (`snapshot`)
  - the fork copy (`attachmentsForForkCopy` -> `attachmentsOf`)
  - the release copy
  - `_discardIfEmpty` (`attachmentCount`)
  - every save that assembles a record (`NoteService.snapshot`)

  An entry filtered out of a watch is therefore still on the note, still
  pushed, and never queued.

**The sign-out warning counts queued deletes.** `SyncModule` answers how
many rows `pending_blob_deletes` holds. `AccountScreen._signOut` adds that
to the unsynced count it already reads after `refreshStatus`, so one number
says how much work the sign-out loses. `SyncStatus.pendingChanges`, the
sync icon's badge and `sync_status_text` do not change: ADR-0032 fixes what
the status carries, and the maintainer asked for the warning.

**Removing asks first.** `AttachmentViewer`'s delete button opens a dialog
first: title "Delete this image?", actions "Cancel" and "Delete", no undo.
It follows the shape of `delete_checked_items_dialog.dart`. The tooltip and
the semantic label say "Delete", not "Remove".

**Removed with the sweep:**
- `BlobCollector`, `BlobReclaim`, `StoredBlob`, `CollectionOutcome`,
  `BlobProposalStale`, `storedSet`, `collect`
- the list and collect client calls, their DTOs and codes
- `heldAmong`, `returnToPending`
- the `referencedBlobs` / `holdsUnappliedVersion` hooks, their gateway
  fan-outs and the notes overrides
- `NoteService.referencedBlobs`, `isHoldingAnyVersion`,
  `NoteRepository.referencedBlobHashes`
- the sweep's key/value rows and `SyncRepository` methods
- `SyncModule.lastReclaim`, `reportReclaim`, `reclaimNow`; `_Reclaim` and
  `reclaimedFor`
- the tests of all of these

### Shapes rejected on the way

```yaml
free_local_bytes_when_a_version_is_applied: >-
  F086's. A free queued at apply removes bytes the conflict copy names a
  moment later (maintainer, 2026-09-14)
a_hint_on_a_deleted_tile: a "removed" tile under another name
keeping_the_reserved_space_after_410: the criterion says the picture is not drawn
marker_as_a_table_of_its_own: two lookups per call and a lock for the delete/upload race
marker_as_size_zero: a meaning someone has to know about; the state is explicit
the_rule_in_each_write: five copies of one rule, and a sixth write forgets it
the_rule_in_NoteRepository.replace: the data layer cannot tell an act from an applied version
sharing_the_purge_ledger: keyed by record and seq; an address is neither
deletes_after_the_push: the edit's version would be refused on a full account before the room was freed
a_batch_delete_endpoint: DELETE /sync/records/{id} is one per record; nothing here needs a compare-and-swap any more
```

## Files to Modify

```yaml
backend:
  src/main/resources/db/migration/V5__attachment_blob_deleted.sql: new - deleted state, bytes nullable, check, drop created_at
  src/main/kotlin/com/keepclone/backend/attachment/AttachmentController.kt: DELETE; list and collect gone; KDocs (no dedup hit, no grace)
  src/main/kotlin/com/keepclone/backend/attachment/AttachmentService.kt: delete, BlobDeletedException, upload/download against a marker; list/collect/AccountSequence gone; class KDoc
  src/main/kotlin/com/keepclone/backend/attachment/BlobsRepository.kt: marker upsert, insert outcome, findBytes vs marker, live-only figures; page/deleteOlderThan gone
  src/main/kotlin/com/keepclone/backend/attachment/AttachmentProperties.kt: maxBlobSize only
  src/main/kotlin/com/keepclone/backend/attachment/dto/AttachmentDtos.kt: BLOB_DELETED; sweep DTOs and codes gone
  src/main/kotlin/com/keepclone/backend/attachment/AttachmentBlobStorage.kt: KDoc without AccountSequence
  src/main/kotlin/com/keepclone/backend/account/AccountSequence.kt: deleted
  src/main/kotlin/com/keepclone/backend/account/AccountRepository.kt: lockAndReadLastSeq gone; lockAndReadStorageLimit states its lock mode itself
  src/main/kotlin/com/keepclone/backend/account/StorageCeiling.kt: roomFor KDoc argues `for no key update` itself
  src/main/kotlin/com/keepclone/backend/account/AccountStorage.kt: the inversion argued from StorageCeiling/AccountFullException
  src/main/kotlin/com/keepclone/backend/config/ApiExceptionHandler.kt: 410 blob_deleted; 409 account_seq_moved gone
  src/main/resources/application.yml: the two properties and their comments gone
  src/test/kotlin/com/keepclone/backend/attachment/AttachmentApiTest.kt: delete and marker tests; list-page-size property gone
  src/test/kotlin/com/keepclone/backend/attachment/BlobCollectionTest.kt: deleted
  src/test/kotlin/com/keepclone/backend/account/StorageCeilingApiTest.kt: a delete on a full account, instead of collect
  src/test/kotlin/com/keepclone/backend/support/ApiTestClient.kt: delete helper; list/collect helpers gone
  tool/smoke_test.py: 9c checks delete, 410 on GET and PUT, the figure; header lines
  CLAUDE.md: the attachments rule (device decides, server executes, marker refuses), the ceiling rule's list
  doc/architecture/api.md: table rows, dedup-hit/grace/collection/listing paragraphs, the per-note join paragraph, "four calls never ask"
  doc/architecture/persistence.md: table row, size_bytes reasoning, the trap removed, storage-limit lock section standalone
  doc/slices/attachment/meta.yml, attachment.md: AccountSequence edge and its why gone
  doc/slices/account/account.md, doc/slices/config/meta.yml, doc/slices/README.md: edges and exception rows
frontend:
  lib/sync/data/pending_blob_deletes_table.dart: new - address only, and why a table of its own
  lib/database/app_database.dart: register the table (schemaVersion stays 1)
  lib/sync/data/blob_repository.dart: ledger rows; heldAmong gone
  lib/sync/data/blobs_table.dart: uploadedAt comment
  lib/sync/data/attachment_api_client.dart: delete, blobDeleted; list/collect gone
  lib/sync/data/dto/attachment_dtos.dart: sweep DTOs gone
  lib/sync/data/sync_repository.dart: sweep methods gone
  lib/core/database/key_value_table.dart: sweep keys gone
  lib/sync/domain/blob_collector.dart, blob_reclaim.dart: deleted
  lib/sync/domain/blob_transport.dart: delete; download says deleted apart from not found; sweep types gone
  lib/sync/domain/blob_store.dart: queue (in caller's transaction), queued, forget bytes, the remembered-deleted set and its stream; heldAmong/returnToPending gone
  lib/sync/domain/blob_service.dart: BlobDeleted; open remembers it; the delete pass; class KDoc
  lib/sync/domain/record_handler.dart, record_gateway.dart: sweep hooks gone
  lib/sync/domain/sync_engine.dart: DeliverBlobDeletes first in _flush; CollectOrphanedBlobs gone; class KDoc
  lib/sync/sync_module.dart: wiring; collector and reclaim gone; takes the shared BlobStore; answers the queued-delete count
  lib/auth/presentation/account_screen.dart: the sign-out warning adds queued deletes to the unsynced count
  lib/sync/presentation/sync_screen.dart, sync_status_text.dart: _Reclaim, reclaimedFor gone
  lib/notes/domain/note_service.dart: the helper, detach/keepMineOf/forget call it, BlobStore dependency, filtered watches; sweep methods gone
  lib/notes/domain/note_record_handler.dart: sweep overrides gone
  lib/notes/data/note_repository.dart: "named by any note" query; referencedBlobHashes gone
  lib/notes/notes_module.dart, lib/app.dart: one BlobStore for both modules
  lib/notes/domain/editor_session.dart: detachBlob KDoc
  lib/notes/presentation/attachments/attachment_viewer.dart: the confirmation, labels, class KDoc
  lib/notes/presentation/attachments/blob_image.dart: BlobDeleted in the classification and its KDoc
  lib/notes/presentation/note_editor/note_editor_screen.dart: _openAttachment comment
  test/**: new tests below; sweep tests deleted; construction sites for the new required parameters (test/support/test_services.dart and friends)
  test_live/live_backend_sync_test.dart: delete over the wire; listing and collect tests gone; engine construction
  doc/architecture/attachments.md: seams, "Deleting is an act" replaces "The sweep", "Nothing evicts" (until F086), "What now points at one", the copy trap's after-the-transaction reason still true
  doc/architecture/attachment-grid.md: the states of a tile (deleted -> not drawn), removing asks
  doc/architecture/sync-engine.md, sync-status.md, record-gateway.md, sync-scheduler.md, editor-screen.md, trash.md: sweep sentences
repo root:
  doc/adr/0014-attachments-as-content-addressed-blobs.md: >-
    §5 widens the first act, says applying a version deletes nothing, gives
    the wire answers and why deletes go first; built_note; draw table and
    cost bullets checked against collapse-with-no-hint; binds unchanged
  doc/adr/0035-an-accounts-storage-is-bounded.md: built full, built_note gone
  doc/architecture/records.md: why a field (no orphan collection), "refused, not dropped" argued without the sweep
  doc/architecture/wire-contract.md: the attachment paragraphs, the grace window, "the two purges, blob collection ... never ask"
```

## Task Checklist

1. Baseline: run the done gate's greps and suites before the first edit,
   and record what each returns. The frontend suite needs
   `cd frontend && fvm dart run build_runner build` first in this worktree.
2. Server marker. Add `V5` and the repository and service changes, plus
   DELETE and 410. Remove list, collect, the grace window and
   `AccountSequence`, and rewrite the three lock KDocs. Update the backend
   tests and `ApiTestClient`, then run `./gradlew test`.
3. Backend docs, `backend/CLAUDE.md`, slice metadata, `smoke_test.py`.
4. Client transport. Add delete, and make download tell deleted apart
   from not found. Remove the list and collect calls and DTOs, then run
   `build_runner`.
5. `pending_blob_deletes`, the `BlobStore` queue and the remembered set,
   and the `BlobService` delete pass. `SyncEngine` gets `DeliverBlobDeletes`
   first. `SyncModule` wiring; one `BlobStore` in `app.dart`.
6. `NoteService`: the helper, `detach`, `keepMineOf`, `forget`, the
   dependency, and the filtered watches. Update `NotesModule` and the test
   construction sites.
7. The viewer's confirmation. `BlobDeleted` in `blob_image.dart`. The
   queued-delete count on `SyncModule`, and the sign-out warning.
8. Remove the collector, reclaim, the sweep hooks, the sync screen row and
   their tests.
9. Tests for every claim below, through the real boundaries: the viewer,
   `SyncEngine.flush`, `ConflictReviewCubit`, the reconciler, the list and
   the editor.
10. Client and root docs, ADR-0014 and ADR-0035. Then `cairn adr check` and
    `cairn arch check`.
11. Bring up a stack of this branch on a port of its own. Run
    `test_live/` and `smoke_test.py` against it.
12. Format, analyze, the full gate. `40-log.md`, `50-result.md` with the
    proposed commit.

### What the tests have to prove

Backend, over HTTP:

- A stored blob that is deleted answers 204. After that, a download
  answers 410 `blob_deleted`, an upload of the same bytes answers 410 and
  stores nothing, and the storage figures drop by the blob's size and by
  one in count.
- An address never stored accepts a delete (204), and a later upload to it
  is refused with 410.
- Deleting the same address again answers 204.
- A delete on an account at its limit answers 204, and the figure drops.
- A download of an address never stored still answers 404
  `blob_not_found`.
- Once a delete has answered, no upload to that address stores bytes.
- One account's delete leaves another account's blob at the same hash
  untouched.
- A malformed address on DELETE answers 400 `hash_malformed`.
- The listing and `:collect` routes no longer exist.

Client:

- The viewer asks "Delete this image?". Cancel leaves the note's list
  unchanged. Delete takes the picture off.
- After a removal and one flush:
  - the server has received a delete of that address
  - this device holds neither the bytes nor a row for it
  - nothing is left queued
- A delete the server could not be reached for stays queued, and the next
  flush that reaches the server sends it.
- A flush sends queued deletes before any pull or push request.
- A picture removed before it uploaded is never uploaded. The note's next
  version is pushed, not held under `blobsNotYetStored`.
- Keep mine queues a delete for a picture only the original had, and none
  for the pictures it moved from the copy.
- Deleting forever, and the trash window expiring, delete every address the
  note named once the purge has gone out. So does a pulled tombstone.
- Rejoin restore: the original's addresses are deleted and every picture on
  the copy still opens.
- Applying a pulled version that drops a picture queues nothing and removes
  no bytes. So does releasing a held version.
- A delete answered with a rejected session ends the flush, like any other
  call does.
- A tile whose download is out keeps its reserved box. Once the account
  answers "deleted":
  - the card lays out without the picture, and its predicted height still
    equals its laid-out height
  - the editor grid and the viewer leave it out too
  - no broken glyph is drawn
  - a redraw sends no second download
- A 404 still draws the broken glyph.
- Saving a note whose picture came back 410 keeps that entry. The record
  it pushes still names the address, and nothing is queued for it. The
  same holds for detaching a different picture from that note.
- With a delete queued and no edit waiting, the sign-out dialog warns that
  work has not reached the server. With neither, it does not.

Wire (`test_live/`):

- A delete over the real wire succeeds.
- A download afterwards is told "deleted", not "not found".
- An upload afterwards is refused.

## Boundaries

- **Applying a version runs nothing.** `applyRemote`, `_release`,
  `_writeWholeNote`, `resolveFork`/`keepBoth` and `resolveDeleted` never
  call the drop helper and never touch `BlobStore`'s queue or bytes. Freeing
  unnamed local bytes is F086's (maintainer, 2026-09-14).
- **The helper takes no "whose act" flag.** If a caller seems to need one,
  it is applying a version and is out.
- **F083's sealing is untouched.** Leave `_ownAttachments`,
  `_sealedAgain`, `_requireNoTransaction`, `attachmentsForForkCopy`,
  `attachmentsForRestoredCopy`, `prepareFork`/`prepareDeleted`,
  `RejoinReconciler`'s prepare-then-transaction order, and
  `BlobService.copyHeld` as they are. Its trap in `attachments.md` stays
  true, and its "after the transaction" line, which says forgetting
  deletes the blobs, becomes accurate rather than changing.
- **Nothing sends a delete, or removes bytes, inside a transaction.** The
  transaction only writes the ledger row and forgets the `blobs` row. Bytes
  and the network belong to the flush's delete pass.
- **F085 is not pulled in.** `OutboxHold.blobsNotYetStored`,
  `RecordHandler.blobsIn`, `PendingBlobUploads`, `uploadPending`'s place
  between pull and push, and `open`'s on-demand download stay as they are.
  The delete pass lives in the record flush until F085 moves it.
- **F086 is not pulled in.** Nothing downloads proactively, and nothing
  evicts or frees a blob a note still names or one no note names.
- **The server never learns what a blob belongs to.** `V5` adds a state
  and nothing that names a record, a note, a device or a time. No statement
  on the figures path names `bytes` or `content_json`.
- **`StorageCeiling` is asked by push and by a new blob's upload only.**
  DELETE never reaches it, and neither does an upload refused at a marker.
- **`V2__attachment_blobs.sql` is not edited**, though its comments still
  describe dedup and the grace rail. `V5`'s comments are the current
  description. Design notes are not edited either.
- **ADR-0014's alternatives keep "Collecting orphaned blobs by
  inference"** and every other entry as they are.
- **ADR-0025's dated 2026-09-10 entry is not edited.** It names
  `AccountSequence` as the reason `attachment -> account` existed then, and
  the edge still exists, for `StorageCeiling`. The current argument lives
  in `AccountStorage.kt` and the backend slices README, which are
  rewritten.
- **No "removed" or "syncing" mark on any surface**, and no new string on
  the sync screen in place of "Reclaim now".
- **No write reads a filtered list.** `watchNotes`, `watchAttachments`,
  `NoteListItem.attachments` and `EditorSession.attachments` are for
  drawing. No `NoteService` write, record assembly or copy may build an
  attachment list from them, and the repository reads the writes use stay
  unfiltered.
- **`SyncStatus` does not count queued deletes.** Only the sign-out warning
  does. `pendingChangeCount`, the icon badge and the status sentences are
  not changed.
- **`AttachmentGridPlan`'s arithmetic and `NoteCardMetrics`' exact
  prediction do not change.** A deleted picture is left out of the list the
  plan measures, never measured and then hidden.
- **Tombstone collection is not the sweep.** `SyncMaintenance`,
  `tombstone-collection.md` and the cursors are not touched, though they
  say "collect".

## Definition of done

```sh
cd backend && ./gradlew test                                   # all green
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze                             # No issues found
cd frontend && fvm flutter test                                # all green
cd frontend && fvm flutter test test_live/                     # all green, against a stack of this branch on a port of its own
                                                               # (doc/toolbox.md: `BACKEND_PORT=<port> docker compose -p <project> up --build -d`)
cd backend && python3 tool/smoke_test.py                       # all checks pass, against that same stack
cairn arch check                                               # no findings
cairn adr check                                                # no findings

# the sweep is gone
grep -rn "BlobCollector\|BlobReclaim\|storedSet\|referencedBlobs\|holdsUnappliedVersion\|anyDomainHoldsAVersion\|LastBlobSweep\|reclaimNow\|lastReclaim\|BlobProposalStale\|CollectOrphanedBlobs" frontend/lib frontend/test frontend/test_live frontend/doc --exclude-dir=_gen
                                                               # nothing
grep -rn "blobs:collect\|account_seq_moved\|accountSeqMoved\|too_young\|blobTooYoung\|collection-grace\|collectionGracePeriod\|listPageSize\|list-page-size\|AccountSequence\|lockAndReadLastSeq\|hasAdvancedSince\|BlobCollectionTest" backend frontend/lib frontend/test frontend/test_live frontend/doc doc --exclude-dir=design-notes --exclude-dir=build --exclude-dir=_gen --exclude=V2__attachment_blobs.sql
                                                               # only doc/adr/0025-backend-slices-own-their-tables.md, its dated 2026-09-10 entry (two lines)
grep -rln "grace window" doc frontend/doc frontend/lib backend/doc backend/src backend/CLAUDE.md --exclude-dir=design-notes
                                                               # only doc/adr/0021-foreground-sync-and-best-effort-delivery.md and
                                                               # frontend/doc/architecture/sync-scheduler.md (both the platform's exit grace)

# the act exists
grep -rn "@DeleteMapping" backend/src/main/kotlin/com/keepclone/backend/attachment/
                                                               # one hit
grep -rln "blob_deleted" backend/src/main frontend/lib --exclude-dir=_gen
                                                               # AttachmentDtos.kt and attachment_api_client.dart at least
grep -n "PendingBlobDeletes" frontend/lib/database/app_database.dart
                                                               # one hit
grep -n "^built:" doc/adr/0035-an-accounts-storage-is-bounded.md
                                                               # built: full
```

## Risks

- **The helper sees "moved" at the wrong moment.** If keep mine checks the
  original's dropped addresses after emptying the copy but reads "named"
  before, or the reverse, it queues a picture the original now names. What
  shows it: the keep-mine test finds a moved address in the ledger.
- **`forget` reads the addresses after the rows are gone** and queues
  nothing. What shows it: the tombstone and purge tests find the server
  received no delete.
- **A filtered watch leaves the card metrics stale.** The collage memo is
  keyed on the `NoteListItem`. If the filtered item compared equal to the
  old one, the old plan would be reused. What shows it: the card's
  predicted height differs from its laid-out height, which the list already
  asserts exactly.
- **The remembered set outlives a session.** `BlobStore` is not
  per-session, so the set survives a sign-out. Addresses are hashes over
  random per-blob keys, so another account cannot share one. Harmless, and
  nothing tests it.
- **A removal while the flush is uploading that picture.** The transaction
  forgets the row, `confirmUploaded` then updates nothing, and the next
  flush's first step deletes what just went up. What shows it: nothing
  fails, and the account holds a marker rather than bytes. This is correct.
- **A filtered list leaks into a write.** If a later edit reads
  `session.attachments` or a list item to build what it saves, a picture
  that came back 410 is dropped. The helper then queues a delete nobody
  chose. Here that is harmless, because the address is already deleted,
  but the same path would reach a picture merely filtered by a bug. What
  shows it: the 410 save test finds the entry gone from the pushed record,
  or a ledger row.
- **Deletes queued at sign-out are still lost if the user signs out
  anyway.** `clearAccountData` empties the ledger, the server keeps those
  bytes, and nothing finds them (ADR-0014, "Nothing finds an orphan"). The
  warning is what stands between the user and that. What shows it failing:
  the sign-out dialog test with only a queued delete shows no warning.
- **The count is read before the dialog and can go stale.** A flush during
  the dialog may send the deletes. That is the same staleness the outbox
  count already has, and it errs towards warning.
- **410 reaches the scheduler's classification.** `sync_failure.dart`
  does not list 410. If a `BlobDeleted` or a raw 410 escaped a blob call it
  would be classified by default. The transport and the service must
  consume it. What shows it: a sync status test sees an error after a
  download of a deleted address.
- **Shared stack.** `docker compose up --build -d` from `backend/` replaces
  everyone's `:8080`. The wire checks run against a stack of this branch on
  its own port and project name.
