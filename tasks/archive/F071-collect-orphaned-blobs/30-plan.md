# Plan

## Analysis

**The server half is done and must not be touched.** `F068` built the
listing and `:collect`, rails 3 and 4, and eight tests over them:

```text
backend/.../attachment/AttachmentController.kt   GET /attachment/blobs,
                                                 POST /attachment/blobs:collect
backend/.../attachment/AttachmentService.kt      collect(): rail 3 then rail 4,
                                                 reading `kept` back rather
                                                 than predicting it
backend/.../attachment/AttachmentProperties.kt   collectionGracePeriod = 1h
backend/.../attachment/dto/AttachmentDtos.kt     CollectBlobsRequest/Response,
                                                 account_seq_moved, too_young
backend/src/test/.../BlobCollectionTest.kt       8 cases, all passing
```

**The client half is absent, and every seam it needs is already cut.**

```text
frontend/lib/sync/data/attachment_api_client.dart   upload + download only;
                                                    its own comment says the
                                                    other two are the sweep's
frontend/lib/sync/domain/blob_transport.dart        the port, same two calls
frontend/lib/sync/domain/blob_store.dart:72         returnToPending - written
                                                    by F069, no caller
frontend/lib/notes/data/note_attachments_table.dart the relation, indexed on
                                                    ciphertextHash, and its own
                                                    comment names this sweep
frontend/lib/notes/data/note_repository.dart:526    forget() already drops the
                                                    attachment rows, so a
                                                    purged note releases its
                                                    blobs with no change here
frontend/lib/sync/domain/record_handler.dart:246    blobsIn - the precedent for
                                                    a defaulted domain hook
frontend/lib/sync/domain/record_gateway.dart:356    purgeableRecords - the
                                                    precedent for the fan-out
frontend/lib/sync/data/sync_repository.dart:226     pendingChangeCount - every
                                                    outbox row, held or not
frontend/lib/core/database/key_value_table.dart     where sync's durable
                                                    device facts are declared
```

**Rail 3 costs nothing to satisfy.** `SyncService.pull` sets
`nextCursor = max(lastDelivered, highWaterMark)` on any page below the page
size, and `SnapshotsRepository.maxSeq` is `select last_seq from accounts`.
So the cursor a drained pull leaves behind *is* `accounts.last_seq`, and
`_PulledLog` already carries both it and `drained`.

**No schema change.** The two durable facts are key/value rows, and
`key_value_entries` exists. `build_runner` is therefore not needed for a
table; run it anyway in a switched worktree, because `lib/_gen/` is
per-worktree.

## Implementation Strategy

The sweep is one collaborator in `sync/domain/`, driven from the flush at
the one point where rail 1 and rail 3 are both answerable.

```text
SyncEngine._flush()
  _replayHeld / _fetchFirst
  _pullAll()            -> cursor, drained
  _deliverPendingBlobs()
  _collectOrphanedBlobs(cursor, drained)      <- NEW, here
  _pushQueued(cursor)
  _purgeSuperseded / _purgeFinishedRecords
```

**Why exactly there.** After the pull, because `drained` and the cursor are
rail 1 and rail 3. After the upload, so a blob this device has just
delivered is in the stored set and in the reference set rather than
straddling them. Before the push, because a push allocates sequences and
would leave the observed `seq` stale against an account this device itself
moved.

`BlobCollector` owns the whole decision, so the engine passes facts and
asks no questions:

```dart
Future<void> sweep({required int observedSeq, required bool drained});
```

Inside, in order:

```yaml
1. due?:        lastSweptAt is null, this process has not swept yet, or
                24h have passed. A manual reclaim skips the check.
2. stored set:  the transport drains the listing's pages. A failure here
                ends the sweep having written nothing.
3. heal:        referenced - stored, intersected with the blobs this device
                holds bytes for -> BlobStore.returnToPending. Unconditional.
4. may propose?: drained, the quarantine ledger is empty, no domain holds an
                unapplied version, and pendingChangeCount() == 0.
5. propose:     stored - referenced, in chunks, each carrying observedSeq.
                account_seq_moved ends the sweep; `kept` is not a failure.
6. record:      lastSweptAt and bytes freed, then onSwept.
```

**The reference set is asked of the domains, never read off a table.** A
new hook on `RecordHandler`, defaulted to nothing, and a fan-out on
`RecordGateway` shaped exactly like `purgeableRecords`:

```dart
// RecordHandler
Future<Set<String>> referencedBlobs() async => const {};
Future<bool> holdsUnappliedVersion() async => false;

// RecordGateway
Future<Set<String>> referencedBlobs();      // union
Future<bool> anyDomainHoldsAVersion();      // or
```

