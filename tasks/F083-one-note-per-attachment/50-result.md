# Result: F083

## Commit

```text
feat(notes): give every attachment one note, and a copy its own pictures

The same picture attached twice was one blob, and a conflict copy, a
released held version, a restored note and a version kept from review
all named the other note's blobs. That was harmless while only a sweep
deleted anything. Once removing a picture deletes it, deleting the copy
would take the original's picture with it.

Attaching now always seals a new blob, and the plaintext hash is gone.
A copy seals again what the note that stays still names, using only
bytes this device holds, and takes over the rest. A restore seals
everything, and keep mine moves the addresses. Sealing runs before the
transaction that writes the copy, through new prepare hooks on the
record handler.

Closes F083
```

## Summary

Two ways a blob could end up on two notes, both gone.

```yaml
dedupe: >-
  BlobService.attach seals every time. plaintextHash left the table, its
  index, the repository, the store and the download path. schemaVersion
  stays 1
copies:
  fork:         a picture the account's version names is sealed again; one only the edit named moves
  held_release: the same, with the held version as the note that stays
  restore:      every picture sealed again; a trashing edit gets no copy
  keep_mine:    the kept note takes the copy's addresses, the copy is trashed naming none, nothing sealed
sealing:
  what:  BlobService.copyHeld opens bytes this device holds and attaches them again
  never: the transport. No bytes, bytes that will not open, or nobody signed in -> left off (logged), copy still made
  when:  before the transaction that writes the copy; NoteService._ownAttachments throws inside one
hooks:
  RecordHandler.prepareFork / prepareDeleted: >-
    default unchanged; routed by RecordGateway; SyncEngine._resolveFork and
    RejoinReconciler.run call them before their transaction and resolve
    what came back
  NoteRecordHandler: >-
    prepareFork rewrites the payload's `attachments`; prepareDeleted now
    holds the trashing rule (moved out of NoteService.resolveDeleted) and
    seals every other branch's pictures
release: >-
  endSession seals before _openNotes.remove; releaseHeldVersions seals
  before each release. _release writes the list it is handed
wiring: NoteService and NotesModule take `BlobService? Function()`; app.dart passes the sync module's
```

Where to look: `note_service.dart` (`_ownAttachments`, `endSession`,
`_attachmentsForReleaseCopy`, `keepMineOf`), `note_record_handler.dart`
(the two hooks), `sync_engine.dart` `_resolveFork`, and the gate test group
"a forked edit holding pictures".

## Changes

```yaml
frontend/lib/sync/data/blobs_table.dart: no plaintextHash column, no index
frontend/lib/sync/data/blob_repository.dart: upsert without plaintextHash; addressForPlaintext gone
frontend/lib/sync/domain/blob_store.dart: storeAttached/storeFetched without plaintextHash; lookup gone
frontend/lib/sync/domain/blob_service.dart: attach seals every time; open stores no plaintext hash; copyHeld
frontend/lib/sync/domain/record_handler.dart: prepareFork, prepareDeleted, and what resolve* are handed
frontend/lib/sync/domain/record_gateway.dart: prepareFork (returns the row's own string when unchanged), prepareDeleted
frontend/lib/sync/domain/sync_engine.dart: _resolveFork prepares, then resolves the prepared payload
frontend/lib/sync/domain/rejoin_reconciler.dart: run prepares every kind's records before its transaction
frontend/lib/notes/domain/note_record_handler.dart: prepareFork, prepareDeleted (the trashing rule), _naming
frontend/lib/notes/domain/note_service.dart: >-
  blobService; attachmentsForForkCopy, attachmentsForRestoredCopy and the
  step _ownAttachments with its transaction guard; _sealedAgain, which
  logs a picture left off for nobody being signed in (copyHeld logs the
  other three); an injected Logger; endSession and
  releaseHeldVersions seal before releasing; _release and
  _writeConflictCopy write the list they are handed; resolveDeleted copies
  every branch it is handed; keepMineOf empties and trashes the copy in one
  queued write; detach's reason and every comment arguing for sharing
frontend/lib/notes/notes_module.dart: takes and passes blobService
frontend/lib/app.dart: blobService: () => _syncModule.blobService
frontend/lib/notes/domain/editor_session.dart: detachBlob's reason
frontend/lib/notes/presentation/attachments/attachment_viewer.dart: the same reason
frontend/lib/notes/data/note_repository.dart: addAttachment's comment on the same bytes attached again
frontend/lib/sync/data/attachment_api_client.dart: what a 200 on upload means
frontend/test/support/test_services.dart: optional blobService (a signed-in pipeline over blobStore by default) and noteLogger
frontend/test/support/test_blobs.dart: addressesNamedByTwoNotes; UnreachableBlobServer
frontend/test/sync/blob_service_test.dart: two-address attach tests; copyHeld group
frontend/test/sync/blob_store_test.dart: plaintext arguments and the three lookup tests gone
frontend/test/sync/http_blob_transport_test.dart: a 200 named without "dedup"
frontend/test/sync/blob_collector_test.dart: plaintext argument gone
frontend/test/sync/outbox_gate_test.dart: group "a forked edit holding pictures" (4); the signed-out one checks the log line
frontend/test/sync/rejoin_reconciliation_test.dart: restore with pictures; trashing edit seals nothing
frontend/test/notes/editor_session_test.dart: group "with pictures on the note" (4)
frontend/test/notes/note_attachments_test.dart: the conflict group through ConflictReviewCubit; sharing test deleted
frontend/test/notes/attach_image_test.dart: the same picture twice is two blobs and two entries
frontend/test/notes/attachment_viewer_test.dart: plaintext argument and the reason
```

