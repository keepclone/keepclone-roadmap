# Plan: F083 - one note per attachment, a copy gets its own

## Analysis

### Dedupe, today

```yaml
frontend/lib/sync/domain/blob_service.dart:
  attach: >-
    hashes the plaintext, returns BlobStore.addressForPlaintext when one is
    held, otherwise seals and storeAttached(plaintextHash: ...)
  open: >-
    after a download, storeFetched(plaintextHash: sha256Hex(plaintext))
frontend/lib/sync/domain/blob_store.dart:
  storeAttached / storeFetched / _store: take plaintextHash
  addressForPlaintext: the lookup
frontend/lib/sync/data/blob_repository.dart:
  upsert(plaintextHash:), addressForPlaintext (oldest row wins)
frontend/lib/sync/data/blobs_table.dart:
  plaintextHash column, @TableIndex blobs_by_plaintext_hash, and the
  comments on why the index is not unique
frontend/lib/database/app_database.dart:
  schemaVersion 1, "add a real migration the moment there is an install
  worth migrating" - the column simply goes
```

### The four copies, today

```text
path             caller                            transaction the copy is written in
keepBoth         NoteRecordHandler.resolveFork     SyncEngine._resolveFork (resolve + discardQueued)
                 <- SyncEngine._passGate           (push step of the record flush)
resolveDeleted   NoteRecordHandler.resolveDeleted  RejoinReconciler.run (resolve + forget every
                 <- RejoinReconciler.run           dead record + clear the mark, one txn)
_release         NoteService.endSession (~491),    NoteService's own (copy the local tables out,
                 releaseHeldVersions (app launch)  then write the held version over them)
keepMineOf       ConflictReviewCubit.keepMine      NoteService's own (_chosen over the original,
                                                   trash the copy)
```

What each surviving note is when the copy is made:

```yaml
fork: >-
  the note's own tables. The pull applied the account's version over them
  before the gate ran (RecordHandler.resolveFork's doc says so)
held_release: the held version's payload (HeldNoteVersion)
restore: none. The original is forgotten in the same transaction
keep_mine: the original, which takes the copy's content
```

`endSession` removes the note from `_openNotes` first (~492), then
discards if empty, then reads the held version and releases it. Once the
note is not open, `holdIfEditing` (~553) answers false today, and an
arriving version is applied over the local text, at `endSession` and at
launch. **`B032` closes that before this task runs**: a note already
holding a version holds the next one (the upsert keeps the newest payload
and the first `supersedes`), and `_release` reads the held version inside
its transaction. Read `note_service.dart` as B032 left it, not as quoted
here.

The flush runs `_deliverPendingBlobs` before the rejoin pass and the push,
so a photo added in an offline edit is often uploaded by the time the gate
finds the fork.

`BlobService` is per session (`SyncModule._assemble`). `NoteService` is
app-wide, built by `NotesModule` before `SyncModule` in `app.dart`.
`EditorSession`, `NoteCard` and `AttachmentViewer` already take
`BlobService? Function()`. `notes` may reach `frontend/lib/sync/domain/**`,
so no slice edge is added.

## Implementation Strategy

**1. Dedupe goes.** `attach` seals every time. `plaintextHash` leaves the
table, the index, the repository, the store and both `store*` calls. `open`
stops hashing the plaintext. `build_runner` regenerates
`lib/_gen/database/app_database.g.dart`.

**2. `BlobService.copyHeld(String ciphertextHash) -> Future<String?>`.** It
opens the bytes this device holds at an address and attaches them as a new
blob, returning the new address. It returns null and logs when this device
holds no bytes there (info) or they will not open here (warning). **It never
reaches the transport.** `open` stays as it is for drawing.

**3. The rule, in one `NoteService` step.** `NoteService` takes
`BlobService? Function() blobService`, defaulting to one that answers null.
`NotesModule` takes the same, and `app.dart` passes
`() => _syncModule.blobService`. One step turns a copy's attachment list,
plus the addresses a surviving note names, into the list the copy will
carry. For each entry:

