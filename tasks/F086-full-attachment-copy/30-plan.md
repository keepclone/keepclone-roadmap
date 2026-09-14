# Plan: F086 - keep every attachment of the account on the device

Everything decided is in `10-description.md` ("Decided in preparation").
This file says where it lands. Line numbers are as of `b04b524` and will
drift; the symbols will not. The backend and the wire do not change.

## Analysis

### Today (after F085)

```text
SD  today
scheduler tick ─┬▶ SyncEngine.flush        deletes, replay, fetchFirst, pull, gate, push, purges
                └▶ AttachmentTransfers.run
                     _uploadNamed:  pending ∩ addressesNamedAmong, oldest first
                     fetchWanted:   BlobStore.wantedDue() -> GET
                                    any ApiException -> stop, nothing backed off
tile ─▶ BlobImage -> BlobService.open -> held? open : GET -> hash -> open -> keep
                                                     404 -> want
```

```yaml
frontend/lib/core/network/api_client.dart: >-
  ApiException(message, statusCode, error) (~15). _exchange (~240-283)
  bounds send() by the headers timeout and Response.fromStream by the body
  timeout, and folds every throw, both TimeoutExceptions included, into
  ApiException('could not reach the server: ...') with no status.
  classifySyncFailure reads a null status as unreachable (trap "A dropped
  route hangs for over two minutes", frontend/doc/architecture/sync-scheduler.md)
frontend/lib/sync/domain/attachment_transfers.dart: >-
  run (~65): _uploadNamed, then _blobs.fetchWanted; never throws; cancel
  sets _cancelled; onActivity reports uploading/idle around uploads only
frontend/lib/sync/domain/blob_service.dart: >-
  open (~179) keeps fetched bytes only after they hash and open
  (_keepFetched ~206, guarded by close); upload (~293) and _answerRefusedUpload
  (~347); fetchWanted (~388) returns on any ApiException; _keepArrived
  (~425) forgets the address on DecryptionFailure without keeping bytes
frontend/lib/sync/domain/blob_store.dart: >-
  one for the app. _deletedOnAccount (~46), _wanted map with _AskAgain
  (~59), want / wantedDue / askAgainLater / askForEveryWantedNow /
  forgetWanted / announceArrival (~185-240), forgetPending (~110),
  removeBytes (~118), removeHeld (~152). KDocs at ~107 and ~247 defer the
  free and describe keep-only-once-opened
frontend/lib/sync/data/blob_repository.dart: pendingUploads, watchPendingUploads, forget; no read of confirmed rows or of every row
frontend/lib/sync/data/blobs_table.dart: KDoc "which is later work" (~14)
frontend/lib/sync/domain/unnamed_blob_drop.dart: >-
  the pattern the free copies: names asked inside Transactor.run, rows
  forgotten there, bytes removed after commit, never throws
frontend/lib/sync/domain/sync_engine.dart: >-
  _pullAll (~240) sets drained when a page comes back empty; nothing outside
  the flush can see it
frontend/lib/sync/domain/record_handler.dart: addressesNamedAmong (~240), blobsIn (~262)
frontend/lib/sync/domain/record_gateway.dart: addressesNamedAmong fan-out (~345), blobsIn (~362)
frontend/lib/notes/domain/note_record_handler.dart: addressesNamedAmong -> NoteService.namedAmong (~109); blobsIn (~123) reads a payload's attachments defensively
frontend/lib/notes/domain/note_service.dart: >-
  namedAmong (~584) -> NoteRepository.namedAmong: note rows only. The
  delete rule _deleteDropped (~573) calls NoteRepository.namedAmong
  directly, not this
frontend/lib/notes/data/note_repository.dart: namedAmong (~242), note_attachments isIn query, trashed notes included
frontend/lib/notes/data/held_note_version_repository.dart: all() (~53); a held version's contentJson is the only place its pictures are named
frontend/lib/sync/sync_module.dart: >-
  _assemble builds BlobService, AttachmentTransfers and SyncEngine per
  session (~550-600); pendingUploadCount (~290); pendingUploads listenable
frontend/lib/sync/domain/sync_activation.dart: SyncActive(engine, transfers)
frontend/lib/app.dart: constructs SyncModule (~199)
frontend/lib/sync/presentation/sync_screen.dart: >-
  _Summary; KDoc "it reads the status and loads nothing", with
  nextAttemptAt as the one exception
```

