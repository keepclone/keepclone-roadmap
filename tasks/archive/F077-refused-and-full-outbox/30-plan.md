# Plan: F077

## Analysis

What the client does today, after `F084`, `F085` and `F086`:

```yaml
push_refused_account_full:
  where: frontend/lib/sync/domain/sync_engine.dart _holdRejected
  does: >-
    holds the row as OutboxHold.rejectedPermanently with errorType
    account_full. _gate filters those rows out for good, and
    SyncStatus._remedyOf answers SyncRemedy.report for them.
upload_507:
  where: frontend/lib/sync/domain/blob_service.dart _answerRefusedUpload
  does: >-
    account_full is neither blob_deleted nor _isRefusal, so the upload
    answers false. AttachmentTransfers._upload sets uploadsStopped, the
    blob stays pending, and the next pass sends it again. Nothing is shown.
upload_blob_too_large:
  where: blob_service.dart _isRefusal
  does: >-
    logged severe, the pass goes on, and the row stays pending
    (blobs.uploaded_at null). _Pass.tried is per pass, so every pass sends
    up to 10 MiB again, and so does every launch.
storage_figure:
  does: >-
    nothing on the client calls GET /account/storage. The endpoint and its
    fields are in backend/doc/architecture/api.md ("GET /account/storage
    says what an account holds, blindly"). limit_bytes and limit_until are
    absent, not null, when nothing bounds the account.
status:
  where: sync_status.dart, sync_status_tracker.dart
  does: >-
    SyncStatus.from derives health, loudness, severity and remedy from
    held rows, quarantine, updateRequired and the last outcome.
    updateRequired is a ValueListenable owned by the scheduler that the
    tracker listens to, which is the shape a full account needs.
    inboundImpact is non-null for every unhealthy status.
flush_order:
  where: SyncEngine._flush
  is: >-
    _deliverBlobDeletes, _replayHeld, _fetchFirst, (rejoin), _pullAll,
    _pushQueued (the gate, then _deliver), _purgeSuperseded,
    _purgeFinishedRecords
what_frees:
  - BlobService.deletePending (picture removed, note left the device)
  - SyncEngine._purgeFinishedRecords (delete forever, empty trash, the
    trash window; NoteService._requestPurge withdraws the queued snapshot,
    so emptying the trash needs no push)
  - SyncEngine._purgeSuperseded (versions of kinds that keep only the
    newest). Deleting a note's history is F088's and not built.
transfers:
  where: attachment_transfers.dart
  is: >-
    per session, in SyncActive beside the engine. _nextUpload picks the
    oldest named pending blob; downloads follow. SyncScheduler starts a
    pass on each tick and on syncNow.
marks:
  card: >-
    NoteCard._marker picks _AttentionMarker (sync_problem, warning amber)
    or _CopyMarker, both in one slot beside the title; NoteCardMetrics
    .heightOf takes `marked`, which _NotesMasonry computes from
    attentionMessages and copyMarks.
  tile: >-
    UploadBadge (upload_badge.dart) reads AttachmentWatch.pendingUploads,
    label "Not uploaded yet"; drawn by AttachmentTile and by
    AttachmentViewer._Picture in the page corner.
  viewer_delete: AttachmentViewer's app-bar Delete, which asks first (F084)
opening_a_note: >-
  sync/ may not import notes/ (frontend/doc/slices/sync/sync.md). The
  editor is opened only from notes presentation today
  (NotesListScreen, TrashScreen). app.dart is the composition root and
  may reach both.
which_note_names_a_blob: >-
  RecordHandler.addressesNamedAmong answers whether an address is named,
  not by which record. One attachment belongs to one note (ADR-0014), so
  the note handler can answer "which note" exactly.
schema: >-
  one schema version (frontend/doc/architecture/persistence.md): a column
  is folded into the table definition, as F084 and F086 did, and
  schemaVersion stays 1 with no migration. An existing dev database lacks
  the new column, so existing dev installs need a reinstall, as with F085.
  tool/golden_path_check.py reads no blob table.
```