Only `NoteRecordHandler` overrides either, delegating to `NoteService` and
so to a new `NoteRepository.referencedBlobHashes()` (a `select distinct` on
`note_attachments`, which is already indexed on the hash) and to the
existing held-versions table. Sync must not import `notes/`; this is the
same inversion `blobsIn` and `isFrozen` already use.

**Shapes rejected on the way:**

```yaml
reading queued outbox payloads into the reference set: >-
  Rejected with the maintainer on 2026-09-11. It would close the
  attach-then-detach hole precisely, at the cost of a decode loop in a
  fifth place and one more thing the gate's reader has to hold in mind.
  Abstaining while the outbox is non-empty is strictly more conservative
  and costs nothing, because an outbox is empty within seconds. The
  abstention is rail 5.
letting the notes domain contribute a held version's hashes: >-
  Rejected: it is more precise than rail 2 and it contradicts ADR-0014 as
  written. Abstaining while an editor holds a version costs seconds.
paging the listing inside BlobCollector: >-
  Rejected. `after` is a wire detail; the port answers with the stored set
  and HttpBlobTransport walks the pages, the way HttpSyncTransport hides
  the push's batching.
putting the reclaim fact on SyncStatus: >-
  Rejected. SyncStatus is the two axes of ADR-0032 plus what is derived
  from them; when this device last tidied up is neither. It rides its own
  ValueListenable on SyncModule, beside nextAttemptAt, which the sync
  screen already reads separately for the same reason.
a Settings -> Maintenance section: >-
  Rejected with the maintainer. The reclaim is a device-local sync-stack
  job and belongs beside `last successful sync`, not among the three
  account-wide preferences Settings holds.
```

## Files to Modify

```yaml
frontend/lib/core/database/key_value_table.dart:
  two new keys and the paragraph saying what they are: when this device
  last swept, and what that sweep freed. Not device-scoped - they describe
  this device's relationship with an account.

frontend/lib/sync/data/dto/attachment_dtos.dart:        NEW
  BlobPageDto, CollectBlobsRequest/Response, KeptBlobDto. A file of its
  own, mirroring sync/data/dto/sync_dtos.dart.

frontend/lib/sync/data/attachment_api_client.dart:
  list(after) and collect(...). Add the accountSeqMoved and blobTooYoung
  codes beside the three that are there. Correct the class comment, which
  currently says these two calls are deliberately absent.

frontend/lib/sync/domain/blob_transport.dart:
  widen the port with storedSet() and collect(...); HttpBlobTransport
  walks the listing's pages and maps account_seq_moved onto a typed
  refusal. Correct the "deliberately narrower" comment.

frontend/lib/sync/domain/blob_collector.dart:                NEW
  the sweep, the cadence, the rails it owns, and the report it produces.

frontend/lib/sync/domain/blob_store.dart:
  a read for "which of these addresses do I hold bytes for", so the heal
  does not fetch bytes it is only counting. No new writer.

frontend/lib/sync/data/blob_repository.dart:
  the query behind it, and a sum of stored sizes if the freed figure is
  taken locally rather than from `collected`.

frontend/lib/sync/data/sync_repository.dart:
  load/save for the two new keys, beside loadLastSuccessfulSync.

frontend/lib/sync/domain/record_handler.dart:
  referencedBlobs() and holdsUnappliedVersion(), both defaulted, both
  documented the way blobsIn is - what the default asserts and why it is
  safe.

frontend/lib/sync/domain/record_gateway.dart:
  the two fan-outs.

frontend/lib/sync/domain/sync_engine.dart:
  a CollectOrphanedBlobs typedef beside DeliverPendingBlobs, required for
  the same reason, called between the delivery and the push.

frontend/lib/sync/sync_module.dart:
  build the collector into the per-session stack, expose reclaimNow() and
  a ValueListenable for the last reclaim. The notifier lives on the module
  and not in the stack, because it outlives a session swap the way the
  tracker does.

frontend/lib/sync/presentation/sync_status_text.dart:
  the sentence, as a pure function of the fact - the house rule that the
  wording is testable without a widget.

frontend/lib/sync/presentation/sync_screen.dart:
  the line and the control, beside "Sync now". Icon-only controls need an
  accessibility label (B012); a TextButton with a word does not.

frontend/lib/notes/domain/note_record_handler.dart:
  the two overrides.

frontend/lib/notes/domain/note_service.dart:
  referencedBlobs() and whether any note is holding a version.

frontend/lib/notes/data/note_repository.dart:
  referencedBlobHashes() - select distinct over note_attachments.
```

