# Result: F084

## Commit

```text
feat(notes): delete a picture when it is removed, and stop guessing

Removing a picture only dropped the reference. Once a day a sweep
subtracted what the notes name from what the account stores and
proposed the difference, behind five guards against five races. One of
them skipped the sweep while anything waited in the outbox, which is
always the case on a full account, so a full account never got its
pictures' space back.

Deleting is now an act. Detaching a picture, keep mine dropping one
only the original had, and a note leaving the device queue the delete
in the transaction that drops the entry, and the next flush sends it
first. The server blanks the row into a marker that refuses an upload,
answers a download with 410 blob_deleted and counts nothing; a device
told so draws the note without the picture. The viewer asks "Delete
this image?" first. Applying a version deletes nothing.

The sweep goes on both sides: the listing, :collect, the grace window,
AccountSequence, the collector, its hooks and "Reclaim now".

Closes F084
```

## Summary

The server gains `DELETE /attachment/blobs/{hash}` (204 for any address)
and a deleted state on `attachment_blobs` (`V5`): no bytes, size 0, a check
constraint tying the three together. An upload to a marker and a download
of one answer 410 `blob_deleted`; an address never stored still answers 404.
The insert no longer touches a row it conflicts with, which is what keeps a
marker a marker, and the primary key orders a delete against an upload.
Deleting never asks the ceiling and takes no account lock. The listing,
`:collect`, the grace window and `AccountSequence` are gone.

The client decides what goes. `NoteService._deleteDropped` is the one rule
(an entry dropped by a local write and named by no note at the end of it),
called by `detach`, `keepMineOf` and `forget` only. It queues into
`pending_blob_deletes` through the app-wide `BlobStore`, in the caller's
transaction, and forgets the blob's row there, so a picture removed before
upload leaves the pending set. `BlobService.deletePending` is the flush's
first step. A 410 is remembered in memory and the notes read models leave
the address out of what is drawn, never out of what is written. Signing out
counts queued deletes. The viewer asks before deleting.

Where to look first: `BlobsRepository.insert` / `markDeleted`,
`NoteService._deleteDropped` and its three callers, `SyncEngine._flush`,
`BlobService.open` / `deletePending`, and the trap "A drawn attachment list
is not the note's list" in `frontend/doc/architecture/attachments.md`.

## Changes

```yaml
backend:
  V5__attachment_blob_deleted.sql: deleted flag, bytes nullable, the check constraint, created_at dropped
  attachment/BlobsRepository.kt: insert (do nothing, then read the conflict), stateOf, find, markDeleted, live-only figures; page/deleteOlderThan/existing gone
  attachment/AttachmentService.kt: delete, BlobDeletedException, store/download against a marker; list/collect gone
  attachment/AttachmentController.kt: DELETE (204); list and collect gone
  attachment/AttachmentProperties.kt, application.yml: maxBlobSize only
  attachment/dto/AttachmentDtos.kt: BLOB_DELETED; sweep DTOs and codes gone
  attachment/AttachmentBlobStorage.kt, account/AccountStorage.kt, account/StorageCeiling.kt, account/AccountRepository.kt: lock reasoning stated without AccountSequence; lockAndReadLastSeq gone
  account/AccountSequence.kt: deleted
  account/StorageCeiling.kt: roomFor says a replayed push or upload, not a dedup hit
  account/dto/AccountDtos.kt, sync/dto/SyncDtos.kt: KDoc on the per-note join no longer names the listing or dedup
  config/ApiExceptionHandler.kt: 410 blob_deleted; 409 account_seq_moved gone
  tests: AttachmentApiTest (delete, marker, race, isolation, routes), StorageCeilingApiTest (delete on a full account), ApiTestClient.deleteBlob; BlobCollectionTest deleted
  tool/smoke_test.py: 9c delete/410 checks, 9d the figure after a delete, header
  docs: CLAUDE.md rules, architecture.md index, api.md, persistence.md (new trap replaces the collection-rail one), slices README, attachment and account pages, attachment and config meta.yml
frontend:
  lib/sync/data/pending_blob_deletes_table.dart: new ledger table (registered in app_database.dart, schemaVersion 1)
  lib/sync/data/blob_repository.dart: ledger rows; heldAmong gone
  lib/sync/data/attachment_api_client.dart: delete, blobDeleted; list/collect and the DTO file gone
  lib/sync/domain/blob_transport.dart: BlobDownload (arrived / never stored / deleted), delete; sweep types gone
  lib/sync/domain/blob_store.dart: queueDelete, removeHeld, settleDelete, the remembered-deleted set and its stream; returnToPending gone
  lib/sync/domain/blob_service.dart: BlobDeleted, open remembers it, deletePending, 410 on upload is a per-blob refusal
  lib/sync/domain/sync_engine.dart: DeliverBlobDeletes first in the flush; CollectOrphanedBlobs gone
  lib/sync/domain/record_handler.dart, record_gateway.dart, lib/notes/domain/note_record_handler.dart: sweep hooks gone
  lib/sync/domain/blob_collector.dart, blob_reclaim.dart: deleted
  lib/sync/sync_module.dart: wiring, queuedBlobDeleteCount; collector and reclaim gone
  lib/sync/data/sync_repository.dart, lib/core/database/key_value_table.dart: sweep rows gone
  lib/sync/presentation/sync_screen.dart, sync_status_text.dart: Reclaim row and reclaimedFor gone
  lib/core/util/latest_again_on.dart: new; a source re-delivered when another fact changes
  lib/notes/domain/note_service.dart: BlobStore dependency, _deleteDropped, detach/keepMineOf/forget, filtered watchNotes/watchTrash/listItem/watchAttachments
  lib/notes/data/note_repository.dart: namedAmong; referencedBlobHashes gone
  lib/notes/notes_module.dart, lib/app.dart: one BlobStore for both modules
  lib/notes/domain/editor_session.dart, note_editor_screen.dart: comments
  lib/notes/presentation/attachments/attachment_viewer.dart: "Delete this image?" confirmation, Delete labels
  lib/notes/presentation/attachments/blob_image.dart, attachment_tile.dart: BlobDeleted draws no glyph
  lib/auth/presentation/account_screen.dart: sign-out warning adds queued deletes
  test: new blob_deletion_test (through SyncEngine.flush), latest_again_on_test; updated blob service/store/transport, note attachments, viewer, grid, list, account screen, rejoin, engine construction sites; blob_collector_test deleted
  test_live: delete, 410 and never-stored over the real wire; listing and collect gone
  lib/notes/domain/note_attachment.dart, lib/notes/data/note_attachments_table.dart: the reasons for refusing an entry and for the relation, without the sweep
  test/sync/sync_module_test.dart, test/app_test.dart: the dead listing fakes gone
  docs: attachments.md (Deleting is an act, new trap), attachment-grid.md, sync-engine.md, record-gateway.md, sync-status.md, scope-and-limits.md, architecture.md index
root:
  doc/adr/0014: §5 widened (a write that drops an entry), applying a version deletes nothing on the server and freeing unnamed bytes is the full copy's (§8), wire answers, deletes first; built_note; revised 2026-09-14; card-height cost bullet
  doc/adr/0035: built full, built_note gone; its row in doc/adr/README.md says built
  doc/architecture/records.md, wire-contract.md: the field's reason, "refused, not dropped", the attachment paragraphs, what never asks
```