## Implementation Strategy

### The full state is one small object per session

```text
CD  sync/domain
                                   +-------------------------+
 SyncEngine ---- mayAddBytes() --->|  AccountStorage          |<--- syncNow: tryOnce()
            ---- refused() ------->|  (per session)           |<--- screen: read()
            ---- freed() --------->|  full? baseline? lastRead|
 AttachmentTransfers mayAddBytes ->|                          |
                     refused() --->+-----------+--------------+
                                               | GET /account/storage
                                   AccountStorageTransport (HTTP)
                                               |
                          onChanged(full, figure) -> SyncModule notifiers
                                               -> SyncStatusTracker, SyncScreen
```

`AccountStorage` (new, `sync/domain/account_storage.dart`) is built in
`SyncModule._assemble` beside the engine and the transfers, and both are
handed the same instance. It holds three facts and no clock of its own
(an injected `now`):

```yaml
full: bool, starts false for every session
baseline: the figure read right after the refusal that made it full, or
  null until a read succeeds
lastReadAt: when storage was last read, successfully or not
```

Its behaviour, which is the whole decision:

```yaml
refused(): >-
  full = true; baseline = null; then read. The first successful read while
  baseline is null becomes the baseline and never counts as room.
mayAddBytes(): >-
  when not full, answer true without reading. When full and a minute has
  passed since lastReadAt, read first. Answer whether it is still not
  full.
freed(): when full, read now.
tryOnce(): >-
  "Sync now". full = false, baseline = null, and nothing read here: the
  scheduler reads once the flush it lets through is over, so the screen's
  figure is fresh and a refused session is met by the flush first. If what
  goes out is refused again, refused() starts over with a new baseline.
read(): >-
  GET /account/storage; publish the figure. When full and a baseline
  exists, room is total_bytes < baseline.total_bytes, or limit_bytes >
  baseline.limit_bytes, or no limit_bytes. Room clears full.
  A read that fails because the server is unreachable, times out, answers
  5xx or answers in a shape this build cannot read (UnreadableStorageFigure)
  changes nothing and never throws; a refused session is rethrown inside a
  flush or a pass, as everywhere else, and swallowed by the reads nobody
  waits on.
```

Full is **in memory, per session**. A new session (sign-in, re-enrolment)
starts not full, and a launch finds out on its first refused write. The
cost is one refused push or upload per launch on a full account.

### Where the refusals and the pause go

```yaml
SyncEngine:
  _holdRejected: >-
    a refusal with reason account_full (one constant, `accountFull`, in
    account_storage.dart, read by the engine and by BlobService alike)
    holds nothing; the row stays
    queued, and the engine calls storage.refused() once per push that
    carried any.
  _pushQueued: >-
    asks storage.mayAddBytes() first, on every flush and whether or not
    anything is queued, so the once-a-minute read while full does not
    depend on this device owing anything. The gate then runs as today, so
    holds stay honest and forks resolve, and nothing is delivered when the
    answer was no.
  deliver_blob_deletes: the DeliverBlobDeletes typedef answers the count
  _gate: >-
    a row held rejectedPermanently whose errorType is account_full is
    released like the recomputed holds. Such rows exist only on a device
    that met a hand-set limit before this task; releasing them sends them
    down the new path instead of showing "report".
  freeing: >-
    after _deliverBlobDeletes, if any delete was answered, and after the
    two purges, if either sent anything, call storage.freed(). A read
    after the deletes lets the same flush's push see the room.
BlobService:
  deletePending: answers how many deletes the server answered
  _answerRefusedUpload: >-
    account_full (507): leave the blob pending, report the refusal to the
    caller, and answer false (the pass uploads nothing more).
    blob_too_large: mark the blob too large durably, log at info, answer
    true (the pass goes on to the next blob). hash_mismatch unchanged.
  shape: >-
    upload() reports account_full through a typed answer or a callback
    the transfers pass passes in; BlobService does not hold AccountStorage.
AttachmentTransfers:
  _nextUpload: >-
    null when `!await storage.mayAddBytes()`, and skips every address
    marked too large. Downloads are untouched.
  on account_full: storage.refused()
SyncScheduler.syncNow: calls active.storage.tryOnce() before the flush
  and the pass start, beside askForEveryWantedNow, has the transfers
  retry too-large pictures once (below), and reads storage once the flush is
  over unless it met a refused session.
```

