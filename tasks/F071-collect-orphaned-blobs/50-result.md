# Result

## Commit

```text
feat(sync): get an account's storage back when nothing references it

A blob detached from a note, or held by a note the account purged, stayed
stored and referenced by nothing. That was survivable until a server-side
account size existed; with a ceiling in place, an account that reached it
could never get back under.

The server half shipped with F068. This is the client: a device lists what
the account stores, subtracts the reference set its own records carry, and
proposes the difference. It costs no blob bytes, because every device pulls
every record and each record names its own blobs.

Three rails stand on the device and gate the proposal: the pull drained,
nothing is quarantined or held, and the outbox is empty. The third is new --
a queued row is a payload frozen at flush time, so it can name a hash the
domain tables no longer name. Reading those payloads instead was rejected;
abstaining costs seconds.

The other subtraction runs under every one of those: a blob a record names
and the account has lost is uploaded again from the device that still holds
it, which is how ADR-0014's residual race costs a round trip and not an
image.

Once per app run, then at most daily, inside a flush between the blob
upload and the push -- the one window where the position it proposes
against is the account's own. The sync screen says what it last freed and
offers to do it now.

Closes F071
```

## Summary

Blob collection, client side. `BlobCollector` in `sync/domain/` owns the
whole decision; `SyncEngine` hands it two facts only a flush has — the
position the pull left the cursor at, and whether the log drained — and asks
nothing else.

Where to look, in the order the sweep runs:

```text
blob_transport.dart      the port widened: storedSet() and collect(), plus
                         StoredBlob, CollectionOutcome and the typed
                         BlobProposalStale that rail 3 becomes
blob_collector.dart      the sweep, the cadence, the three client rails and
                         the unconditional heal
record_handler.dart      referencedBlobs() and holdsUnappliedVersion(), both
record_gateway.dart      defaulted; the union and the disjunction over them
note_repository.dart     referencedBlobHashes() -- one select distinct
sync_engine.dart         CollectOrphanedBlobs, called after the upload and
                         before the push
sync_module.dart         the collector in the per-session stack, reclaimNow()
                         and the lastReclaim listenable beside it
sync_screen.dart         one line and one button
```

Nothing in `backend/` changed, and nothing here reads a blob or a payload.

## Changes

```yaml
frontend/lib/sync/data/dto/attachment_dtos.dart (new):
  BlobSummaryDto, BlobPageDto, CollectBlobsRequestDto, KeptBlobDto,
  CollectBlobsResponseDto. `next_after` is nullable because the backend omits
  it on the last page.

frontend/lib/sync/data/attachment_api_client.dart:
  list(after:) and collect(). Two codes added beside the three that were
  there -- accountSeqMoved, which is an ApiException, and blobTooYoung, which
  arrives inside a 200. Its class comment no longer says the other two calls
  are deliberately absent.

frontend/lib/sync/domain/blob_transport.dart:
  the port answers with the stored set, not a page: HttpBlobTransport walks
  the listing until the server names no continuation, the way
  HttpSyncTransport hides the push's batching. account_seq_moved becomes
  BlobProposalStale, because "stop, and lose nothing" is a different answer
  from every other failure and the caller has to tell them apart.

frontend/lib/sync/domain/blob_collector.dart (new):
  the sweep. Due check, stored set, reference set, heal, the three
  abstentions, the proposal in chunks, the record. A listing that fails ends
  it having written nothing -- the cadence included -- because being offline
  is an expected state.

frontend/lib/sync/domain/blob_reclaim.dart (new):
  what a sweep achieved, as a value beside sync_status.dart.

frontend/lib/sync/domain/blob_store.dart, data/blob_repository.dart:
  heldAmong() -- which of these addresses this device has a row for, which is
  what narrows the heal. No new writer; returnToPending finally has a caller.

frontend/lib/sync/data/sync_repository.dart:
  loadLastBlobSweep / saveLastBlobSweep. Both rows are written together, so a
  figure from an earlier sweep cannot sit beside a fresh timestamp.

frontend/lib/core/database/key_value_table.dart:
  the two keys, and the paragraph saying they gate nothing.

frontend/lib/sync/domain/record_handler.dart, record_gateway.dart:
  the two defaulted hooks and the two fan-outs. The comment on
  referencedBlobs says what its default asserts and why the other one's is
  safe in a way it is not.

frontend/lib/notes/{domain/note_record_handler,domain/note_service,
data/note_repository}.dart:
  the only domain that names a blob, answering both questions. A trashed
  note's hashes are in the set; a purged note's are gone because forget()
  already dropped its rows.

frontend/lib/sync/domain/sync_engine.dart:
  CollectOrphanedBlobs, required for the reason DeliverPendingBlobs is.
  Called after the rejoin block rather than straight after the upload, so a
  re-read that did not drain does not spend a listing and the rejoin pass
  cannot rewrite the reference set under it.

frontend/lib/sync/sync_module.dart:
  the collector per session; the notifier on the module, because the fact
  outlives a session swap. reclaimNow() arms the sweep and asks for a flush
  rather than sweeping, so the press gets a sweep that can propose.
  reportReclaim is @visibleForTesting, beside reportActivity and for the
  same reason.

frontend/lib/sync/presentation/sync_status_text.dart:
  reclaimedFor and a KiB/MiB/GiB formatter. Three states, and a sweep that
  freed nothing says so rather than claiming there was nothing to free.

frontend/lib/sync/presentation/sync_screen.dart:
  _Reclaim and _ReclaimNowButton, between the countdown row and "What is set
  aside". A TextButton with a word, so B012 does not apply.
```

