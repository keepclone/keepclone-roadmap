# Plan: F085 - sync a note at once, and its attachments on their own

Everything decided is in `10-description.md` ("Decided in preparation").
This file says where it lands. Line numbers are as of `bd8b13f` and will
drift; the symbols will not. The backend and the wire do not change.

## Analysis

### Today

```text
SD  today
scheduler tick ─▶ SyncEngine.flush
                   deletePending            (BlobService, first)
                   replayHeld, fetchFirst, pull
                   uploadPending            (BlobService; 10 MiB here holds the flush)
                   gate: _awaitsBlobs(branch, pendingBlobUploads())
                         -> OutboxHold.blobsNotYetStored
                   push, purgeSuperseded, purgeFinishedRecords
laptop tile ─▶ BlobImage -> BlobService.open -> 404 -> BlobUnavailable -> broken glyph
               (ImageCache keeps the failed stream while the tile is mounted: no retry)
```

```yaml
frontend/lib/sync/domain/:
  sync_engine.dart: >-
    typedefs DeliverPendingBlobs (~51), PendingBlobUploads (~69); both
    required fields; _flush calls _deliverPendingBlobs after _pullAll
    (~215); _gate reads _pendingBlobUploads (~897); _holdFor ends with
    _awaitsBlobs (~984); _awaitsBlobs, _blobsNamedBy (~1001-1032); class KDoc
    "Uploads go between the two"
  outbox_hold.dart: blobsNotYetStored (~78) and the enum KDoc's "two not a fault"
  record_handler.dart: blobsIn (~247)
  record_gateway.dart: blobsIn (~344)
  record_attention.dart: isFrozen KDoc names blobsNotYetStored (~50)
  sync_status.dart: _needingAttention filters blobsNotYetStored (~320), KDoc "Two of the six"
  blob_service.dart: >-
    BlobUnavailable (404); open; uploadPending (reports SyncActivity.uploading;
    _isRefusal counts blob_deleted as severe-and-pending); deletePending
  blob_store.dart: pendingUploads, confirmUploaded, remembered-deleted set and its stream
  blob_transport.dart: BlobDownload = BlobArrived | BlobNeverStored | BlobDeletedOnAccount
  sync_scheduler.dart: one _inFlight; _tick/_start/_release/_tearDown; syncNow joins the flush
  sync_activation.dart: SyncActive(engine, release)
  sync_status_tracker.dart, sync_activity_latch.dart: one activity source (reportActivity)
frontend/lib/sync/sync_module.dart: >-
  _assemble wires deliverBlobDeletes, deliverPendingBlobs, pendingBlobUploads;
  BlobService onActivity -> tracker; queuedBlobDeleteCount; deliverOnTheWayOut
frontend/lib/sync/presentation/record_attention_text.dart: reasonForRow blobsNotYetStored branch (~58)
frontend/lib/notes/domain/note_record_handler.dart: blobsIn override (~113)
frontend/lib/notes/data/note_repository.dart: namedAmong (~242) - the "named by any note" query F084 added
frontend/lib/notes/domain/editor_session.dart: _attachImage seals (blobs.attach) before NoteService.attach
frontend/lib/notes/presentation/attachments/:
  blob_image.dart: BlobImage; blobCanStillArrive (BlobUnavailable -> glyph); reportIfTheServerIsWrong
  attachment_tile.dart: _Placeholder, _Missing (label "no longer on the account")
  attachment_viewer.dart: its own _Missing (~230) with the same label and sentence
frontend/lib/auth/presentation/account_screen.dart: _signOut adds queuedBlobDeleteCount (~109)
frontend/lib/auth/domain/auth_service.dart: signOut clears local data, then the session goes null
frontend/lib/app.dart: builds BlobStore (~153), SyncModule, post-frame releaseHeldVersions (~195)
frontend/lib/main.dart: database, FileBlobBytes, restore, runApp
frontend/test/sync/outbox_blob_hold_test.dart: the hold's tests
engine construction sites passing the two callbacks: >-
  test/sync/quarantine_test.dart, payload_format_test.dart,
  outbox_gate_test.dart, sync_engine_test.dart (call order records 'blobs'),
  rejoin_reconciliation_test.dart, blob_deletion_test.dart,
  test_live/live_backend_sync_test.dart
docs naming the hold or the in-flush upload: >-
  frontend/doc/architecture/outbox-gate.md, attachments.md, sync-engine.md,
  attachment-grid.md, scope-and-limits.md; frontend/doc/slices/notes/notes.md;
  doc/architecture/wire-contract.md (~174-181); ADR-0014 built_note, §6-§7,
  "What a device draws"; ADR-0028 built_note
```