### Too large is a column on the blob row

`Blobs.refusedTooLargeAt` (nullable `DateTime`), written by
`BlobStore.markTooLarge`. `uploaded_at` stays null, so **the pending set
keeps its meaning**: `UnnamedBlobDrop` still drops an unnamed one at
launch, `SyncModule.pendingUploadCount` still counts it at sign-out
(this device holds the only copy), and removing the picture still takes
the row with it (F084). Only the transfer pass's choice of upload skips
it. `BlobStore.watchTooLarge()` feeds a `SyncModule.tooLargeUploads`
`ValueListenable<Set<String>>`, followed while listened to like
`pendingUploads`.

**Nothing clears it on its own, and "Sync now" clears it once.** The pass
`syncNow` starts clears every `refusedTooLargeAt` before it picks its first
upload (`AttachmentTransfers.retryTooLargeOnce`, through
`BlobStore.clearTooLarge`), so a server whose per-blob limit an admin raised
takes the picture, and one that still refuses marks it again. A tick's pass
and a launch clear nothing. That is one refused upload per tap, never a
loop, and it is the only way back other than Delete.

### What the status says

```yaml
SyncModule:
  accountFull: ValueListenable<bool>, reset to false when a stack is
    released, as attachmentsNotOnDevice is reset
  accountStorage: ValueListenable<AccountStorageFigure?>, the last figure
    this session read; null with no session and before the first read
  readAccountStorage(): for the sync screen opening; nothing with no session
  tooLargeUploads: ValueListenable<Set<String>>
  recordsHoldingTooLargeUploads(): which records name those addresses, via
    a new RecordGateway/RecordHandler hook `recordsNamingAmong` (default
    none; the note handler answers from note_attachments)
  openRecord: required constructor callback
    `void Function(BuildContext, RecordKind, String recordId)`; app.dart
    pushes NoteEditorScreen for a note and logs a warning for any other
    kind, which names no blob
SyncStatusTracker: >-
  listens to accountFull as it listens to updateRequired. While full it
  also reads the record ids with undelivered rows that no hold claims
  (new SyncRepository query), and carries them; while not full it carries
  none, so an edit on a healthy account changes nothing it did not
  already change.
SyncStatus:
  new fields: accountFull (bool), waitingRecordIds (List<String>, empty
    unless full). Both compared by value; neither moves with the clock.
  health: accountFull -> broken
  loudness: accountFull -> alarm, whatever severity says
  severity: unchanged by accountFull, so SystemicHoldBanner stays down
  remedy: >-
    new SyncRemedy.freeSpace. Order: updateTheApp, freeSpace, report,
    syncNow.
sync_status_text.dart:
  sentence: freeSpace -> "Your account is out of storage."
  inboundImpact: >-
    null when the only thing wrong is a full account. Pulls still run, so
    "nothing has come in since" would be false.
  new: the full explanation sentence, and storage formatting ("412 MB of
    1 GB used", "412 MB used"; 1024-based, labelled KB/MB/GB)
record_attention_text.dart:
  new: waitingMessagesFor(status) -> {recordId: "Not synced: your account
    is out of storage."} for waitingRecordIds that attentionMessagesFor
    does not already name
```

### What the screens draw