### Checked, and holding

```yaml
held_versions_widen_every_asker_safely: >-
  addressesNamedAmong is asked by the upload pass, the sign-out count and
  the launch drop. Answering more there keeps or sends more, never less. A
  held version is a version from the account, so a pending blob it names
  would be sent anyway. F084's delete rule does not ask it
the_fork_gap: >-
  a confirmed picture only a queued fork branch names can be freed in the
  gap before the copy names it. The copy moves the address without bytes
  (copyHeld is not used for it), so the next pass downloads it once.
  Accepted in the description (why_safe)
copy_of_unopenable_bytes: >-
  copyHeld already answers null for bytes that do not open, so keeping them
  changes no copy
a_tile_and_the_pass_fetching_one_address: >-
  both hash, both store the same bytes at the same address; the second
  store is a rename over identical bytes and an upsert
the_status_shape: >-
  the count is not a SyncStatus field and the icon reports no download, so
  ADR-0032's axes, the badge and health do not move. §6's page shows impact
  in both directions; a count of pictures not here is inbound impact, so no
  ADR-0032 edit
```

## Implementation Strategy

```text
SD  one transfer pass, after F086
pass ─▶ free:  confirmed rows; in one txn ask addressesNamedAmong again,
               forget the unnamed rows; bytes after commit
        read:  addressesNamed (newest note first) and every held address,
               once; publish the count (named − held − deleted)
        loop, picking again before each blob, until nothing is due:
          1. a pending upload a note names
          2. a wanted address whose back-off has run out
          3. backlog (non-web, once the pull reached the log's end, within
             the slice): named − held − deleted − refused − wanted
        answers:  bytes hash       -> keep (opens or not), announce
                  bytes don't hash -> refused for this process
                  404, 5xx, body timeout -> wanted, backed off; 5xx and
                                            body timeout end the pass
                  410              -> remembered deleted
                  no response, headers timeout -> end the pass
```

**One answer to "named".** `NoteService.namedAmong` answers note rows
(trashed included) or a held version's payload, so `addressesNamedAmong`
widens for every asker. A new hook, `RecordHandler.addressesNamed` (default
none), fanned out by `RecordGateway`, answers every address a kind names,
newest note first (`updatedAt`), a held version's pictures ranking with
their note. The held payload is read as defensively as `blobsIn` reads a
queued one: an entry that makes no sense contributes nothing, and nothing
throws. `NoteRepository.namedAmong` and the delete rule are not touched.

**The free is a class of its own, `UnnamedBlobFree`, in `sync/domain/`**,
beside `UnnamedBlobDrop` and shaped like it: confirmed rows are the
candidates, the names are asked inside the transaction that forgets the
rows, and the bytes go after it commits. It never throws, sends nothing,
touches no `pending_blob_deletes` row and never looks at a pending row.
`BlobStore` gains the confirmed addresses and every held address. The
candidates are read inside the transaction too, so a store waits for it
rather than landing between the read and the forget. It runs at the start
of every pass, web included, and writes nothing once the pass is cancelled.

**Store and remove are serialised per address in `BlobStore`** (maintainer,
2026-09-14). Rows go in the transaction and bytes after it, so a tile's
`open` storing the same address in between would leave a row without
bytes: it reads as held, is never downloaded again, and the picture never
opens offline. A re-check alone does not close it, because a store writes
the bytes and then the row. `BlobStore` is one instance for the whole app,
so it holds an in-memory lock per address:

```yaml
store:   takes the address's lock, writes the bytes, then the row, releases
removal: takes the address's lock, removes the bytes only when no row names
         the address, releases
```

Both halves are needed: the lock keeps a store from falling between the
check and the removal, and the check keeps a removal from undoing a store
that finished after the transaction committed. Every byte removal in
`BlobStore` goes through it: the free's, `removeBytes` for the launch drop,
and the byte half of `removeHeld` for the delete pass (its row-then-bytes
order stays). No lock is held across a transaction or a request.