Tests, one file per seam, matching what is already in `frontend/test/sync/`:

```yaml
frontend/test/sync/blob_collector_test.dart:  NEW - the rails, the cadence,
                                              the heal, the refusal
frontend/test/sync/http_blob_transport_test.dart: the two new calls, paging
frontend/test/sync/sync_engine_test.dart:     where the sweep sits in a flush
frontend/test/sync/sync_screen_test.dart:     the line and the control
frontend/test/notes/note_attachments_test.dart: the reference-set query,
                                              including a trashed note
frontend/test_live/live_backend_sync_test.dart: upload, list, collect against
                                              a real server - nothing in this
                                              repository has spoken these two
                                              endpoints from Dart before
```

## Task Checklist

1. Baseline: `fvm dart run build_runner build`, then `analyze` and `test`
   green, so every line in the done gate is known to move only with this
   change.
2. DTOs, the two API calls, the two error codes.
3. Widen `BlobTransport`; `HttpBlobTransport` drains the listing's pages
   and names the seq refusal. Test it, paging included.
4. The reference-set and held-version hooks: handler defaults, gateway
   fan-outs, the notes overrides, the repository query. Prove a trashed
   note's hashes are in the set and a purged note's are not.
5. `BlobCollector`, against fakes. Prove, each on its own:
   - a device that is caught up with an empty outbox proposes exactly the
     hashes the stored set has and the reference set does not;
   - each of the four abstentions - not drained, a quarantined record, a
     domain holding a version, a non-empty outbox - proposes nothing;
   - the heal re-pins a referenced hash the account has lost, and does so
     under every one of those abstentions;
   - `kept` leaves the blob alone and is not reported as a failure;
   - `account_seq_moved` ends the sweep with nothing lost;
   - the cadence: a second flush in the same minute sweeps nothing, and
     the manual reclaim sweeps anyway.
6. Wire it into the flush and the module. Prove the sweep runs after the
   blob delivery and before the push, and that a listing failure does not
   fail the flush - being offline is an expected state.
7. The screen: the sentence for "never swept" and for a sweep with a
   figure, and the control.
8. The live case in `test_live/`.
9. Documentation, in the same pass:
   - `doc/adr/0014-...md`: `built: none` -> `full`; a `revised: 2026-09-11`
     entry recording rail 5, the cadence, and that the rails gate the
     proposal while the heal is unconditional. Rail 5 is a new claim and
     came from the maintainer in preparation, which is the authority
     `doc/adr/00-RULES.md` requires for a record carrying a `preference`.
   - `doc/architecture/wire-contract.md`: "What is not built is the
     reference and the sweep" is false in both halves - the reference
     landed with `F078`.
   - `doc/architecture/scope-and-limits.md`: "**Attachments**, per
     ADR-0014" leaves the not-built list. What genuinely remains is audio
     and drawing capture, which are `F073`/`F074`/`F075`.
   - `frontend/doc/architecture/attachments.md`: "Nothing sweeps either"
     becomes the sweep - its rails, its cadence, and the heal.
   - `frontend/doc/architecture/sync-engine.md`: the flush's order gains a
     step.
   - `frontend/doc/architecture/sync-status.md`: the screen gains a line
     that is not derived from `SyncStatus`, which is worth saying where
     the page insists everything else is.
10. `fvm dart format .`, then the done gate.

## Boundaries

- **`backend/` is not touched.** The server half is built and tested;
  every rail this task adds is a client-side abstention. A change under
  `backend/src/` means the plan was wrong and the maintainer should hear
  about it before it is written.
- **The outbox gate is not touched.** `SyncEngine._gate`, `OutboxHold` and
  `blobs-not-yet-stored` keep their behaviour exactly. The gate reads the
  pending-upload set once per pass and that emptiness is load-bearing for
  a phone's battery; rail 5 exists precisely so the sweep never has to ask
  the gate anything.
- **`SyncStatus` gains no field.** ADR-0032 fixes what it carries, and the
  icon, the tooltip and this screen all derive from it. The reclaim fact
  rides beside it, not in it.
- **`blobsIn` keeps its meaning.** It answers for one queued payload and
  the gate is its only caller. The reference set is a different question
  with a different shape, and overloading the hook would make a sweep run
  inside every five-second gate pass.