```text
the surviving note names its address   → copyHeld → the new address,
                                         or left off when copyHeld (or the
                                         blob service) answers null
it does not                            → kept as it is (the copy takes it over)
```

A restore passes "every address the branch names" as the surviving set, so
everything is sealed again. The step runs **outside** any transaction. Every
resolution then **writes the list it is handed** and checks nothing again
inside its transaction. Prepare decides, resolve writes. Nothing in the gap
can make a surviving note name an address the copy took over: the flush is
serial, and a local edit only ever adds freshly sealed addresses.

**4. Sync gets one hook per resolution, run before its transaction.** On
`RecordHandler`, beside the method each prepares:

```dart
/// Runs before the transaction [resolveFork] runs in; what it returns is
/// what [resolveFork] is handed. Default: unchanged.
Future<Map<String, Object?>> prepareFork(
  String recordId,
  Map<String, Object?> json,
) async => json;

/// Runs before the transaction [resolveDeleted] runs in; what it returns is
/// what [resolveDeleted] is handed. Default: unchanged.
Future<List<DeletedRecord>> prepareDeleted(
  List<DeletedRecord> deleted,
) async => deleted;
```

`RecordGateway` routes both by kind. `SyncEngine._resolveFork` calls
`prepareFork` before `_transactor.run` and resolves the payload it returned.
`RejoinReconciler.run` calls `prepareDeleted` per kind before its
transaction and resolves what came back.

```yaml
NoteRecordHandler.prepareFork: >-
  the step in (3), against the addresses the note's own tables name now
  (the account's version)
NoteRecordHandler.prepareDeleted: >-
  a branch whose edit is a trashing comes back with no branch, so no copy
  is made of it. Every other branch comes back with every picture sealed
  again. **The trashing rule moves here and out of resolveDeleted**, which
  copies every branch it is handed, as it is handed
keepBoth / resolveDeleted / _writeConflictCopy: >-
  write the attachments they are handed; their doc comments say where the
  list was made. _writeConflictCopy's comment arguing for sharing goes
```

**5. The held release seals while the note is still open.** In
`endSession`, when this process holds a version for the note: read the held
version and the local snapshot, and run the step against the held
version's addresses. Do this **before** `_openNotes.remove`, so a version
arriving meanwhile is held, not applied. Then remove, discard if empty,
read the held version as today, and release it with the prepared list. The
text still comes from the tables inside the transaction, as today.
`releaseHeldVersions` at launch runs the same step before each release.
**Its gap is `B032`'s, and B032 lands first.** Once a held note holds
every arriving version and `_release` reads the held version inside its
transaction, a version that arrives while either path seals is the one
the release writes. The prepared list was computed against the held
version as it was at sealing time. That is still right for a newer one,
for the reason in (3): a newer version cannot name an address the copy
took over.

**6. Keep mine moves the pictures.** `_chosen` takes `copy.attachments` as
they are. In the same transaction the copy's attachment list is emptied
before it is trashed, so its pushed version names none. There is no
`BlobService` and no sealing on this path.

**7. ADR-0014 and the docs say what is built.** §4's "copy an attachment"
block and its sentences become the rules in (3), (4) and (6): seal again
what a surviving note names, take over the rest, a restore seals
everything, Keep mine moves, sealing only from bytes this device holds, and
what cannot be sealed is left off. The block states each reason in a
clause. `alternatives:` gain the rejected shapes marked (maintainer) below,
each with its reason, citing r11, r14 and r15. `built_note` stops listing
F083's half.

The plaintext paragraph leaves `doc/encryption.md`. `attachments.md` loses
"Dedup is local, and the index is not unique" and gains a section on how a
copy gets pictures of its own. That section carries a `trap:` block
(`doc/architecture/traps/schema.yml`) with the claim *a copy's pictures
are decided before the transaction that writes it, and the resolution
writes what it is handed*. It binds `note_service.dart`,
`note_record_handler.dart`, `record_handler.dart`, `sync_engine.dart` and
`rejoin_reconciler.dart`. `outbox-gate.md` and `rejoining-an-account.md`
each gain a sentence on their prepare hook.