### Checked, and holding

```yaml
removal_during_an_upload: >-
  the removal's transaction forgets the pending row; the delete pass in the
  record flush removes the bytes and sends DELETE. If the PUT lands first the
  DELETE makes a marker; if the DELETE lands first the PUT answers 410, which
  now forgets a row that is already gone and keeps bytes already removed.
  Either order ends as a marker
a_copy_sealed_during_a_transfer_pass: >-
  prepareFork / prepareDeleted / endSession seal (a pending row) before the
  transaction that names the address. The pass skips a pending blob no note
  names, so it is uploaded on a later pass once named
sign_out_order: >-
  AuthService.signOut clears local data before the session goes null, so the
  pass is cancelled after the clear. The record flush has the same window
  today; see Risks
held_rows_with_the_removed_reason: >-
  the column is textEnum<OutboxHold>. The maintainer uninstalled the app on
  the emulator; v2 is unshipped and schemaVersion stays 1, as in F084. No
  migration
```

## Implementation Strategy

```text
SD  after
scheduler tick ─┬▶ SyncEngine.flush                (unless one is in flight)
                │    deletePending, replayHeld, fetchFirst, pull, gate, push, purges
                └▶ AttachmentTransfers.run         (unless one is in flight)
                     uploads:  pending ∩ named by a note   (skip the rest)
                     wanted:   addresses whose back-off has expired -> GET
                               200 -> check, store, announce arrival
                               404 -> back off (5 s, x2, cap ~5 min)
                               410 -> remember deleted, leave the set
phone tile  ◀── pending set watch ── badge while pending
laptop tile ─▶ open -> 404 -> BlobNotYetStored (grey box) + wanted
            ◀── arrival -> evict the image key, re-resolve -> picture
```

**The transfer pass is one class, `AttachmentTransfers`, in `sync/domain/`**,
built per session in `SyncModule._assemble` beside the engine and carried
on `SyncActive` next to it. It owns the order of a pass (uploads, then the
wanted set) and none of the work: uploading, fetching and the checks stay in
`BlobService`, which it drives. It never throws out of `run`: offline, a
timeout and a 5xx stop the stage and are logged; a refused session ends the
pass (`ApiClient` has already reported it to auth). Nothing it does is a
`SyncOutcome`.

**The scheduler runs both, with two guards.** A tick and `syncNow` start a
flush unless one is in flight (unchanged) and a transfer pass unless one is
in flight. `syncNow` still answers with the flush's outcome, and it also
resets the wanted set's back-off before the pass starts. `nextAttemptAt` is
unchanged. Releasing a stack **cancels** the transfer pass and does not wait
for it, then waits for the flush as today, then closes the client. A
cancelled pass writes nothing to the store after it has seen the
cancellation, and the aborted request is not logged as a failure.
`deliverOnTheWayOut` is untouched: it neither starts nor waits for a pass.

**The hold goes whole.** `OutboxHold.blobsNotYetStored`, `_awaitsBlobs`,
`_blobsNamedBy`, the `pendingBlobs` parameters, `PendingBlobUploads`,
`DeliverPendingBlobs`, the attention and status branches, the reason
sentence and `outbox_blob_hold_test.dart`. `DeliverBlobDeletes` and its
place first in `_flush` stay. `RecordHandler.blobsIn`,
`RecordGateway.blobsIn` and `NoteRecordHandler.blobsIn` stay for the
launch drop's payload half (corrected in execution, below).

**"Named by a note" is a gateway question over addresses.** A new hook,
`RecordHandler.addressesNamedAmong`, answering which of a set of addresses
this kind names (default: none), fanned out by `RecordGateway` under the
same name, with `NoteRecordHandler` answering from
`NoteRepository.namedAmong`. It reads the domain tables, not
a payload. The upload stage and the sign-out count ask it.