```yaml
NoteCard:
  new: waitingMessage (String?), drawn as a grey cloud_off_outlined in the
    marker slot (onSurfaceVariant, markerSize), tooltip and semantics
    label the message
  precedence: attentionMessage, then copyMessage, then waitingMessage
  metrics: `marked` in _NotesMasonry includes waitingMessages
AttachmentWatch:
  gains: accountFull (ValueListenable<bool>), tooLarge
    (ValueListenable<Set<String>>)
UploadBadge:
  pending, not too large: unchanged glyph; label "Not uploaded yet", or
    "Not uploaded yet, waiting for space" while full
  too large: a red circle (colorScheme.error, onError glyph
    Icons.priority_high) in the same corner and size, label "Too large
    to upload". The theme colours are the sheet's; this mark is an error
    and not a photograph overlay.
AttachmentViewer._Picture:
  pending while full: "Waiting for space on your account."
  too large: "Too large for this server. Delete it from the note."
  where: a caption at the page's foot that does not cover the badge.
    The app-bar Delete is the remedy; nothing new is added to the grid.
SyncScreen:
  summary: >-
    while full, the explanation sentence under the headline. Then the
    storage line from accountStorage: text and a determinate
    LinearProgressIndicator (primary, error colour while full) when a limit
    exists,
    text alone when not, nothing before the first read. Reads storage when
    it opens.
  too_large: >-
    one card per note holding a too-large picture, beside the record
    cards: "Note · <id head>", "1 picture is too large for this server.
    Delete it from its note." (n pictures in the plural), and "Open note"
    calling SyncModule.openRecord. _NothingIsSetAside only when there are
    neither records nor such notes.
```

### Rejected on the way

```yaml
server_blob_cap_in_server_info: >-
  Publish the per-blob limit in /server/info so attach refuses at pick
  time. It needs a backend and wire change for a case only a server set
  below 10 MiB has (maintainer, 2026-09-14).
room_is_any_room: >-
  Resume whenever total_bytes < limit_bytes. A waiting picture that does
  not fit is uploaded and refused again at every check.
read_every_tick_or_back_off: >-
  Every 5 s is 12 requests a minute for as long as the account is full;
  a back-off to 5 minutes is slow to notice space freed on another device.
too_large_on_the_sync_icon: >-
  Its note synced; F085 decided a transfer never changes health. The line
  on the sync screen opens the note instead, so the remedy points somewhere.
holding_account_full_rows: ADR-0028 §3 - a full account is a state, not a hold
remove_button_on_the_grid_tile: >-
  Adds a control to a grid that has none; the viewer's Delete already asks.
a_banner_for_a_full_account: the description keeps it to the icon and the screen
persisting_the_full_state: >-
  A key_value flag would need a rule for when a stale one clears. One
  refused write per launch is the whole cost of not keeping it.
too_large_only_remedy_is_delete: >-
  Never retrying, not even on "Sync now", leaves a picture that would now
  fit with Delete as its only remedy once an admin raises the per-blob
  limit (maintainer, 2026-09-14). Sync now retries once instead.
```

## Files to Modify