Tests, and the two fake servers that had to learn one path:

```yaml
test/sync/blob_collector_test.dart (new, 30 cases):
  the proposal and its contents; each of the four abstentions; the heal under
  every one of them; kept; account_seq_moved; chunking; the cadence; what is
  written down.
test/sync/http_blob_transport_test.dart:
  the listing walked across three pages, the first page asked without a
  cursor, the proposal's body, collected vs kept, and the typed refusal.
test/sync/sync_engine_test.dart:
  the sweep sits after the delivery and before the push, and is handed
  `collect(1, drained: true)`.
test/notes/note_attachments_test.dart:
  the reference set: two notes, one shared address, a trashed note in it, a
  purged note out of it, a detach.
test/sync/sync_status_test.dart, sync_screen_test.dart:
  the three sentences as pure functions, then the line and the control.
test_live/live_backend_sync_test.dart:
  the listing names an uploaded blob with its size; a proposal against the
  cursor a drained pull left is not refused, and comes back `kept` under the
  grace window; a proposal naming position zero on a moved account is
  refused whole and the blob survives.
test/app_test.dart, test/sync/sync_module_test.dart:
  their MockClients answered the empty-pull body to everything that was not
  a push, so the new listing came back as a pull page and the flush failed.
  Both now answer `{"blobs":[]}` on /attachment/blobs.
```

Four `BlobTransport` fakes and ten `SyncEngine` construction sites were
edited because both new members are required. That is the point of their
being required.

## Tests

```text
cd frontend && fvm dart format .        0 files changed
cd frontend && fvm flutter analyze      No issues found!
cd frontend && fvm flutter test         +2307: All tests passed!
                                        (baseline was +2256, so 51 new)
```

The wire, against a server built from this branch:

```sh
cd backend  && BACKEND_PORT=8091 docker compose -p keepclone-f071 up --build -d
cd frontend && fvm flutter test test_live/ \
                 --dart-define=KEEPCLONE_SERVER_URL=http://localhost:8091
```

```text
+15: All tests passed!
```

That run is what answers the plan's first risk — that the cursor a drained
pull leaves behind might not be `accounts.last_seq`. It is: the proposal was
accepted and the blob came back in `kept` under the grace window rather than
refused with `account_seq_moved`.

The plan's mechanical lines, each against the baseline in `40-log.md`:

```text
cd backend && git diff --stat HEAD -- .          empty, as before
grep BlobCollector blob_collector.dart           4 hits (was: no such file)
grep BlobCollector sync_module.dart              3 hits (was: nothing)
grep CollectOrphanedBlobs sync_engine.dart       3 hits (was: nothing)
grep referencedBlobs record_handler.dart         2 hits (was: nothing)
grep referencedBlobs note_record_handler.dart    1 hit  (was: nothing)
grep note_attachments frontend/lib/sync/         nothing, as required
grep '^built: none'   adr/0014-...md             nothing (was line 7)
grep 'What is not built is the reference'        nothing (was line 176)
grep 'Nothing sweeps either'                     nothing (was line 244)
grep '^- \*\*Attachments\*\*, per ADR-0014'      nothing (was line 54)
cairn adr check                                  no findings
cairn arch check                                 no findings
```

The `built: none` line was field-anchored during execution; `40-log.md` says
why the plan's version of it could not pass.

Not run, and not in this task's gate: `backend/tool/smoke_test.py` and
`frontend/tool/golden_path_check.py`. Nothing in `backend/` changed, and the
golden path does not reach attachments or the sync screen.

The private stack is still up on `:8091` and can be taken down with
`cd backend && docker compose -p keepclone-f071 down -v`. The shared stack on
`:8080` was not touched.

## Documentation

```yaml
doc/adr/0014-attachments-as-content-addressed-blobs.md:
  built: none -> full. r9 added (preference, owner: user): the frozen-payload
  fact and the decision to abstain rather than decode. Two alternatives
  recorded -- reading the queued payloads, and letting a domain contribute a
  held version's hashes. "Four rails" becomes five; the sentence that rail 1
  and rail 3 are one fact read twice is written down, because it is what
  makes rail 3 free. New sections for the proposal/heal split and for the
  cadence and placement. A 2026-09-11 revision entry.

doc/architecture/wire-contract.md:
  "What is not built is the reference and the sweep" was false in both
  halves. It now describes the client sweep and its three rails; "four
  rails" becomes five.

doc/architecture/scope-and-limits.md:
  "**Attachments**, per ADR-0014" leaves the not-built list. What genuinely
  remains is capturing audio and a drawing -- F073, F074, F075 -- and that is
  what the entry now says.

frontend/doc/architecture/attachments.md:
  "Nothing sweeps either" becomes the sweep: BlobCollector in the seams
  table, then the two subtractions, why the reference set is asked of the
  domains, the three client rails, why the rails gate only the proposal, the
  cadence, and what the two durable rows are and are not allowed to do.

frontend/doc/architecture/record-gateway.md:
  the two fan-outs, and why one is a union and the other a disjunction.

frontend/doc/architecture/sync-engine.md:
  the flush diagram gains both blob steps -- the upload was missing too, and
  the sweep's placement only means something relative to it.

frontend/doc/architecture/sync-status.md:
  a subsection beside the clock trap for the one row that is not derived from
  SyncStatus at all, and SyncScreen's description gains the line and the
  control.
```

Left alone deliberately:

- **ADR-0014's `binds`** is unchanged. The reference set's completeness now
  rests on a query in `frontend/lib/notes/data/note_repository.dart`, which
  the record does not bind and ADR-0034 does not either (it binds
  `notes/domain/**`). Widening a record's reach is a judgement about the
  record, not a consequence of this task, so it is a follow-up rather than a
  silent edit.
- **ADR-0034** stays `built: partial`. What a note points at did not change.
- **`doc/architecture/records.md`** was read and needed nothing: its one
  sentence about the sweep is already present tense and now true.

## Follow-up

- **`doc/architecture/records.md`'s "**Built** as of `F078`" paragraph still
  ends "Nothing on a screen puts an entry on a note yet, and nothing draws
  one."** Both halves went false in `01d44de` and `67fb4e6`, one and two
  commits before this branch. Out of this task's boundaries and left
  untouched, but it is a one-line fix for whoever is next in that page.
- **ADR-0014 could bind the notes-side reference query**, per the note
  above.
- **A device with one permanently held outbox row never proposes.** The
  plan's risk section accepts this: a sibling with a clean outbox sweeps for
  the account. A single-device account in that state gets no reclaim at all,
  and the sync screen reports the held row but does not connect the two.
- **The freed figure is the server's, and `kept` is invisible.** A sweep that
  proposed ten blobs and had nine spared by the grace window reports what the
  tenth freed and says nothing about the nine. That is correct and slightly
  opaque; naming "some were too new to remove yet" would need a second field
  on `BlobReclaim`.