**The pass picks again before each blob.** `AttachmentTransfers.run` becomes
a loop over "what is next" in the order above, rather than an upload stage
then a download stage. The names for step 3 are read once per pass; the
pending set and the wanted set are asked again before each blob, which is
what lets an attach or a tile outrank the backlog. **The wanted set is what
keeps visible pictures fresh**: a tile's `open` fetches what it draws, and a
"not yet" joins the set and goes at step 2. The backlog stage ends after
about a minute of downloading (a named constant, measured on the store's
injectable clock), and the next tick's pass reads the names again.

**The backlog waits for the notes.** `SyncEngine` exposes whether this
engine's pull has reached the end of the log (a page came back empty), and
`SyncModule._assemble` hands that to the pass as a function. It is per
session, as the engine is.

**Web is the composition root's answer.** `app.dart` passes
`keepsEveryAttachment: !kIsWeb` to `SyncModule`, which hands it to the pass.
With it off, step 3 never runs and no count is published; the free, steps 1
and 2 run as everywhere.

**The wanted set widens instead of a second set.** A backlog address that
answers "not yet", a 5xx or a body timeout joins `BlobStore`'s wanted map
with F085's schedule (first 5 s, doubling, 5 min cap), so it is asked again
at step 2 when due and step 3 skips it until then. "Sync now" makes every
one due, as today. A launch starts over, as today. Refused addresses (bytes
that did not hash) live in memory beside the deleted set.

**Failures by phase.** `ApiException` says which bound expired (headers or
body) and keeps `statusCode` null, so `classifySyncFailure` and the record
flush read a timeout as they do now. In the download loop: a body timeout
or a 5xx backs that address off and ends the pass; a headers timeout and
every other transport failure, a connection reset mid-body included, end
the pass and back nothing off. Uploads keep F085's handling.

**Kept once hashed.** `open` and the pass keep bytes that hash to their
address before any key is tried, then open them. `open` still throws what
opening throws, and still keeps nothing once closed. The pass announces
every kept arrival, so a tile re-resolves from local bytes and draws the
grey box or the glyph without a download. A mismatch is not kept.

**The count.** `SyncModule.attachmentsNotOnDevice`, a `ValueListenable<int?>`
the pass publishes from its read and lowers as it keeps each blob; null
with no session and when `keepsEveryAttachment` is off. The sync screen
draws "N pictures are not on this device yet" in `_Summary`'s inbound half
while it is above zero, and its KDoc names the second thing it reads
besides the status.

**Docs and records.** ADR-0014: `built: full` with `built_note` gone; §5's
"(§8, F086)" and §6's last paragraph say the free takes the bytes; §8 says
the copy follows the notes both ways (downloaded newest first after the
notes, freed once no note or held version names it, web frees and does not
widen); "What a device draws" **drops** the sentence "Blobs a device holds
that no note names are something the sync screen may list for inspection,
never something everyday use shows" (maintainer, 2026-09-14): what is left
unnamed is only a pending picture, which already wears F085's upload badge,
so there is nothing to inspect on the sync screen. ADR-0014 carries preference
claims, so each edit says the maintainer decided it (2026-09-14).
`attachments.md` describes the pass order, the slice, the free, the keep
rule, the failure policy and the count, replaces "Nothing evicts a blob a
note names", and records the trap below. The component docs in the Files
list lose every sentence saying bytes are fetched only when drawn or that
the free is later work.

### Shapes rejected on the way