```yaml
frontend/lib/sync/domain:
  account_storage.dart: new - AccountStorage, AccountStorageFigure, the room rule, the accountFull wire constant
  account_storage_transport.dart: new - the interface and HTTP implementation, the way BlobTransport is shaped
  sync_engine.dart: account_full holds nothing; pause before delivery; freed() after deletes and purges; gate releases old account_full holds
  outbox_hold.dart: KDoc - rejectedPermanently and recordVersionMoved's "the one server refusal that is not permanent" no longer true alone
  blob_service.dart: deletePending answers a count; 507 account_full reported; blob_too_large marked
  blob_store.dart: markTooLarge, clearTooLarge, watchTooLarge, tooLargeAddresses
  attachment_transfers.dart: storage gate on uploads, skip too large, retryTooLargeOnce for the pass Sync now starts, refused() on account_full
  sync_activation.dart: SyncActive carries storage
  sync_scheduler.dart: syncNow calls tryOnce and retryTooLargeOnce
  sync_status.dart: accountFull, waitingRecordIds, freeSpace, health/loudness/remedy rules
  sync_status_tracker.dart: listens to accountFull, reads waiting record ids while full
  record_handler.dart, record_gateway.dart: recordsNamingAmong hook and fan-out
frontend/lib/sync/data:
  account_storage_api_client.dart: new - GET /account/storage
  dto/sync_dtos.dart: the storage DTO, limit fields optional
  blobs_table.dart: refused_too_large_at
  blob_repository.dart: the column's writes, reads and watch
  sync_repository.dart: record ids with undelivered, unheld rows
frontend/lib/sync/sync_module.dart: assemble AccountStorage; accountFull, accountStorage, readAccountStorage, tooLargeUploads, recordsHoldingTooLargeUploads, openRecord
frontend/lib/sync/presentation:
  sync_status_text.dart: freeSpace sentence, explanation, inboundImpact rule, storage formatting
  record_attention_text.dart: waitingMessagesFor, too-large sentences
  sync_screen.dart: explanation, storage line and bar, too-large note cards, read on open
frontend/lib/notes:
  domain/note_record_handler.dart: recordsNamingAmong
  data/notes_repository (NoteRepository): which note names each address, exposed by NoteService beside namedAmong
  presentation/notes_list/widgets/note_card.dart: waitingMessage and its marker
  presentation/notes_list/notes_list_screen.dart: pass waitingMessages; `marked` includes them
  presentation/attachments/attachment_watch.dart: accountFull, tooLarge
  presentation/attachments/upload_badge.dart: the too-large mark and the labels
  presentation/attachments/attachment_tile.dart, attachment_viewer.dart: hand the new facts on; viewer captions
  presentation/note_editor/note_editor_screen.dart: build the watch with the new facts
frontend/lib/app.dart: openRecord for SyncModule
frontend/test: see the checklist; support/test_harness.dart for the new constructor argument
frontend/test_live/live_backend_sync_test.dart: storage read; the full-account group
docs:
  doc/adr/0028-outbox-gate.md: built full, built_note removed
  doc/adr/0032-what-the-app-says-about-sync.md: dated revision; the "What the user sees" broken row names free space
  doc/adr/README.md: 0028's built column if the index carries it
  doc/architecture/wire-contract.md: replace "Teaching the client that is F077's. Until it lands..." with what the client does
  doc/architecture/scope-and-limits.md: the F077 half of the storage bullet
  doc/toolbox.md: the test_live row gains the bounded-stack run
  frontend/doc/architecture/sync-status.md: the full state, freeSpace, the waiting mark, the storage line
  frontend/doc/architecture/attachments.md: the refusal table (account_full, blob_too_large), the pause on uploads
  frontend/doc/architecture/attachment-grid.md: the too-large mark and the labels
  frontend/doc/architecture/outbox-gate.md: account_full is not a hold
  frontend/doc/architecture/sync-engine.md: the pause and the freed() reads in the flush
  frontend/doc/architecture/sync-scheduler.md: Sync now tries once, and retries too-large pictures once
  frontend/doc/architecture/notes-list.md: the third marker, if it lists the markers
```

## Task Checklist

1. Baseline: run the gate below before any edit and record the counts.
2. `AccountStorage`, its transport and API client, with unit tests of
   these claims:
   - a refusal makes the account full and reads storage once
   - the first successful read after a refusal is the baseline, never room
   - room is a lower total, a higher limit or no limit; an equal or
     higher total under the same limit keeps it full
   - while full, `mayAddBytes` reads at most once a minute; while not
     full it never reads
   - while full with nothing queued and nothing pending, a flush still
     reads once a minute, and a sibling's free clears the state
   - an unreachable, timed-out or 5xx read changes nothing and throws
     nothing; a refused session is rethrown
   - `tryOnce` clears full, and a refusal after it takes a new baseline
   - a DTO with the limit fields absent is an unbounded figure
3. The engine: account_full holds nothing and makes the account full;
   while full a flush sends deletes, pulls and both purges and pushes
   nothing; the gate still runs; a free while full reads storage and the
   same flush pushes when it found room; an old account_full hold is
   released; a 429 on push leaves rows queued and the account not full.
