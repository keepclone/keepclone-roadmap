# Result: F085

## Commit

```text
feat(sync): send a note at once, and its pictures on their own

A note naming a picture the server did not have was held in the outbox,
and the upload ran inside the record flush, between the pull and the
push. So every attachment problem was a note that did not sync: offline
for uploads, a picture too large, a full account. A 10 MiB upload also
held back every edit queued behind it.

The hold goes. A note is pushed as soon as it is written, and its bytes
follow on a transfer pass the scheduler starts beside each flush, with a
guard of its own. Deletes stay first in the flush. Only a picture a note
names is uploaded, and one a process died before naming leaves the
device at the next launch. A 404 now means "not yet": the tile keeps the
reserved space, the address is asked for again with a back-off, and the
picture appears when it arrives. An upload refused as deleted is no
longer owed. The attaching device marks a picture until the server has
it, the sync icon pulses while it uploads, and signing out counts what
has not gone up.

Closes F085
```

## Summary

The record flush no longer carries bytes. `SyncEngine` loses the upload
callback, the pending-uploads callback and the `blobs-not-yet-stored` hold
(`OutboxHold` has five values). `AttachmentTransfers` is one pass per
session: pending blobs a note names (`RecordGateway.addressesNamedAmong`,
answered from `note_attachments`), then wanted addresses whose back-off has
run out. `SyncActive` carries it beside the engine. `SyncScheduler` starts it
on every tick and on `syncNow` behind a second in-flight guard. `flushNow`
(the exit path) starts none, and a release cancels it without waiting.
`BlobService` keeps all the work: `upload` (named only, a 410 stops the debt
and keeps the bytes, cancellation stops writes) and `fetchWanted`. `open`
reads a 404 as `BlobNotYetStored` and makes the address wanted. `BlobStore`
holds the wanted set in memory (5 s, doubling, 5 min cap, reset by "Sync
now") and announces arrivals.

On screen, a tile hears its address arrive, evicts the image-cache key and
loads again, because a failed load is otherwise never retried. A 404 draws
the grey box, and so does a picture no key here opens, an epoch this keyring
does not hold yet included (`BlobEnvelope.open` now throws
`DecryptionFailure` for it). The glyph is only for bytes that are not the
picture's or not a blob this build reads. A corner mark shows while a picture is pending,
on the card, in the editor grid and in the viewer. The status tracker keeps
the flush's activity and the pass's apart. The sign-out warning adds pending
uploads a note names.

The launch drop (`UnnamedBlobDrop`) starts in `App.initState` after the
modules register their handlers, and `SyncModule` assembles no session until
its future completes. Only a `BlobService` can seal and a session's stack
builds one, so the guarantee is the code's rather than the first tick's
timing (review, 2026-09-14). "Named" there also covers
a queued outbox row's payload (`RecordGateway.blobsIn`), because a fork
branch held as a conflict can be the only thing naming a picture (maintainer,
2026-09-14). Both corrections to the plan are in `40-log.md`.

Where to look first: `AttachmentTransfers.run`,
`SyncScheduler._startTransfers` / `_release`, `BlobService.upload` /
`fetchWanted` / `open`, `UnnamedBlobDrop._forgetUnnamed` and its placement in
`app.dart`, and `RedrawnOnArrival`.

## Changes

```yaml
frontend/lib/sync/domain:
  attachment_transfers.dart: new - the pass (named uploads, then wanted downloads), cancel, uploading/idle reports, never throws
  unnamed_blob_drop.dart: new - launch drop of pending blobs no note row and no queued row names; rows in one transaction, bytes after
  sync_engine.dart: DeliverPendingBlobs, PendingBlobUploads, _awaitsBlobs, _blobsNamedBy and the pendingBlobs plumbing gone; class KDoc
  sync_scheduler.dart: second guard (_transfersInFlight), tick and syncNow start the pass, syncNow asks for every wanted address now, flushNow for the exit path, _release cancels and forgets the pass
  sync_activation.dart: SyncActive carries transfers
  blob_service.dart: BlobNotYetStored (was BlobUnavailable) and want on 404; upload(named, cancelled) with the 410 rule; fetchWanted; onActivity gone
  blob_store.dart: wanted set with back-off, arrivals stream, forgetPending/removeBytes, pending watch, injectable clock
  blob_transport.dart: BlobNotYetOnAccount (was BlobNeverStored)
  record_handler.dart, record_gateway.dart: addressesNamedAmong hook and fan-out; blobsIn kept, documented for the launch drop
  blob_envelope.dart: an epoch the keyring does not hold yet is a DecryptionFailure, not a BlobEnvelopeException
  outbox_hold.dart, record_attention.dart, sync_status.dart: the sixth reason and its filter gone
  sync_status_tracker.dart: reportTransferActivity, uploading while either source says so
frontend/lib/sync:
  sync_module.dart: follows the session only once the launch drop's future completes; builds AttachmentTransfers; pendingUploadCount; pendingUploads (queried only while listened to); blobArrivals; deliverOnTheWayOut uses flushNow
  data/blob_repository.dart: watchPendingUploads
  data/attachment_api_client.dart: 404 constant worded as "not yet"
  presentation/record_attention_text.dart: branch gone
frontend/lib/notes:
  domain/note_record_handler.dart: addressesNamedAmong over NoteService.namedAmong
  domain/note_service.dart: namedAmong; attach and blobStore KDocs no longer name the hold
  domain/note_attachment.dart: KDoc
  presentation/attachments/attachment_watch.dart: new - AttachmentWatch and RedrawnOnArrival (evict, re-key)
  presentation/attachments/upload_badge.dart: new - option A mark, "Not uploaded yet", hidden under 32 px
  presentation/attachments/attachment_tile.dart: watch, badge overlay in a Stack, redraw on arrival, glyph label
  presentation/attachments/attachment_viewer.dart: watch, badge in the page corner, redraw, glyph label and sentence
  presentation/attachments/attachment_grid_view.dart, notes_list/widgets/note_card.dart: pass the watch through
  presentation/attachments/blob_image.dart: BlobNotYetStored on the hopeful side; KDoc table
  presentation/notes_list/notes_list_screen.dart, note_editor/note_editor_screen.dart: hand the watch to card, grid and viewer
frontend/lib/auth/presentation/account_screen.dart: sign-out warning adds pendingUploadCount
frontend/lib/app.dart: requireComposed before SyncModule, the launch drop started there and handed to SyncModule, releaseHeldVersions chained after it
frontend/test:
  sync/outbox_blob_hold_test.dart: deleted
  sync/attachment_transfers_test.dart: new
  sync/unnamed_blob_drop_test.dart: new
  sync/blob_service_test.dart: upload and wanted-set groups rewritten and added
  sync/sync_scheduler_test.dart: the transfer pass group
  sync/sync_status_tracker_test.dart: two sources
  sync/sync_module_test.dart: attachments group, the exit path starts no transfer, no stack before the launch drop finishes (nor after a disposal)
  sync/blob_envelope_test.dart: an epoch not held yet is a decryption failure
  support/test_harness.dart, sync/update_required_banner_test.dart, sync/systemic_hold_banner_test.dart: construction (nothing to drop)
  sync/blob_deletion_test.dart: a note goes out before its bytes; synced notes run a pass
  sync/sync_engine_test.dart, quarantine_test.dart, payload_format_test.dart, outbox_gate_test.dart, rejoin_reconciliation_test.dart, http_blob_transport_test.dart: construction sites, the removed call-order test, renames
  notes/attachment_grid_view_test.dart: failure table, the mark, the arrival redraw, a picture under an epoch not held yet keeps the grey box
  notes/attachment_viewer_test.dart: sentence and label, 404 waits, the mark in grid and viewer
  notes/notes_list_screen_test.dart: the mark on a card
  notes/note_card_metrics_test.dart: height before and after an arrival
  auth/account_screen_test.dart: warning with a named pending upload, none with an unnamed one
  app_test.dart: the launch drop through the real composition root
frontend/test_live/live_backend_sync_test.dart: construction; a note goes out before its picture over the wire
```

## Tests

```yaml
build_runner: wrote 327 outputs
dart_format: Formatted 358 files (0 changed)
flutter_analyze: No issues found
flutter_test: 2373 passed (baseline 2324; the hold test file removed, the groups above added)
test_live: 15 passed, against a stack of this branch on :8093, before and after the review round (the shared :8080 stack predates the last backend commit)
cairn_arch_check: no findings
cairn_adr_check: no findings
grep_the_hold: nothing
outbox_blob_hold_test: gone
grep_no_longer_on_the_account: nothing
grep_BlobUnavailable_BlobNeverStored: nothing
grep_AttachmentTransfers: attachment_transfers.dart, sync_module.dart, sync_scheduler.dart, sync_activation.dart, and KDoc mentions in blob_service.dart and sync_engine.dart
grep_addressesNamedAmong: record_handler.dart, record_gateway.dart, note_record_handler.dart, and its callers attachment_transfers.dart, unnamed_blob_drop.dart, sync_module.dart
```

Mutation checks, each run once and reverted:

- Without the eviction in `RedrawnOnArrival`, the mounted-tile arrival test
  fails: the grey box stays.
- Without the queued-row half of the drop, the conflict-branch and
  unreadable-row tests fail.
- Without the drop started in `app.dart`, the launch test fails.
- With `SyncModule` following the session before the drop's future
  completes, both "before the launch drop" module tests fail.
- With an unknown epoch thrown as `BlobEnvelopeException` again, the tile's
  grey-box test and the wanted-set test for it fail.

Nothing was checked on a device. `tool/golden_path_check.py` reads no blob
table and attaches no picture.

## Documentation

```yaml
updated:
  doc/adr/0014: built_note (F086 left), §6 (a 404 is "not yet", a 410 on upload), §7 table and why deletes stay in the flush (maintainer, 2026-09-14), §8 widens the wanted set, "What a device draws", two costs
  doc/adr/0028: built_note loses the sixth reason
  doc/adr/0032: revised 2026-09-14, uploading has a second source
  doc/architecture/wire-contract.md: the client paragraph on uploading and fetching
  frontend/doc/architecture/attachments.md: seams and the pass, "Transfers beside the flush" (replaces "Delivery"), "Fetching one back" (404, the wanted set, arrivals), a note goes out ahead of its bytes, trap "A picture no note row names can still be the only copy a queued branch needs" (including why SyncModule waits for the drop), deletes and the upload race, an epoch not held yet as a missing key
  frontend/doc/architecture/attachment-grid.md: pieces table, states of a tile (an epoch not held yet draws the placeholder), trap "A failed image load is never retried, not even by a new widget", the mark
  frontend/doc/architecture/outbox-gate.md: five reasons, "an attachment is not a reason", pending-set paragraph gone
  frontend/doc/architecture/sync-engine.md: the flush diagram and the one blob step
  frontend/doc/architecture/sync-scheduler.md: two passes, two guards, cancel on release, the exit path, the module following the session only after the launch drop
  frontend/doc/architecture/sync-status.md: the second activity source
  frontend/doc/architecture/scope-and-limits.md: attachments sentence
  frontend/doc/architecture.md: index rows
  frontend/doc/slices/notes/notes.md: the two naming questions; taking a picture off deletes it (untrue since F084, fixed in review)
left_alone:
  - design notes, ADR-0014's alternatives, and ADR revisions already dated
  - backend docs: the server still answers 404 for an address never stored, which is true from its side
```

## Follow-up

- B033 covers signing out, which clears the local data before sync stops.
  The transfer pass has the same window as the flush: a fetch finishing in
  between can store a blob of the previous account.
- A wanted address whose uploading device is gone is asked for every five
  minutes while the app is open, and stays a grey box. Accepted in ADR-0014.