Shapes rejected on the way:

```yaml
seal_inside_the_transaction: holds the database for every seal (maintainer)
seal_after_the_transaction: >-
  the rejoin pass forgets the original in the same transaction; after F084
  that deletes the bytes the step needs (maintainer)
download_a_missing_picture: >-
  a transfer inside the record flush (r15); a failing one hides the text or
  loses the picture anyway (maintainer)
copy_waits_for_its_bytes: a note waiting for its bytes (r14) (maintainer)
seal_later_on_the_attachment_loop: >-
  durable owed list, second version, ordering against F084 (maintainer)
seal_every_picture_of_a_copy: >-
  the blob of a photo only the local edit named - often already uploaded
  - is left named by nothing, and after F084 nothing finds it; a second
  seal and upload of up to 10 MiB (maintainer)
seal_the_kept_version_again: >-
  on a device without the bytes the kept note loses them, and the trashed
  copy's blobs go when the trash expires (F084) (maintainer)
recheck_inside_the_transaction: >-
  nothing in the gap can make a surviving note name a taken-over address,
  so a second rule inside the transaction would be a second place to agree
one_generic_prepareBranch_hook: >-
  the two resolutions differ in what they copy; one hook would need to be
  told which it prepares
clean_up_seals_whose_transaction_failed: >-
  only a crash or a database failure leaves them; the sweep collects them
  before F084, and F085 stops uploading a blob no note names
```

## Files to Modify

```yaml
frontend/lib/sync/data/blobs_table.dart: drop plaintextHash, its index, its comments
frontend/lib/sync/data/blob_repository.dart: drop addressForPlaintext and the upsert argument
frontend/lib/sync/domain/blob_store.dart: drop plaintextHash from store*, drop addressForPlaintext
frontend/lib/sync/domain/blob_service.dart: attach without lookup, open without plaintext hash, copyHeld
frontend/lib/_gen/database/app_database.g.dart: regenerated
frontend/lib/sync/domain/record_handler.dart: prepareFork, prepareDeleted
frontend/lib/sync/domain/record_gateway.dart: route both
frontend/lib/sync/domain/sync_engine.dart: _resolveFork prepares before its transaction
frontend/lib/sync/domain/rejoin_reconciler.dart: run prepares before its transaction
frontend/lib/notes/domain/note_record_handler.dart: the two note overrides
frontend/lib/notes/domain/note_service.dart: >-
  blobService, the step, endSession ordering, releaseHeldVersions,
  _release, resolveDeleted (no trashing rule), keepMineOf/_chosen (move,
  empty the copy's list), doc comments, detach's "another note may hold"
  reason
frontend/lib/notes/notes_module.dart: take and pass blobService
frontend/lib/app.dart: pass () => _syncModule.blobService
frontend/lib/notes/domain/editor_session.dart: "another note may hold" reason (~231)
frontend/lib/notes/presentation/attachments/attachment_viewer.dart: the same (~14)
frontend/test/support/test_services.dart: wire a blob service into NoteService
frontend/test/sync/blob_service_test.dart: dedupe tests become two-address tests; copyHeld
frontend/test/sync/blob_store_test.dart: plaintext arguments and lookup tests go
frontend/test/sync/http_blob_transport_test.dart: "a dedup hit" wording (~141)
frontend/test/notes/attach_image_test.dart: "one blob and one entry" (~153) becomes two
frontend/test/notes/note_attachments_test.dart: the "a conflict" group; plaintextHash (~196)
frontend/test/notes/note_service_test.dart: resolveDeleted tests that pass a trashing branch
frontend/test/notes/attachment_viewer_test.dart: plaintextHash, "another note may hold" (~193)
frontend/test/sync/blob_collector_test.dart: plaintextHash (~206)
frontend/test/sync/outbox_gate_test.dart, rejoin_reconciliation_test.dart: the hooks
doc/adr/0014-attachments-as-content-addressed-blobs.md: §4, alternatives, built_note
doc/encryption.md: the plaintext-hash paragraph (~265)
frontend/doc/architecture/attachments.md: dedup section out, copy section and trap in, ~218 reason
frontend/doc/architecture/attachment-grid.md: "Another note may hold" reason (~166)
frontend/doc/architecture/persistence.md: the blobs paragraph (~110)
frontend/doc/architecture.md: the attachments index row ("why dedup is local")
frontend/doc/architecture/outbox-gate.md: prepareFork
frontend/doc/architecture/rejoining-an-account.md: prepareDeleted
# added during execution (see 40-log.md)
frontend/lib/notes/data/note_repository.dart: addAttachment's "what content addressing already says" sentence
frontend/lib/sync/data/attachment_api_client.dart: upload's "the same image on a second note" reason for a 200
frontend/test/support/test_blobs.dart: addressesNamedByTwoNotes, and UnreachableBlobServer moved out of test_services
frontend/test/notes/editor_session_test.dart: the held-release tests, beside B032's
```