4. `BlobService` and the transfers: a 507 account_full leaves the blob
   pending, makes the account full and ends the pass's uploads while its
   downloads carry on; nothing is uploaded while full; blob_too_large is
   marked, the pass goes on, and a new pass (and a new `BlobService` over
   the same store) never sends it again; a 429 on upload does not make the
   account full; `deletePending` answers the count.
   "Sync now" and too large: the pass it starts sends a marked picture
   exactly once; accepted, the picture is confirmed and unmarked; refused
   again, it is marked again and the following tick's passes send nothing;
   an ordinary tick's pass never clears a mark.
5. `SyncScheduler.syncNow` tries once; `SyncModule` resets full and the
   figure on release, reads on `readAccountStorage`, and answers which
   notes hold too-large uploads.
6. `SyncStatus` and the tracker: full is broken, alarm, freeSpace, severity
   untouched, no systemic banner; remedy order; no inbound sentence when
   only full; waiting record ids carried only while full and without the
   held ones.
7. The card's third marker and its height: the predicted height equals the
   drawn one with the waiting mark; held and copy markers win.
8. The badge, tile and viewer: labels while full; the too-large mark on the
   card, the editor grid and the viewer; the viewer's captions; Delete in
   the viewer removes a too-large picture.
9. The sync screen: storage line with and without a limit, error colour
   while full, nothing before a read, read on open; the too-large note card
   opens the note through `openRecord`, and the composition root opens the
   editor.
10. Live checks: against an unbounded stack of this branch, the storage
    read parses with no limit. Against a stack started with
    `KEEPCLONE_ACCOUNT_STORAGE_DEFAULT_BYTES=4096`, given
    `--dart-define=KEEPCLONE_STORAGE_LIMIT_BYTES=4096`: the stack reports
    that limit; a push that does not fit leaves the account full with its
    row queued; an upload answers account_full; a purge frees room; and what
    waited is then stored. Each run asserts the stack it was given, so
    neither run skips the other's group silently.
11. Docs and ADRs as listed above, in the same pass.
12. The gate, then `50-result.md`.

## Boundaries

```yaml
backend: >-
  nothing under backend/ changes. The wire is read as ADR-0035 and api.md
  describe it; a disagreement found live is reported, not patched here.
outbox_hold: >-
  OutboxHold keeps its five values. A full account is not a hold (ADR-0028
  §3), and no account_full row is ever written as held again.
flush_order: >-
  deletes stay first in SyncEngine._flush, the pull is never paused, and
  _purgeSuperseded / _purgeFinishedRecords keep their place after the
  push step.
classify_sync_failure: >-
  frontend/lib/sync/domain/sync_failure.dart is untouched: 429 and 5xx stay
  temporary. account_full never reaches it; the push answers 200 and the
  upload path reads ApiException.error itself.
pending_set: >-
  blobs.uploaded_at keeps its meaning. UnnamedBlobDrop, UnnamedBlobFree,
  pendingUploadCount and BlobStore.pendingUploads are not changed to
  exclude too-large rows; only AttachmentTransfers' choice of upload skips
  them.
downloads: >-
  AttachmentTransfers' wanted and backlog ordering, backlogSlice and
  BlobService.fetch are untouched.
sync_status_equality: >-
  nothing that moves with the clock goes on SyncStatus
  (sync-status.md trap). The storage figure is not on the status; it is
  SyncModule.accountStorage.
card_geometry: >-
  one marker slot. No second mark position on NoteCard, and no change to
  NoteCardGeometry's numbers.
upload_badge_glyph: >-
  the pending badge's look is unchanged (sheet row 2, A); only its label
  changes while full.
systemic_hold_banner: >-
  not raised by a full account; its `_escalates` rule is not widened.
too_large: >-
  never retried by a tick's pass or at launch; only the pass "Sync now"
  starts clears the marks, once per tap. No per-blob limit is negotiated
  (rejected above).
limit_until: not parsed into anything shown; renewing a plan is F082's
slices: >-
  sync/ does not import notes/. Opening a note goes through the callback
  app.dart supplies, and notes' presentation keeps taking plain sentences
  (attentionMessage, copyMessage, waitingMessage), not sync's types.
dated_records: >-
  ADR-0016's revisions, ADR-0014's alternatives and the design notes are
  left as written.
```