## Tests

```yaml
fvm flutter analyze: No issues found
fvm flutter test: All tests passed (2325; baseline 2313)
new:
  blob_service_test: >-
    same bytes twice -> two addresses (and across a restart); a downloaded
    picture attached here is its own blob; copyHeld keeps the plaintext at
    another address; answers null, with no download, for bytes not held;
    null for bytes no key opens; null for bytes that are not a blob
  outbox_gate_test (through SyncEngine.flush): >-
    the copy seals again what the note names and takes over the rest;
    leaves off an unheld and an unopenable picture, still copies, reaches
    no blob server; with nobody signed in still takes over and logs one
    info line for the picture it left off; no seal while a transaction is
    open
  rejoin_reconciliation_test (through the reconciler): >-
    a restored copy has new addresses for every picture and each opens; a
    trashing edit makes no copy and adds nothing pending
  editor_session_test: >-
    a closing editor and the launch release seal what the held version
    names and hand over the rest; with nobody signed in, only the rest; a
    version arriving while the closing editor seals is held (the note
    still reads "shared" inside the seal) and is the one released
  note_attachments_test (through ConflictReviewCubit.keepMine): >-
    the kept note names the copy's addresses, the trashed copy names none
    and its queued version too, nothing pending; the same signed out with
    no bytes; a copy restored from the trash has no pictures
  two_notes_check: one test per path (fork, restore, closing and launch release, keep mine) also checks addressesNamedByTwoNotes is empty
risk checks: >-
  eight single-guarantee breaks in scratch copies, results in 40-log.md.
  Each failed the tests it should, except sealing after _openNotes.remove,
  which no test can see: since B032 the note holds the version either way
done gate greps: all as the plan expects (plaintextHash etc. nothing; dedup
  nothing; plaintext in encryption.md nothing; "another note may" nothing;
  "trashedAt != null" one hit, note_record_handler.dart:205; copyHeld in the
  handler nothing; "else download|local first" nothing; prepareFork and
  prepareDeleted both in record_handler.dart)
cairn arch check: no findings (the trap binds; cairn context on sync_engine.dart and note_service.dart lists it)
cairn adr check: no findings
not run: the by-hand stack checks, which the plan does not name
```

## Documentation

- **ADR-0014.** §4 is now the four rules as a block, each with its reason,
  plus two paragraphs: seal only from bytes this device holds (r15), and
  decide before the transaction. Four product-level rejected shapes were
  added to `alternatives`, citing r11, r14 and r15: sealing every picture
  of a copy again, sealing the kept version again, downloading a missing
  picture, and a copy that waits for its bytes. The cost bullet now says a
  copy costs a seal and an upload. `built_note` no longer lists F083's
  half. No `revised` date was added, because 2026-09-13 is already there.
- **`doc/encryption.md`.** The plaintext-hash paragraph is gone. The
  address paragraph now says every blob has its own content key, so the
  same image on two notes is two blobs.
- **`frontend/doc/architecture/attachments.md`.** "Every attach is a blob
  of its own" takes the dedup section's place. A new section, "A copy gets
  pictures of its own", carries the trap *A copy's pictures are decided
  before the transaction that writes it, and the resolution writes what it
  is handed*. It binds the five files the plan names. The three
  implementation shapes that lost (sealing inside the transaction, sealing
  after it, sealing later on the attachment loop) are listed under the
  trap rather than in the ADR. `copyHeld` was added to the seams block,
  and detach has its new reason.
- `persistence.md`, `attachment-grid.md`, `architecture.md` (index row),
  `outbox-gate.md` and `rejoining-an-account.md` were updated as planned.
- **Left alone on purpose:**
  - ADR-0034 r3 still says "copying one seals them again". Its argument, that
    a copy reads the note's list, still holds.
  - `wire-contract.md` and the backend's "uploading the same bytes twice"
    describe an idempotent server upload. That is F084's grace-window text.
  - `blob_image.dart` and `attachment-grid.md` still say two accounts sharing
    an address hold the same blob. That is about the image cache key, not
    about notes.
  - Design notes were not edited.

## Follow-up

- **F084 gains the keep-mine gap** (description context, an open question
  and its `ai_confidence_reason`; the store edit is not committed, because
  roady commits only a task's own status changes). `keepMineOf` drops a
  picture only the original had from the original's list, and once F084
  removes the sweep nothing deletes it. The rule, from the maintainer: a
  local write that drops an entry deletes that blob, unless the same write
  moved it to another note. The open question added with it: applying the
  account's version on the fork path drops a picture that only the queued
  edit names, one transaction before the gate moves it to the copy, so the
  rule must not delete there.
- **The detach reason is interim.** F084's acceptance criteria already
  cover rewriting it.