## Task Checklist

1. Record the baseline: `fvm flutter analyze`, `fvm flutter test`, and the
   greps in the Definition of done.
2. Remove dedupe from the table, the repository, the store and the service.
   Run `build_runner`, and fix what the compiler names.
3. Prove: the same bytes attached twice are two addresses and two rows,
   including across a restarted service. The same picture attached twice
   to one note gives two entries.
4. Add `copyHeld`, and prove: the copy opens to the same plaintext at
   another address. Bytes not held give null with no transport call. Bytes
   that will not open give null.
5. Add the step and its `blobService` wiring (module, `app.dart`,
   `test_services.dart`).
6. Add `prepareFork` / `prepareDeleted` to `RecordHandler`, the gateway,
   the engine and the reconciler. Implement them in `NoteRecordHandler`,
   and move the trashing rule from `resolveDeleted` into `prepareDeleted`.
7. Reorder `endSession` and prepare `releaseHeldVersions`. Make Keep mine
   move the pictures.
8. Prove, through the real boundary where one exists (the gate, the rejoin
   pass, `endSession`, the review cubit):
   - fork and held release: a picture only the local edit named keeps its
     address and only the copy names it. A picture the surviving note
     names gets a new address on the copy that opens to the same
     plaintext. The surviving note's pictures are untouched.
   - restore: every picture on the copy has a new address that opens. A
     trashing edit makes no copy and seals nothing.
   - Keep mine: the kept note names the copy's addresses, the trashed copy
     names none, and it works with no blob service and no bytes.
   - a picture to be sealed whose bytes are not held, or will not open, is
     left off. The copy exists and nothing was downloaded.
   - with no blob service, a fork or held-release copy still takes over
     what it may and leaves off what it would seal.
   - no blob is sealed while the resolving transaction is open.
   - a version arriving while `endSession` seals is held, not applied, and
     is the version the release writes.
   - after each path, no address is named by two notes.
9. Rewrite ADR-0014 §4, its alternatives and `built_note`. Then the
   encryption spec, `attachments.md` with the trap, `persistence.md`,
   `attachment-grid.md`, `architecture.md`, `outbox-gate.md` and
   `rejoining-an-account.md`. Fix the "another note may hold" reasons.
10. `fvm dart format .`, then the Definition of done.

## Boundaries