## Definition of done

Establish every count before the first edit; each line below must hold
after the last.

```sh
cd frontend && fvm dart run build_runner build
cd frontend && fvm dart format .                 # 0 changed on a second run
cd frontend && fvm flutter analyze               # No issues found
cd frontend && fvm flutter test                  # all green, count above baseline
cairn arch check                                 # no findings
cairn adr check                                  # no findings

# live, against stacks built from this branch (never the shared :8080)
cd backend && BACKEND_PORT=8091 docker compose -p keepclone-f077 up --build -d
cd frontend && fvm flutter test test_live/ \
    --dart-define=KEEPCLONE_SERVER_URL=http://localhost:8091
cd backend && docker compose -p keepclone-f077 down -v
cd backend && KEEPCLONE_ACCOUNT_STORAGE_DEFAULT_BYTES=4096 BACKEND_PORT=8092 \
    docker compose -p keepclone-f077-bounded up --build -d
cd frontend && fvm flutter test test_live/ \
    --dart-define=KEEPCLONE_SERVER_URL=http://localhost:8092 \
    --dart-define=KEEPCLONE_STORAGE_LIMIT_BYTES=4096
cd backend && docker compose -p keepclone-f077-bounded down -v

grep -rn "'account_full'" frontend/lib            # one constant, in account_storage.dart
grep -rn "SyncRemedy.freeSpace" frontend/lib      # sync_status.dart and sync_status_text.dart
grep -rn "refusedTooLargeAt" frontend/lib         # blobs_table.dart, blob_repository.dart only
grep -n "Until it lands" doc/architecture/wire-contract.md   # nothing
grep -n "built_note" doc/adr/0028-outbox-gate.md             # nothing
grep -rn "import '.*notes/" frontend/lib/sync     # nothing
grep -n "blob" frontend/tool/golden_path_check.py # nothing, so the check needs no update
```

## Risks

```yaml
baseline_after_a_sibling_freed: >-
  If another device frees space between the refusal and the baseline read,
  the baseline already includes the room and this device waits for a
  further drop. What shows it: a test where the baseline read returns room
  keeps the account full. Accepted by the maintainer (one round trip):
  "Sync now" or any later free on this device recovers it.
push_that_partly_fit: >-
  A push refuses per record, so some records are stored and the account
  goes full on the rest. Only the refused rows may stay queued; forgetting
  them or re-queuing the stored ones would show as a test where a mixed
  ack deletes exactly the acknowledged rows while the account goes full.
status_rebuild_while_full: >-
  waitingRecordIds changes on every queued edit while full, which rebuilds
  the notes grid the way pendingChanges already does. A test that the ids
  are empty while not full is what keeps a healthy account's rebuilds
  unchanged.
card_height: >-
  a third marker that the metrics do not count overlaps cards. The
  existing prediction test, extended to the waiting mark, shows it.
storage_read_inside_the_flush: >-
  a read that throws would fail the flush and report the account
  unreachable or broken for the wrong reason. The unreachable-read test
  and a flush test with a failing storage transport show it.
too_large_row_and_the_free: >-
  a too-large row is pending, so UnnamedBlobFree must keep ignoring it and
  UnnamedBlobDrop must keep dropping it only when unnamed. Their existing
  tests, run unchanged, show a regression.
live_limit_of_4096: >-
  the bounded stack must leave room for enrolment and a first small note
  (key material is never counted, ADR-0035 §4). If 4096 bytes is too small
  or too large for the group's steps, the executor picks another figure and
  uses it in both the compose variable and the dart-define.
```