**The launch drop runs in `App.initState`, before `SyncModule` is built**
(corrected in execution, maintainer 2026-09-14: `main.dart` cannot reach
the gateway before `runApp`, whose notes handler registers in
`NotesModule`). It reads the pending set before any `BlobService` exists,
so nothing sealed in this launch is in it; the post-frame
`releaseHeldVersions` chains after it. **"Named" for the drop is wider**:
named by a note row (`addressesNamedAmong`) or by a queued outbox row's
payload (`RecordGateway.blobsIn`), because a fork branch held as
`conflict` can be the only thing naming a picture the pull took off the
note row. A queued row that cannot be read keeps every pending blob. The
check and the row deletes are one transaction; the bytes go after it.
Confirmed blobs are not its business (F086).

**A 404 is "not yet".** The transport's `BlobNeverStored` and the service's
`BlobUnavailable` are renamed so the name says *not yet*. `open` adds the
address to the wanted set and throws; `blobCanStillArrive` puts it on the
hopeful side. The wanted set and each address's back-off live in memory in
the app-wide `BlobStore`, beside the remembered-deleted set, with an arrival
stream beside `deletedOnAccountGrew`. The tile (card, grid, viewer) listens
for its own address arriving, evicts that `BlobImage` key from the image
cache and re-resolves. A re-ask answered 410 goes through the same path as
`open`'s (remembered, the watches drop the entry). Bytes that do not hash to
their address, or whose framing will not open, draw the glyph: the pass
drops the address from the set and announces it, so the tile re-resolves and
meets the error itself.

**A 410 on an upload** forgets the pending row, remembers the address as
deleted and keeps the bytes. `_isRefusal` keeps `blob_hash_mismatch` and
`blob_too_large` as severe-and-pending (F077 changes the second).

**The badge (option A)** is drawn over a tile whose address is in the
pending set, read from a watch of `blobs` rows with no `uploadedAt`. It
never changes the tile's box, hides when the tile's shorter side is below
32 px, and carries a semantic label ("Not uploaded yet"). One widget, used by
`AttachmentTile` and the viewer.

**Activity has two sources.** The tracker keeps the flush's report and the
pass's report apart and publishes `uploading` while either says so, so the
flush's `idle` at its end no longer clears an upload in progress. The pass
reports `uploading` only once it has a named blob to send, as
`uploadPending` does now, and `idle` when the upload stage ends.
`SyncStatus.pendingChanges` and health are untouched.

**The sign-out warning** adds `SyncModule.pendingUploadCount` (pending and
named by a note) to what it already adds.

**Docs and records.** ADR-0014: `built_note` (only F086 left); §7's table
becomes flush = deletes, pull, push, purge; transfers = uploads, downloads,
with a sentence on why deletes stay in the flush; "What a device draws" and
§6 say a 404 draws the reserved space and the wanted set asks again; the
wanted set is named as what F086 widens. ADR-0014 carries preference claims,
so the edit states that the maintainer decided it (2026-09-14). ADR-0028:
`built_note` loses the sixth reason. ADR-0032 §4 says uploading is reported
"before a non-empty batch goes out": record that an upload pass reports it
too, per `doc/adr/00-RULES.md`. Every doc in the Files list says the loops
are separate.

### Shapes rejected on the way

```yaml
a_second_timer_for_transfers: duplicates activation, suspension and teardown for nothing
a_transfer_step_chained_after_each_flush: a flush spending 10 s timing out offline delays every upload; no ordering is gained
deletes_on_the_transfer_loop: >-
  ADR-0014 §7 as written. Two loops cannot keep §5's delete-before-push
  order, and a full account before F077 then holds the edit as refused
waiting_for_the_transfer_pass_at_sign_out: >-
  a 10 MiB upload under a two-minute bound would hang signing out; an
  interrupted upload stays pending and the warning covers it
dropping_unnamed_blobs_on_sight: races the picker (seal, then entry) and every copy (seal, then transaction)
re-asking_every_pass_or_every_flush: one GET every 5 s per missing picture on screen; back off per address instead
a_tile_timer: ties a drawing to the network; the wanted set is one place for retries, and F086 widens it
counting_pending_uploads_on_the_badge: ADR-0032 fixes what the status carries; the tile says which picture
progress_on_the_badge: uploads go in one piece; there is no byte count
options_B_C_D: B illegible on pale pictures; C reads as the not-downloaded grey box; D busy, and 16 px upload/done glyphs look alike
the_old_blobsIn_hook_for_naming: it reads payloads; the upload asks what the tables name. It stays for the launch drop's payload half (maintainer, 2026-09-14)
```

## Files to Modify

