# Result: F086 - keep every attachment of the account on the device

## Commit

```text
feat(sync): keep every picture the notes name, and let go of the rest

A device downloaded a picture only when something drew it, so a picture
never scrolled to was missing offline, and the bytes of a picture another
device removed stayed on the device for good.

Each transfer pass now frees the confirmed blobs no note or held version
names, then moves one blob at a time, picking again before each: uploads,
then what a tile waits on, then what the notes name, newest note first,
once the pull reached the end of the log and for a minute a pass. A store
and a removal of one address are serialised, bytes are kept once they
hash, and the sync screen counts the pictures not on the device yet. The
web build frees, and downloads only what it draws.

Closes F086
```

## Summary

Every non-web device now downloads each picture its notes name without
anything drawing it, and lets go of the confirmed blobs no note names any
more. Where to look, most to least load-bearing:

```yaml
the_pass: >-
  AttachmentTransfers.run is the free, one read of the names, then a loop
  that picks the next blob each time: a named pending upload, a wanted
  address that is due, the backlog. The backlog waits for
  SyncEngine.reachedEndOfLog and runs for backlogSlice (one minute).
the_free: >-
  UnnamedBlobFree, shaped like UnnamedBlobDrop. It asks what is named
  inside the transaction that forgets the rows, and removes the bytes after
  the commit. It never sends anything and never touches a pending row.
the_lock: >-
  BlobStore serialises a store and a byte removal per address, and a
  removal removes only when no row names the address. This covers the free,
  the launch drop and the delete pass.
named: >-
  NoteService.namedAmong adds held versions, so every asker hears the wider
  answer: uploads, the free, the launch drop and the sign-out count. The
  delete rule still reads NoteRepository.namedAmong, which now asks 10,000
  addresses to a statement, because the free asks about every confirmed
  blob and a phone's SQLite binds at most 32766. addressesNamed is the
  newest-first list the backlog reads.
answers: >-
  BlobService.fetch keeps bytes once they hash, opened or not, and refuses
  bytes that do not hash for the process. A status or a stalled body backs
  the address off and ends the pass. No response or a headers timeout ends
  the pass with no back-off. ApiException.timedOutIn marks the phase; the
  status stays null.
```

**One correction to the plan, visible in the diff.** An upload the account
refuses as `blob_deleted` now keeps its row, out of the pending set
(`BlobStore.settleDeletedUpload`), instead of forgetting it. The free reads
rows, so a forgotten row left bytes nothing would ever free, and the plan's
own §6 wording ("the free takes the bytes") could not be true. The log
records this and the other judgement calls: a failed upload ends the pass's
uploads and not its downloads; any status backs a download off, not only a
5xx; the slice uses a clock on the pass. The maintainer confirmed the first
three in review.

## Changes