```yaml
names_re_read_before_each_backlog_blob: drops the one read per pass; the wanted set already keeps visible pictures fresh (maintainer)
one_pass_running_the_whole_backlog: downloads removed pictures and frees nothing for the first hour (maintainer)
freeing_from_the_pass_s_read_of_names: a write naming a picture between the read and the free would lose it (maintainer)
re_checking_the_row_before_removing_bytes_without_a_lock: a store writes bytes then the row, so it can still fall between the check and the removal (maintainer)
leaving_the_race_as_a_risk: a row without bytes reads as held and the picture never opens offline, for good (maintainer)
keeping_only_bytes_that_open: every launch downloads each unopenable picture again, and the full copy F045 starts from is not full
refusing_unopenable_bytes_per_process: same download each launch, for a set that a keep avoids
stopping_the_pass_on_a_5xx_without_back_off: a blob the server chokes on stalls every older picture for good
backing_off_on_a_headers_timeout: a dead route backs off one address per pass while nothing is wrong with any of them
progress_in_bytes: an attachment entry carries no size
a_downloading_pulse: an hour of pulsing on a first sync; the count says it without noise
a_second_wanted_set_for_the_backlog: two schedules for one question; F085 was built to be widened
queued_outbox_payloads_as_names: decodes the outbox every pass to save one download on a rare gap
the_count_on_SyncStatus: status is compared by value and fixed by ADR-0032; the count is its own listenable, like nextAttemptAt
```

### A trap to record

Under a heading of its own in `attachments.md`, with a `trap:` block binding
the free's file and `attachment_transfers.dart`: the names a pass read are
too old to free by. The download may use them because a stale read only
costs a slice; the free must ask again inside its transaction, because a
stale read there loses a picture a write named meanwhile.

## Files to Modify

```yaml
frontend/lib:
  core/network/api_client.dart: ApiException says which bound expired; status stays null
  sync/domain/attachment_transfers.dart: the free, the pick-again loop, the slice, the failure policy, keepsEveryAttachment, the notes-first gate, the count
  sync/domain/unnamed_blob_free.dart: new - the free
  sync/domain/blob_service.dart: keep once hashed in open and on arrival; per-blob download for the loop with the failure policy; KDocs
  sync/domain/blob_store.dart: refused set, confirmed and held reads, the per-address lock over store and every byte removal (removal only when no row names the address), wanted entries from the backlog; KDocs
  sync/data/blob_repository.dart: confirmed addresses, every held address
  sync/data/blobs_table.dart: KDoc
  sync/domain/sync_engine.dart: whether the pull reached the end of the log
  sync/domain/record_handler.dart: addressesNamed hook; addressesNamedAmong KDoc names held versions
  sync/domain/record_gateway.dart: addressesNamed fan-out
  sync/sync_module.dart: keepsEveryAttachment, wiring the free and the gate, attachmentsNotOnDevice
  sync/presentation/sync_screen.dart: the count line; KDoc
  notes/domain/note_record_handler.dart: addressesNamed; KDoc
  notes/domain/note_service.dart: namedAmong includes held versions; addressesNamed newest first
  notes/data/note_repository.dart: every named address, newest note first
  notes/data/held_note_version_repository.dart: only if a read of the held payloads' addresses belongs there
  notes/presentation/attachments/attachment_tile.dart: KDoc "fetches only what is about to be drawn"
  app.dart: keepsEveryAttachment: !kIsWeb
frontend/test:
  core/api_client_test.dart: a headers timeout and a body timeout are told apart, both with no status
  sync/unnamed_blob_free_test.dart: new
  sync/attachment_transfers_test.dart: order, slice, gate, web, failures, count, cancel
  sync/blob_service_test.dart, sync/blob_store_test.dart: keep once hashed, refused, backlog back-off
  sync/sync_engine_test.dart: the end-of-log signal
  sync/unnamed_blob_drop_test.dart, auth/account_screen_test.dart: a held version's picture counts as named
  sync/sync_screen_test.dart: the count line
  sync/sync_module_test.dart, support/test_harness.dart and other construction sites: the new parameter
  notes/ (handler or service test): held versions named; newest first
frontend/doc:
  architecture/attachments.md: intro, seams, "Nothing evicts", transfers SD, blob_deleted line, "Fetching one back", the trap
  architecture/attachment-grid.md: "fetched only for what is about to be drawn" (~97)
  architecture/sync-scheduler.md: a pass that ends after a slice; the timeout trap says the phase is marked
  architecture/sync-status.md: only if it says downloads are silent in a way the count contradicts
  slices/notes/notes.md: what names a picture includes held versions
repo root:
  doc/adr/0014-attachments-as-content-addressed-blobs.md: built, §5, §6, §8, "What a device draws"
  doc/architecture/wire-contract.md: the client paragraph (~179), fetching no longer only on draw
```

## Task Checklist