```yaml
frontend/lib:
  app.dart: the launch drop before SyncModule is built (not main.dart; corrected in execution), releaseHeldVersions chained after it
  sync/domain/attachment_transfers.dart: new - the pass (uploads, wanted set), cancellation
  sync/domain/sync_activation.dart: SyncActive carries the transfers
  sync/domain/sync_scheduler.dart: second guard; tick/syncNow start the pass; syncNow resets back-off; release cancels it
  sync/domain/sync_engine.dart: the two callbacks, the hold and its helpers gone; class KDoc
  sync/domain/outbox_hold.dart: five values; KDoc
  sync/domain/record_handler.dart: blobsIn kept for the launch drop; the "which of these addresses do you name" hook
  sync/domain/record_gateway.dart: blobsIn kept for the launch drop; the fan-out for the new hook
  sync/domain/record_attention.dart, sync_status.dart: the blobsNotYetStored mentions and filter gone
  sync/domain/blob_service.dart: 404 renamed and wanted; upload stage named-only; 410 on upload; the wanted fetch; class KDoc
  sync/domain/blob_store.dart: wanted set with back-off, arrival stream, pending-set watch, pending-and-named reads for the drop and the count
  sync/domain/blob_transport.dart: the 404 case renamed
  sync/data/blob_repository.dart: the pending watch, the drop of a row
  sync/domain/sync_status_tracker.dart (and the latch if needed): two activity sources
  sync/sync_module.dart: builds the pass; callbacks gone; pendingUploadCount
  sync/presentation/record_attention_text.dart: branch gone
  notes/domain/note_record_handler.dart: blobsIn kept; the new hook over namedAmong
  notes/presentation/attachments/blob_image.dart: classification; KDoc table
  notes/presentation/attachments/attachment_tile.dart: badge, redraw on arrival, glyph label
  notes/presentation/attachments/attachment_viewer.dart: badge, redraw on arrival, glyph label and sentence
  notes/presentation/attachments/upload_badge.dart: new - option A (or inside attachment_tile.dart if it stays small)
  auth/presentation/account_screen.dart: the warning adds pending uploads
frontend/test:
  sync/outbox_blob_hold_test.dart: deleted
  sync/attachment_transfers_test.dart: new
  sync/sync_scheduler_test.dart, sync_status_tracker_test.dart, blob_service_test.dart, blob_store_test.dart, http_blob_transport_test.dart: updated
  sync/sync_engine_test.dart, quarantine_test.dart, payload_format_test.dart, outbox_gate_test.dart, rejoin_reconciliation_test.dart, blob_deletion_test.dart, sync_module_test.dart: construction sites, call order
  sync/record_attention_test.dart, record_attention_text_test.dart, sync_status_test.dart: five reasons
  notes/attachment_grid_view_test.dart, attachment_viewer_test.dart, notes list / card metrics tests: badge, redraw, grey box for 404
  auth account screen test: warning with a pending upload
  support/test_services.dart and friends: construction
frontend/test_live/live_backend_sync_test.dart: engine construction; a note pushed before its bytes, over the wire
frontend/doc:
  architecture/outbox-gate.md: five reasons; the pending-set paragraph and "Two of the six" gone
  architecture/attachments.md: seams (AttachmentTransfers), "Delivery", the blob_deleted row, "Fetching one back" (404, the wanted set), "What now points at one", "What is not here"
  architecture/attachment-grid.md: states of a tile, the badge, "fetched only for what is about to be drawn"
  architecture/sync-engine.md: the diagram and the two-blob-steps paragraph
  architecture/sync-scheduler.md: two passes, two guards, cancel on release, the exit path
  architecture/sync-status.md: the upload pulse's second source
  architecture/scope-and-limits.md: the attachments sentence
  slices/notes/notes.md: blobsIn sentence; the new hook
repo root:
  doc/adr/0014-attachments-as-content-addressed-blobs.md: built_note, §6, §7 table, "What a device draws"
  doc/adr/0028-outbox-gate.md: built_note
  doc/adr/0032-what-the-app-says-about-sync.md: §4, a revision naming the upload pass
  doc/architecture/wire-contract.md: the "Sealing, storing, uploading and fetching" paragraph
```

## Task Checklist

1. Baseline: run the done gate before the first edit and record each
   answer. `build_runner` first in this worktree.
