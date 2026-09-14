# Result: F077

## Commit

```text
feat(sync): say that the account is full, and which picture is too large

A push refused account_full was held for good with "report" as its
remedy, a 507 on an upload was retried as a failing server, and a picture
past the server's per-blob limit went up again on every pass and launch.

A full account is now one state of the session: nothing that adds bytes
goes out, everything that frees space still does, storage is read to find
room, and what waited then goes out on its own. The icon and the sync
screen say so and show what the account stores; a note with an edit
waiting wears a grey mark. A picture refused as too large is marked on
its tile, never sent again on its own, and "Sync now" tries it once.

Closes F077
```

## Summary

The client now answers the three things `F035` taught the server to say.

```yaml
full_account:
  entered_by: a push naming account_full, or a 507 account_full on upload
  state: AccountStorage, one per session, shared by SyncEngine and
    AttachmentTransfers; in memory, so a launch finds out on its first
    refused write
  while_full: no push and no upload; deletes, pull, gate, both purges and
    downloads carry on; rows stay queued and hold nothing
  room: a read of GET /account/storage finding less than the baseline
    (the read right after the refusal), a higher limit, or no limit
  reads: after the refusal, after this device frees something, once a
    minute from the flush, after "Sync now"'s flush, when the sync screen
    opens
  shown: broken + alarm + SyncRemedy.freeSpace on the icon; the sync
    screen's explanation and storage line/bar; a grey cloud_off marker on a
    card with an unheld queued row; "Not uploaded yet, waiting for space"
    on a pending picture and a caption in the viewer; no banner
too_large:
  marked: blobs.refused_too_large_at, written on blob_too_large; the row
    stays pending
  skipped: by the transfer pass's choice of upload only
  retried: once per "Sync now" (the next pass to start clears every mark)
  shown: a red "!" badge on the tile, a caption beside the viewer's Delete,
    and a card per note on the sync screen that opens the note through
    SyncModule.openRecord (app.dart pushes the editor)
old_holds: a row an older build held rejectedPermanently/account_full is
  released by the gate
```

Where to look first: `sync/domain/account_storage.dart` (the whole rule),
`SyncEngine._pushQueued` / `_holdRejected` / `_gate`, and
`AttachmentTransfers._nextUpload`.