```yaml
frontend/lib/core/network/api_client.dart: >-
  RequestPhase, and ApiException.timedOutIn. Each phase has its own catch,
  and both still throw a null status.
frontend/lib/sync/domain/attachment_transfers.dart: >-
  The free, the pick-again loop, the notes-first gate, the backlog slice,
  keepsEveryAttachment, the count callback, and the per-pass memory of what
  was tried. A failed upload stops this pass's uploads.
frontend/lib/sync/domain/unnamed_blob_free.dart: new, the free
frontend/lib/sync/domain/blob_service.dart: >-
  FetchOutcome and fetch (replacing fetchWanted); open keeps bytes once they
  hash and refuses a mismatch; upload answers whether the pass may go on;
  the 410 path settles the row; wantedDue, notHeldAmong, mayFetchUnasked.
frontend/lib/sync/domain/blob_store.dart: >-
  The per-address lock over _store, removeBytes and removeHeld. Also the
  refused set, isWanted, confirmedAddresses, heldAddresses,
  forgetConfirmed and settleDeletedUpload. askAgainLater starts an address
  that is not wanted yet, and storeFetched stops wanting its address.
  forgetWanted is gone.
frontend/lib/sync/data/blob_repository.dart: confirmedAddresses, heldAddresses, forgetConfirmed (pending rows excluded in the statement)
frontend/lib/sync/data/blobs_table.dart: KDocs for the free and for uploadedAt's meaning
frontend/lib/sync/domain/sync_engine.dart: reachedEndOfLog
frontend/lib/sync/domain/record_handler.dart: addressesNamed hook; addressesNamedAmong KDoc names every asker and held versions
frontend/lib/sync/domain/record_gateway.dart: addressesNamed fan-out
frontend/lib/sync/sync_module.dart: >-
  keepsEveryAttachment (required); wiring of the free and the end-of-log
  gate; attachmentsNotOnDevice, reset on release; a visibleForTesting setter.
frontend/lib/sync/presentation/sync_screen.dart: _PicturesNotOnDevice in the summary; KDoc names the second outside read
frontend/lib/sync/presentation/sync_status_text.dart: picturesNotOnDevice
frontend/lib/notes/domain/note_service.dart: namedAmong includes held versions; addressesNamed, newest note first
frontend/lib/notes/domain/note_record_handler.dart: addressesNamed; blobsIn delegates to NoteAttachment.addressesIn
frontend/lib/notes/domain/note_attachment.dart: addressesIn, a total reader of an attachments list
frontend/lib/notes/data/note_repository.dart: attachmentsNewestFirst; namedAmong asks in statements of 10,000 addresses
frontend/lib/notes/presentation/attachments/attachment_tile.dart: KDoc
frontend/lib/notes/presentation/attachments/blob_image.dart: KDoc no longer says nothing evicts
frontend/lib/app.dart: keepsEveryAttachment: !kIsWeb
```

## Tests

```yaml
ran:
  build_runner: exit 0
  dart_format: clean
  flutter_analyze: No issues found
  flutter_test: 2488 passed (baseline 2431)
  cairn_arch_check: no findings
  cairn_adr_check: no findings
  gate_greps: every line as the plan expects (log has the baseline)
new_or_changed:
  test/sync/attachment_transfers_test.dart: >-
    Covers downloads without drawing (a held version's picture included),
    newest first, the notes-first gate, uploads and wanted addresses before
    the next backlog blob, the slice, and a later pass for names read late.
    Also web off, 410/404 and "Sync now", 5xx and a stalled body against a
    headers timeout and no response, kept-unopenable and refused bytes, the
    count, a silent icon for downloads, and cancellation mid-download.
  test/sync/unnamed_blob_free_test.dart: >-
    Frees an unnamed confirmed picture and keeps named, trashed, held-only
    and pending ones. A name written just before the transaction keeps its
    picture. A store between commit and removal keeps row and bytes, and
    the picture opens offline. Covers cancellation. All of it runs on a
    database whose drift interceptor refuses a statement above 32766
    variables, as the SQLite a phone ships does, and one free goes over
    33,766 addresses.
  test/sync/blob_store_test.dart: >-
    The lock (removeBytes and removeHeld against a half-finished store, a
    throwing store does not block the next), the 410 settle, forgetConfirmed
    and the wanted and refused rules.
  test/sync/blob_service_test.dart: >-
    Kept once hashed (no key, unreadable framing), a mismatch refused for
    the pass, the 410 row kept. Existing tests moved from fetchWanted to
    fetch; three that asserted "kept only once opened" now assert the
    settled rule.
  test/core/api_client_test.dart: >-
    A headers timeout and a body timeout carry their phase, both with a null
    status that classifySyncFailure reads as unreachable; a reset names no
    phase.
  test/sync/sync_engine_test.dart: reachedEndOfLog after a draining pull, and not at the no-advance rail
  test/notes/note_service_test.dart: held versions named, a malformed held payload names nothing and throws nothing, newest-first order
  test/sync/unnamed_blob_drop_test.dart, test/auth/account_screen_test.dart: a pending picture only a held version names is kept, and counted when signing out
  test/sync/sync_screen_test.dart: the count line counts down and says nothing without a count
  test/sync/sync_module_test.dart: a real pass publishes the count and release clears it; with keepsEveryAttachment off, no count and no blob request
  test/notes/attachment_grid_view_test.dart: >-
    The arrival test moved from fetchWanted to fetch. No test in the file
    waits a fixed window of real time any more. Each runs a bounded loop of
    runAsync and pump (500 turns of 10 ms) until the work it checks has
    happened: an address wanted, a picture drawn, both tiles drawn before
    the ask count is read. The two "no glyph" checks wait until the pipeline
    has answered the opens they expect (_CountedPipeline), then pump once
    more.
mutation_checked: >-
  Removing the lock, the notes-first gate, the wanted-before-backlog order,
  the slice, or either side of the failure policy each fails the named test.
  So do chunks of 40,000 in namedAmong. So do, after the grid test's loops,
  BlobDeleted or DecryptionFailure drawing the glyph, a deleted address
  asked for again, and a cache key per provider (log).
not_run: >-
  test_live/ and golden_path_check.py, as the plan says: the wire does not
  change and the golden path attaches no picture. Nothing was checked on a
  device.
```