2. Remove the hold: enum value, gate, callbacks,
   attention/status/text branches, the hold test, construction sites. Run
   the suite: the note is pushed while its blob is pending, and uploads are
   temporarily not wired.
3. The naming hook on `RecordHandler`/`RecordGateway`, the notes answer.
4. `AttachmentTransfers` with the upload stage (named only, 410 rule), on
   `SyncActive`; the scheduler's second guard, `syncNow`, cancellation on
   release. `SyncModule` wiring.
5. The tracker's two activity sources.
6. The 404 rename, the wanted set with back-off and its reset, the arrival
   stream; the wanted stage in the pass.
7. The launch drop in `App.initState`, before `SyncModule` is built.
8. Presentation: grey box for 404, redraw on arrival, glyph label and
   sentence, the badge on tile and viewer.
9. The sign-out warning.
10. Tests for every claim below.
11. Docs, ADR-0014, ADR-0028, ADR-0032; `cairn adr check`, `cairn arch check`.
12. `test_live/` against a stack whose backend is this branch's.
13. Format, analyze, the full gate. `40-log.md`, `50-result.md`.

### What the tests have to prove

- A note naming a pending blob is pushed on the next flush and no row is
  held; the record flush sends no upload request.
- A tick while an upload is in flight runs a flush that pushes an edit, and
  does not start a second pass.
- A flush still sends queued deletes before any pull or push request.
- A pending blob no note names is not uploaded and stays pending; once a
  note names it, a later pass uploads it.
- The launch drop removes a pending unnamed blob's row and bytes, and
  leaves a pending named blob and a confirmed unnamed one alone.
- A fork branch held as `conflict`, whose picture no note row names but
  its queued payload does, keeps that picture across a launch
  (maintainer, 2026-09-14).
- An upload answered 410: not pending, remembered deleted, bytes still held.
- `open` of an address the account has not got draws the grey box, not the
  glyph. When a later pass fetches it, the mounted tile shows the picture
  with no rebuild of the note, and the card's predicted height equals its
  laid-out height before and after.
- An address is not asked for again before 5 s, then not before 10 s, and
  the gap stops growing at the cap; after "Sync now" it is asked on the
  next pass. A re-ask answered 410 collapses the picture as today.
- A picture no key on this device opens draws the grey box and is not
  asked for again by any later pass.
- Bytes that do not match their address draw the glyph, and neither the
  glyph's label nor the viewer says "no longer on the account".
- On the attaching device, a pending picture's tile on the card, in the
  grid and in the viewer carries the badge; confirming the upload removes
  it without leaving the screen; a tile below 32 px has none; the badge
  never changes a tile's size; `button_names_test.dart` still passes.
- The sync status's activity is `uploading` while a pass uploads, stays so
  across a flush that ends during it, and a 5xx on an upload leaves health
  as it was.
- Releasing a stack while an upload never completes finishes without
  waiting for it; the blob is still pending afterwards, and the cancelled
  pass wrote nothing after the cancel.
- `deliverOnTheWayOut` starts no transfer pass.
- The sign-out dialog warns with only a pending named upload outstanding,
  and not with only a pending unnamed one.

Wire (`test_live/`): device A pushes a note naming an address it has not
uploaded; device B pulls the note and is told "not stored" for the
address; after A uploads, B's download returns the bytes.

## Boundaries

- **Deletes stay first in the record flush.** `DeliverBlobDeletes`,
  `BlobService.deletePending` and their place before `_replayHeld` do not
  move to the transfer pass.
- **F084's rules are untouched**: `NoteService._deleteDropped` and its
  three callers, `BlobStore.queueDelete`, the remembered-deleted set, the
  filtered watches. No write reads a drawn list, and the badge and the
  arrival stream feed drawing only.
- **F083's sealing is untouched**: `copyHeld` never reaches the transport,
  and prepare-before-transaction stays. The launch drop never runs after
  anything could have sealed.
- **F086 is not pulled in.** The wanted set holds only addresses a draw
  asked for; nothing downloads a picture nobody drew; nothing frees a
  confirmed blob, named or not; a 410 on upload keeps the bytes.
- **F077 is not pulled in.** No full-account state, no "waiting" or "too
  large" mark, `blob_too_large` and a 507 handled as today.
- **The status carries nothing new.** `SyncStatus.pendingChanges`, the
  badge count, health, `SyncOutcome` and `nextAttemptAt` do not change; a
  transfer failure never reaches the scheduler's classification.