Four places the work departed from the plan, all logged with the reason:
"Sync now" reads storage after its flush rather than beside it (a 401 on
the side read pre-empted the flush's own outcome); an answer that does not
parse is a read that did not come back (`UnreadableStorageFigure`); the
module method is `recordsHoldingTooLargeUploads`; a full account also ends
the pass's uploads rather than asking again before every download.

**An existing dev install needs a reinstall**: `blobs.refused_too_large_at`
is folded into the one schema version, as `F084` and `F085` did.

## Changes

```yaml
frontend/lib/sync/domain:
  account_storage.dart: new; AccountStorage, AccountStorageFigure, the room
    rule, the `accountFull` wire constant
  account_storage_transport.dart: new; the port, its HTTP implementation,
    UnreadableStorageFigure
  sync_engine.dart: account_full holds nothing and refuses the storage once
    per push, after the push's bookkeeping; mayAddBytes before the gate on
    every flush; freed() after answered deletes and after purges; the gate
    releases old account_full holds; DeliverBlobDeletes answers a count
  blob_service.dart: upload takes onAccountFull; 507 stops the pass,
    blob_too_large marks and goes on; deletePending answers a count;
    tooLargeUploads/retryTooLarge pass-throughs
  blob_store.dart: markTooLarge, clearTooLarge, tooLargeAddresses,
    watchTooLarge
  attachment_transfers.dart: storage gate on uploads, skips too-large rows,
    retryTooLargeOnce taken by the next pass
  sync_scheduler.dart: syncNow tries once, retries too large once, reads
    storage after the flush unless it met a refused session
  sync_activation.dart: SyncActive carries the storage
  sync_status.dart: accountFull, waitingRecordIds (only while full),
    freeSpace, isOnlyTheAccountFull; health/loudness/remedy rules
  sync_status_tracker.dart: listens to accountFull, reads unheld record ids
    while full
  record_handler.dart, record_gateway.dart: recordsNamingAmong and
    RecordNamingBlobs
  outbox_hold.dart: docs only
frontend/lib/sync/data:
  account_storage_api_client.dart: new; GET /account/storage
  dto/sync_dtos.dart: AccountStorageDto, limit optional
  blobs_table.dart: refused_too_large_at
  blob_repository.dart: the column's writes, reads and watch
  sync_repository.dart: unheldRecordIds
frontend/lib/sync/sync_module.dart: assembles the storage; accountFull,
  accountStorage, readAccountStorage, tooLargeUploads,
  recordsHoldingTooLargeUploads, openRecord (required OpenRecord), and a
  test seam reportAccountStorage
frontend/lib/sync/presentation:
  sync_status_text.dart: the freeSpace sentence, the explanation, the quiet
    inbound sentence, storage formatting (bytesFor, storageUsedFor,
    storageFractionFor)
  record_attention_text.dart: waitingMessagesFor, tooLargeSentenceFor
  sync_screen.dart: explanation, storage line and bar read on open,
    too-large record cards
frontend/lib/notes:
  data/note_repository.dart, domain/note_service.dart,
  domain/note_record_handler.dart: notesNamingAmong -> recordsNamingAmong
  presentation/notes_list: waitingMessage marker, in the height prediction
  presentation/attachments: AttachmentWatch gains tooLarge and accountFull;
    UploadBadge/UploadStateBuilder with the red mark and the labels; viewer
    captions
  presentation/note_editor/note_editor_screen.dart: builds the watch
frontend/lib/app.dart: openRecord pushes NoteEditorScreen for a note
frontend/test: account_storage_test, full_account_test (new),
  support/test_storage.dart (new); new cases in the transfers, blob
  service, scheduler, module, status, tracker, attention, sync screen,
  icon, banner, card, metrics, grid, list, viewer and app tests; every
  construction site updated
frontend/test_live/live_backend_sync_test.dart: the storage read on every
  run; the bounded run's full-account case
```

## Tests

```yaml
flutter analyze: No issues found
dart format: 0 changed on the second run
flutter test: 2578 passed, 0 failed (baseline 2488)
cairn arch check: no findings
cairn adr check: no findings
live_unbounded: >-
  BACKEND_PORT=8091 docker compose -p keepclone-f077, test_live/ with
  KEEPCLONE_SERVER_URL=http://localhost:8091: 16 passed
live_bounded: >-
  KEEPCLONE_ACCOUNT_STORAGE_DEFAULT_BYTES=4096 BACKEND_PORT=8092 -p
  keepclone-f077-bounded, test_live/ with the matching
  KEEPCLONE_STORAGE_LIMIT_BYTES=4096: 2 passed (the stack assertion and the
  full-account case: push refused and queued, 507 account_full on upload,
  a purge frees room, what waited is stored). 4096 was enough; the plan's
  figure stands
wrong_stack: each run was also pointed at the other kind of stack and
  failed at "the stack bounds an account exactly as this run was told"
greps:
  "'account_full'": account_storage.dart only
  SyncRemedy.freeSpace: sync_status.dart, sync_status_text.dart
  refusedTooLargeAt: blobs_table.dart, blob_repository.dart, and drift's
    generated lib/_gen/database/app_database.g.dart, which the grep line
    did not except
  "Until it lands": nothing
  built_note in ADR-0028: nothing
  sync importing notes: nothing
  blob in golden_path_check.py: nothing
by_hand: nothing run on a device
```

## Documentation

```yaml
updated:
  doc/adr/0028-outbox-gate.md: built full, built_note removed
  doc/adr/README.md: 0028 built
  doc/adr/0032-what-the-app-says-about-sync.md: 2026-09-14 revision (full
    account broken/alarm/freeSpace, not systemic, the screen and the mark);
    the "What the user sees" broken row names free space
  doc/architecture/wire-contract.md: what the client does with account_full
    and blob_too_large, replacing "Until it lands"
  doc/architecture/scope-and-limits.md: only F041's half of the storage gap
    is left
  doc/toolbox.md, frontend/README.md: the bounded-stack live run
  frontend/doc/architecture.md: index rows
  frontend/doc/architecture/sync-status.md: the full state, freeSpace, the
    waiting mark, the storage line, remedy order
  frontend/doc/architecture/sync-engine.md: the flush diagram and "A full
    account pauses the push and nothing else", with the read moments
  frontend/doc/architecture/sync-scheduler.md: "Sync now" tries once, and a
    trap: a request sent beside the flush can sign the device out before
    the flush says why
  frontend/doc/architecture/outbox-gate.md: a full account is not a reason;
    old holds released
  frontend/doc/architecture/attachments.md: the refusal table and "A full
    account and a picture too large"
  frontend/doc/architecture/attachment-grid.md: the labels while full, the
    red mark, the viewer captions
  frontend/doc/architecture/notes-list.md: three things want the marker slot
left_alone:
  - ADR-0016's revisions, ADR-0014's alternatives and the design notes
    (dated records, per the plan's boundary)
  - backend/ (the wire was read as documented; no disagreement found live)
  - frontend/tool/golden_path_check.py (reads no blob table)
```

## Follow-up

- **`limit_until` is parsed nowhere.** The DTO reads only `total_bytes` and
  `limit_bytes`; saying when a plan's limit lapses is `F082`'s.
- **A trashed note's too-large picture cannot be deleted from the note the
  sync screen opens.** The editor is read-only in the trash, so its viewer
  offers no Delete; the user restores the note first. Not a new gap — every
  edit of a trashed note works that way — but the sync screen's sentence
  says "Delete it from its note" without saying so.
- **The systemic banner's sentence can name a full account.** A systemic
  hold beside a full account raises the banner, whose text appends
  `sentenceFor(status)` — which then reads "Your account is out of
  storage." after "Something this account itself depends on is held".
  Both facts are true; the pairing reads oddly.