## Tests

```yaml
backend_gradle_test: 179 passed, 0 failed (baseline 180; BlobCollectionTest removed, delete tests added)
flutter_analyze: No issues found
flutter_test: 2324 passed, 0 failed (baseline 2325; the collector's and reclaim's tests removed, deletion tests added)
flutter_format: one file reformatted (test_live), after the live run; formatting only
test_live: 14 passed, against a stack of this branch (BACKEND_PORT=8094, project keepclone-f084)
smoke_test: 100/100 against the same stack
cairn_arch_check: no findings
cairn_adr_check: no findings
gate_greps:
  sweep_frontend: nothing
  sweep_backend_and_docs: only doc/adr/0025's dated 2026-09-10 entry (two lines)
  grace_window: only doc/adr/0021 and frontend/doc/architecture/sync-scheduler.md
  DeleteMapping: one hit
  blob_deleted: AttachmentDtos.kt, attachment_api_client.dart, and AttachmentController.kt's KDoc
  PendingBlobDeletes: one hit
  adr_0035_built: full
by_hand: nothing on a device
```

What the new tests prove, beside the plan's list: a delete run on another
thread inside an upload's ceiling transaction finishes (no account lock) and
the upload is then refused with 410; a removal before upload is never
uploaded and the note is pushed rather than held; delete forever, the trash
window and a pulled tombstone each send the note's deletes on the flush
after the purge or tombstone; applying a version and releasing a held one
queue nothing and keep the bytes; a card collapsing after "deleted" keeps
the card under it exactly one gap below; the viewer's Cancel and dismiss
delete nothing.

The smoke test's listing check asserts "not 200" rather than 404: on a real
server any unmapped path is answered through the error dispatch, which
carries no session, and comes back 401 (`/no/such/path` does the same).

## Documentation

Updated as listed above. Deliberately left alone: `V2__attachment_blobs.sql`
(applied), the design notes, ADR-0014's alternatives, ADR-0025's dated
2026-09-10 entry, tombstone collection and its docs,
`frontend/tool/golden_path_check.py` (it reads no blob table). The UI string
"This image is no longer on the account." on the broken glyph is unchanged,
though it now stands for "never stored" (404) rather than "collected".

## Follow-up

- Carried into F085's description ("Carried over from F084"): a 410 on
  upload, which becomes reachable once a note is pushed before its bytes,
  and the broken-tile text for a 404.
- `doc/architecture/records.md`'s "Built as of F078" paragraph still says
  nothing puts an entry on a note and nothing draws one; both have been
  built since. Not this task's claim, so not rewritten.
- F086 frees the bytes of pictures another device deleted (ADR-0014 §5,
  §8).