- **The exit path does not change.** `deliverOnTheWayOut` and
  `OnLeavingForeground` neither start nor await a transfer.
- **Layout does not change.** `AttachmentGridPlan`, `NoteCardMetrics` and a
  tile's box are as they are; the badge overlays and hides, never resizes.
- **`DecryptionFailure` stays on the hopeful side** (grey box), as
  `blob_image.dart` argues today, and **never enters the wanted set**: the
  account has the bytes, and only a keyring opens them. The glyph is for
  bytes that do not match their address or whose framing cannot be read
  (maintainer, 2026-09-14). Nothing here adds a redraw on a keyring
  arriving, and nothing changes that `open` keeps fetched bytes only once
  they have opened.
- **No backend, wire or migration change.** schemaVersion stays 1.
- **Design notes, ADR-0014's alternatives and ADR revisions already dated
  are not edited.**
- **Web runs the same pass** (uploads, the wanted set); nothing widens it.

## Definition of done

```sh
cd frontend && fvm dart run build_runner build
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze                             # No issues found
cd frontend && fvm flutter test                                # all green
cd frontend && fvm flutter test test_live/                     # all green, against a stack whose backend is this branch's
                                                               # (doc/toolbox.md: its own port if :8080 is not)
cairn arch check                                               # no findings
cairn adr check                                                # no findings

# the hold is gone
grep -rn "blobsNotYetStored\|blobs-not-yet-stored\|PendingBlobUploads\|pendingBlobUploads\|DeliverPendingBlobs\|deliverPendingBlobs\|_awaitsBlobs\|_blobsNamedBy" frontend/lib frontend/test frontend/test_live frontend/doc doc --exclude-dir=_gen --exclude-dir=design-notes
                                                               # nothing
test ! -e frontend/test/sync/outbox_blob_hold_test.dart && echo gone
                                                               # gone
grep -rn "no longer on the account" frontend/lib frontend/test
                                                               # nothing
grep -rn "BlobUnavailable\|BlobNeverStored" frontend/lib frontend/test frontend/test_live frontend/doc --exclude-dir=_gen
                                                               # nothing

# the pass exists
grep -rln "AttachmentTransfers" frontend/lib/sync
                                                               # attachment_transfers.dart and sync_module.dart at least
grep -rn "addressesNamedAmong" frontend/lib --exclude-dir=_gen
                                                               # record_handler.dart, record_gateway.dart, note_record_handler.dart, and its callers
```

## Risks

- **The flush's `idle` clears the upload pulse.** One activity slot today.
  What shows it: the tracker test where a flush ends during an upload.
- **The cancel does not stop writes.** Closing the client aborts the
  request, but a response already read can still reach `storeFetched` or
  `confirmUploaded`. What shows it: the release test finds a row written
  after the cancel.
- **Sign-out clears before it cancels.** `signOut` empties the tables and
  only then drops the session, so a wanted fetch finishing in between can
  store a row of the previous account. The record flush has the same
  window today, where it may apply a pulled note after the clear; checking
  the cancellation before every store write narrows it and does not close
  it. The ordering (stop both passes, then clear) is a bug the maintainer
  files separately; do not reorder `signOut` here.
- **An aborted request reads as offline.** A cancelled PUT arrives as an
  `ApiException` with no status; logged as a failure it would be noise, and
  if it escaped `run` it would be an unhandled error. What shows it: the
  release test's log and zone.
- **The image cache keeps the failure.** Re-announcing an arrival without
  evicting the key redraws the same failed stream. What shows it: the
  mounted-tile arrival test still draws the grey box.
- **A card changes height on arrival.** It must not: the box was reserved.
  What shows it: the card metrics assertion before and after.
- **A wanted address that never arrives** (the uploading device is lost) is
  asked every ~5 min while the app is open, and draws a grey box for good.
  Accepted (ADR-0014, "What a device draws").
- **The launch drop reads the wrong moment.** Run after `SyncModule` is
  built, it can race `releaseHeldVersions`, a flush or an editor. What
  shows it: its placement in `App.initState`, and the test that a blob
  sealed after the drop is kept.
- **Widget tests awaiting the pending-set watch deadlock** against the fake
  clock (`frontend/CLAUDE.md`). Pump and assert through the tree.
- **A test fake transport that never completes** can hang teardown if the
  scheduler still awaits the pass somewhere. What shows it: the release
  test times out.