- **Nothing evicts a blob from the device.** `blobs_table.dart` states
  that as a property the cache size rests on. The sweep removes rows on
  the *server*; `returnToPending` writes `uploadedAt`, and no local byte
  string is deleted by this task.
- **No attachment management screen.** ADR-0014's claim that none is
  needed is why the reference set was worth making cheap. One line and one
  button on a screen that already exists is not one.
- **`NoteRepository.forget` is not touched.** It already drops the
  attachment rows, and its comment already says why.
- **No plaintext hash leaves the device.** `blobs.plaintextHash` is
  device-local by decision (ADR-0014 r3); the sweep speaks only in
  ciphertext addresses.

## Definition of done

```sh
cd frontend && fvm dart format .            # no files rewritten
cd frontend && fvm flutter analyze          # no issues
cd frontend && fvm flutter test             # all green
```

Every line below is about this change rather than about the tree, so the
executor takes its baseline before the first edit and reads the verdict
off the line afterwards:

```sh
# nothing in backend/ moved: the server half is F068's, docs included
cd backend && git diff --stat HEAD -- .

# the sweep exists where the plan puts it, and the engine drives it
grep -n "BlobCollector" frontend/lib/sync/domain/blob_collector.dart \
                        frontend/lib/sync/sync_module.dart
grep -n "CollectOrphanedBlobs" frontend/lib/sync/domain/sync_engine.dart

# the reference set is asked of the domain, not read off a table
grep -rn "referencedBlobs" frontend/lib/sync/domain/record_handler.dart \
                           frontend/lib/notes/domain/note_record_handler.dart
grep -rn "note_attachments\|noteAttachments" frontend/lib/sync/   # nothing

# the four sentences that are no longer true are gone. Each anchor is
# short enough to sit on one line of its own file - a phrase that spans
# the 80-column wrap matches nothing and would pass while being wrong.
grep -n "^built: none" doc/adr/0014-attachments-as-content-addressed-blobs.md
grep -n "What is not built is the reference" doc/architecture/wire-contract.md
grep -n "Nothing sweeps either" frontend/doc/architecture/attachments.md
grep -n "^- \*\*Attachments\*\*, per ADR-0014" doc/architecture/scope-and-limits.md
```

Those four return nothing when the task is done. The wire check needs
a server built from this branch, and the shared stack on `:8080` is
machine-wide:

```sh
cd backend  && BACKEND_PORT=8091 docker compose -p keepclone-f071 up --build -d
cd frontend && fvm flutter test test_live/ \
                 --dart-define=KEEPCLONE_SERVER_URL=http://localhost:8091
cd backend  && docker compose -p keepclone-f071 down -v
```

## Risks

```yaml
the cursor is not last_seq after all:
  what would show it: every proposal comes back account_seq_moved against
    an account nothing else is writing. The live case is what catches it,
    and it is why that case is in the gate rather than optional. The read
    of `SyncService.pull` says it holds; a device that pulled a full page
    and stopped is the case where it does not, which rail 1 excludes.

the sweep never runs on a real device:
  what would show it: the sync screen keeps saying storage has never been
    reclaimed. Five preconditions have to hold at once, and four of them
    are ordinary - but a device with one permanently held outbox row
    (rejected-permanently) satisfies rail 5 never. That is accepted: a
    sibling with a clean outbox sweeps for the account, and a single-device
    account in that state has a louder problem the same screen reports.

the heal loops:
  what would show it: a blob re-uploaded on every sweep. It is re-pinned
    only when the account does not hold it and this device does; the
    upload confirms it, and the next listing finds it. A blob this device
    references and neither side holds cannot be healed - it is logged and
    left, never re-pinned, or the pending set never drains.

a large account's listing:
  what would show it: a sweep that takes seconds on a slow link. 500 rows
    a page, (hash, size) only. It runs at most daily and never on the
    five-second tick; a listing that fails ends the sweep having written
    nothing, and being offline is an expected state, not an error.

the new screen test hangs instead of failing:
  what would show it: `fvm flutter test` never returns. The sync screen
    carries a live countdown and a pulsing icon, and both defeat
    `pumpAndSettle` - the trap is written up under
    `frontend/doc/architecture/sync-status.md#a-live-countdown-and-a-pulsing-icon-both-defeat-pumpandsettle`
    and `B011` is why a stuck widget test fails rather than hangs. Read it
    before writing the case, not after.

the proposal is too big for one request:
  what would show it: a refused body on an account with thousands of
    orphans. Proposed in chunks; a chunk refused with account_seq_moved
    ends the sweep and the rest waits for the next one, which is the same
    answer as a sibling writing halfway through.
```