```yaml
do_not_delete_bytes: >-
  detach, deleteForever, forget, the trash window and BlobCollector keep
  exactly today's behaviour. Keep mine emptying the copy's list and a held
  release writing over a taken-over picture delete nothing. Only the
  stated reason for "the bytes stay" changes. Deleting is F084.
do_not_touch_the_hold: >-
  OutboxHold.blobsNotYetStored, RecordHandler.blobsIn, _awaitsBlobs,
  pendingBlobUploads and _deliverPendingBlobs stay, and so does where
  uploads run. That is F085.
do_not_change_download_behaviour: open keeps downloading on demand; nothing pre-fetches (F086)
copies_never_reach_the_transport: no path added here calls BlobTransport, directly or through open
no_seal_inside_a_transaction: >-
  keepBoth, resolveDeleted, _writeConflictCopy, _writeWholeNote, _release's
  transaction body, keepMineOf and anything else inside _transactor.run
  never call copyHeld or attach
the_hold_rule_is_B032s: >-
  holdIfEditing's conditions, HeldNoteVersionRepository and where _release
  reads the held version stay as B032 left them. This task only moves the
  seal ahead of _openNotes.remove.
resolution_atomicity_stays: >-
  _resolveFork's resolve + discardQueued and RejoinReconciler.run's
  resolve + forget + forgetRejoinReconciliation stay one transaction each
other_record_kinds_unchanged: labels, settings and devices handlers do not override the hooks
editor_and_text: >-
  a copy's or kept version's text, labels, colour, rank, forkedFrom and
  copyCause do not change; only attachment lists do
backend: untouched; its "dedup hit" wording is the grace-window paragraph F084 rewrites
design_notes: not edited
no_migration: schemaVersion stays 1
```

## Definition of done

```sh
cd frontend && fvm flutter analyze                    # No issues found
cd frontend && fvm flutter test                       # all green

# dedupe is gone from code and tests
grep -rn "plaintextHash\|plaintext_hash\|addressForPlaintext\|blobs_by_plaintext_hash" \
  frontend/lib frontend/test                          # nothing

# and from the docs and tests that described it
grep -rni "dedup" frontend/lib/sync/domain/blob_service.dart \
  frontend/lib/sync/domain/blob_store.dart frontend/lib/sync/data/blobs_table.dart \
  frontend/lib/sync/data/blob_repository.dart \
  frontend/doc/architecture/attachments.md frontend/doc/architecture/persistence.md \
  frontend/doc/architecture.md doc/encryption.md \
  frontend/test/sync/blob_service_test.dart frontend/test/sync/http_blob_transport_test.dart \
  frontend/test/notes/attach_image_test.dart          # nothing
grep -n "plaintext" doc/encryption.md                 # nothing
grep -rni "another note may\|same blobs, which is what content" \
  frontend/lib frontend/doc frontend/test             # nothing

# the trashing rule lives in one place, and keep mine needs no bytes
grep -n "trashedAt != null" frontend/lib/notes/domain/note_record_handler.dart  # one hit
grep -n "copyHeld" frontend/lib/notes/domain/note_record_handler.dart           # nothing
# the ADR says what is built
grep -n "else download\|local first" \
  doc/adr/0014-attachments-as-content-addressed-blobs.md   # nothing
grep -n "prepareFork\|prepareDeleted" frontend/lib/sync/domain/record_handler.dart  # both
cairn arch check                                      # clean; the trap is bound
cairn adr check                                       # clean
```

## Risks

```yaml
the_hook_prepares_a_payload_it_does_not_resolve: >-
  if SyncEngine resolves the frozen contentJson rather than the prepared
  payload, the copy names the original's addresses and every test calling
  keepBoth directly still passes. Only a test through the gate that
  compares the two notes' addresses shows it.
trashing_branch_copied: >-
  with the rule moved to prepareDeleted, a caller reaching resolveDeleted
  without the hook copies a trashing edit. Shown by the rejoin test that
  goes through the reconciler.
taken_over_picture_deleted_elsewhere: >-
  a picture the other device removed and the local edit kept moves to the
  copy as it is. After F084 the server has already deleted it, so siblings
  do not draw it. That follows ADR-0014's "deletion is final" and is not
  a defect here.
orphan_seals: >-
  a crash or database failure between sealing and commit leaves pending
  blobs no note names: collected by the sweep before F084, uploaded and
  kept between F084 and F085, dropped after F085. Accepted.
tests_leaning_on_one_address: >-
  tests that expect one row per picture, or share an address between
  notes, fail. Fix the test to the new rule, never the rule to the test.
```