1. Baseline: `build_runner`, then every line of the done gate, recorded
   before the first edit.
2. The timeout phase on `ApiException`.
3. Named: held versions in `namedAmong`, the `addressesNamed` hook and its
   newest-first answer.
4. Kept once hashed, and the refused set.
5. The per-address lock in `BlobStore`, then `UnnamedBlobFree` and the
   reads it needs.
6. The engine's end-of-log signal.
7. The pass: free, pick-again loop, backlog with slice and gate, failure
   policy, cancellation, the count.
8. Wiring: `SyncModule`, `app.dart`, the sync screen.
9. Tests for every claim below.
10. Docs, ADR-0014, the trap; `cairn adr check`, `cairn arch check`.
11. Format, analyze, the full gate. `40-log.md`, `50-result.md`.

### What the tests have to prove

- A picture a note names and this device does not hold is downloaded
  without anything drawing it; afterwards `open` answers it with the
  transport offline. So is a picture only a held version names.
- Backlog downloads go newest note first.
- No backlog download starts before the engine's pull has reached the end
  of the log in this session; a tile-wanted address and a pending upload
  are not held back by that.
- A pending named upload queued while a backlog downloads is sent before
  the next backlog download; a due wanted address is fetched before the
  next backlog download.
- The backlog stage ends once its slice is spent, and a picture named after
  a pass read its names is downloaded by a later pass.
- With `keepsEveryAttachment` off, nothing is downloaded that no tile asked
  for, no count is published, and the free still runs.
- A confirmed blob no note and no held version names loses row and bytes
  on the next pass, and no request reaches the transport for it. A pending
  blob no note names is kept. A confirmed blob a trashed note names is
  kept.
- A note that comes to name a confirmed blob after the pass read its names
  and before the free's transaction keeps that blob.
- A tile's `open` storing an address between the free's commit and its
  byte removal ends with row and bytes both present, and the picture opens
  with the transport offline afterwards. The same holds for the launch
  drop's and the delete pass's byte removal.
- A cancelled pass writes nothing afterwards, the free included.
- A 410 in the backlog is remembered and the loop goes on to the next blob.
- A 404 in the backlog is not asked again before its back-off, and "Sync
  now" makes it due.
- A 5xx or a body timeout backs that address off and ends the pass; the
  next pass downloads a different blob first. A headers timeout, or no
  response, ends the pass and backs no address off.
- A headers timeout and a body timeout reach the caller as distinguishable
  `ApiException`s with no status, and a flush failing either way is still
  classified as unreachable.
- Bytes that hash and no key opens are kept by `open` and by the pass, draw
  the grey box, and are not downloaded again. Bytes whose framing this
  build cannot read are kept and draw the glyph. Bytes that do not hash are
  not kept and are not downloaded again by the pass in this process.
- The sync screen shows the count while it is above zero, lowers it as
  blobs arrive without leaving the screen, and shows nothing at zero, with
  no session, or with `keepsEveryAttachment` off.
- The sync icon does not report downloading for a backlog or wanted
  download; uploads still pulse.
- The launch drop keeps a pending blob only a held version names, and the
  sign-out warning counts it.

## Boundaries

- **F084's delete rule is untouched.** `NoteService._deleteDropped`, its
  callers and `NoteRepository.namedAmong` keep answering from note rows
  only; held versions widen `NoteService.namedAmong` (the handler's
  answer), not the repository query the rule reads. `queueDelete`,
  `deletePending` and their place first in the flush do not move;
  `removeHeld` keeps its row-then-bytes order and only gains the lock.
- **The free is not a delete.** It sends nothing, writes no
  `pending_blob_deletes` row, and never frees a pending blob.
  `UnnamedBlobDrop`'s code and placement stay as they are; it only hears
  the wider answer.
- **Uploads keep F085's rules**: named only, the 410 rule, `_isRefusal`,
  `blobBodyTimeout` on the headers phase, the uploading pulse.
- **The status carries nothing new.** `SyncStatus`, `SyncOutcome`, health,
  the badge and `nextAttemptAt` do not change; downloads report no
  activity; `classifySyncFailure` is not edited and a timeout still has a
  null status.