## Documentation

```yaml
updated:
  doc/adr/0014-attachments-as-content-addressed-blobs.md: >-
    built: full, built_note gone. §5 and §6 say the full copy frees the bytes
    (maintainer, 2026-09-14). §8 gains "the copy follows the notes both ways"
    (maintainer, 2026-09-14). "What a device draws" drops the sentence about
    listing unnamed blobs for inspection.
  frontend/doc/architecture/attachments.md: >-
    Intro, seams, "the device holds what its notes name", the pass SD, notes
    first, the slice, the upload failure line, the blob_deleted line and the
    count. Also "Fetching one back" (kept once hashed, the widened wanted set,
    the answers and the failure policy), a new section on the free and the
    lock, the queued-branch trap's naming table, not_an_act, and "what is not
    here". New trap: "The names a pass read are too old to free by".
  frontend/doc/architecture/attachment-grid.md: when bytes arrive; kept-unopenable; no longer "nothing evicts"
  frontend/doc/architecture/sync-scheduler.md: a pass is short even when the work is not; the timeout trap names timedOutIn
  frontend/doc/slices/notes/notes.md: named means a note row or a held version; addressesNamed
  frontend/doc/architecture/persistence.md: >-
    "Nothing evicts a row" corrected. New trap: "A statement `flutter test`
    binds can be too big for the SQLite a phone ships", bound to
    frontend/lib/*/data/**.
  frontend/doc/architecture/scope-and-limits.md: >-
    It said nothing downloads before drawing, and that a removed picture
    keeps its bytes; both became false.
  doc/adr/README.md: ADR-0014's row says "Accepted, built", as `cairn adr list --table` renders it
  frontend/doc/architecture.md: the attachments.md row names the full copy, the pass order, kept once hashed, the free and the lock
  doc/architecture/wire-contract.md: the client paragraph
left_alone:
  frontend/doc/architecture/sync-status.md: it says downloads report no activity, which still holds; the count is not activity
  ADR-0032: the count is not on SyncStatus (the plan's the_status_shape)
  design notes and ADR-0014's alternatives: dated, per the boundaries
  the tile states table in attachment-grid.md: drawing does not change
```

## Follow-up

```yaml
names_read_every_pass: >-
  Each tick's pass reads every named address and every held row (plan
  Risks). Not measured on a large account.
the_lock_is_one_isolate: >-
  The per-address lock is in memory in the one BlobStore. It would not hold
  if blob storage ever moved to another isolate.
refused_is_the_pass_only: >-
  A tile's open still downloads an address whose bytes did not hash, each
  time it is asked, as before; only the pass skips it.
no_device_check: >-
  golden_path_check.py attaches no picture, so nothing on a device shows the
  full copy or the free.
```