- **The exit path and sign-out do not change.** `deliverOnTheWayOut` starts
  no pass; a release cancels the pass without waiting; `BlobService.close`
  keeps its meaning. The B033 window is not closed here.
- **`copyHeld` never reaches the transport**, and prepare-before-transaction
  for copies stays.
- **Drawing does not change.** The tile states table in
  `attachment-grid.md`, `AttachmentGridPlan`, `NoteCardMetrics`, the upload
  badge and `RedrawnOnArrival` stay; no redraw on a keyring arriving.
- **Nothing is durable that was in memory.** The wanted, deleted and refused
  sets stay in memory; no table, no migration, schemaVersion stays 1.
- **No backend or wire change.**
- **Not pulled in:** "only on Wi-Fi" (F087), a per-device "only what I
  open" setting, a local backup or restore (F045), F077's full-account
  states.
- **Design notes, ADR-0014's alternatives and ADR revisions already dated
  are not edited**; ADR-0014 gains no new alternative for choices made at
  the level of the code.

## Definition of done

```sh
cd frontend && fvm dart run build_runner build
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze                             # No issues found
cd frontend && fvm flutter test                                # all green
cairn arch check                                               # no findings
cairn adr check                                                # no findings

# the deferrals are gone
grep -rn "which is later work\|a later task's to free\|until freeing what no note names\|hashed and opened\|Nothing evicts" frontend/lib frontend/doc --exclude-dir=_gen
                                                               # nothing
grep -n "F086" doc/adr/0014-attachments-as-content-addressed-blobs.md
                                                               # nothing
grep -n "^built:" doc/adr/0014-attachments-as-content-addressed-blobs.md
                                                               # built: full
grep -n "list for inspection" doc/adr/0014-attachments-as-content-addressed-blobs.md
                                                               # nothing

# the copy exists, and web is the composition root's answer
grep -rln "UnnamedBlobFree" frontend/lib --exclude-dir=_gen
                                                               # unnamed_blob_free.dart and sync_module.dart at least
grep -rn "addressesNamed\b" frontend/lib --exclude-dir=_gen
                                                               # record_handler.dart, record_gateway.dart, note_record_handler.dart, and its caller
grep -rn "keepsEveryAttachment" frontend/lib/app.dart
                                                               # one line, with !kIsWeb
grep -rn "kIsWeb" frontend/lib/sync
                                                               # nothing
```

`test_live/` is not in the gate: the wire does not change, and every new
behaviour is on this side of `BlobTransport`. `tool/golden_path_check.py`
attaches no picture.

## Risks

- **A pass reads every named address and every held row, every tick.**
  Thousands of strings every five seconds on a large account. What shows
  it: a slow pass in the log on a big account; measure before optimising.
- **The free's question can exceed SQLite's variable limit.**
  `NoteRepository.namedAmong` binds each address; an account with tens of
  thousands of confirmed blobs asks with that many. What shows it: a free
  test over more addresses than one statement binds; chunk if it fails.
- **The per-address lock deadlocks or leaks.** A lock held across an
  await that never completes, or never released on a throw, stalls every
  later store of that address. What shows it: a store or removal that
  throws, followed by another on the same address, in `blob_store_test`.
- **A widened `namedAmong` throws on a held payload.** It is read on every
  pass and at launch; a throw would stop the free and the drop. What shows
  it: a test with a malformed held payload.
- **The backlog never starts.** A pull that never drains (the no-advance
  rail) leaves the session without a backlog. Accepted; what shows it: the
  engine's existing warning, and no downloads.
- **The pass starves itself on step 2.** A lost album of hundreds of "not
  yet" addresses, all due at once, is asked in one pass before the backlog.
  Each answer is small; what shows it: request volume in the log. The
  reverse proxy's rate limit is the bound ADR-0014 already names.
- **Widget tests on the count deadlock.** Never await a drift stream in a
  widget test (`frontend/CLAUDE.md`), and the sync screen's countdown
  defeats `pumpAndSettle` (trap on `sync_screen.dart`). Pump and assert
  through the tree.
- **A fake transport that never answers hangs teardown** if the loop still
  awaits it after a cancel. What shows it: the cancel test timing out.
