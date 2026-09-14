# Log: F084

## Baseline (branch cut from `main` at `06721ea`)

```yaml
backend_test: 180 tests, 0 failures (gradle reused the up-to-date run of this tree)
flutter_analyze: No issues found
flutter_test: 2325 passed (after build_runner in this worktree)
cairn_arch_check: no findings
cairn_adr_check: no findings
grep_sweep_frontend: 103 hits
grep_sweep_backend_and_docs: 31 files, among them doc/adr/0025 (2 lines)
grep_grace_window: 13 files
grep_DeleteMapping_attachment: none
grep_blob_deleted: none
grep_PendingBlobDeletes: none
adr_0035_built: partial
```

Every "act exists" line is empty and every "sweep is gone" line is full,
which is what each has to be before the change. No line contradicts its
own expectation.

## Server

- `DELETE` is one upsert of the marker (`on conflict do update ... where
  not deleted`, so a repeat writes nothing) and takes no lock on the
  account row. The race test in `AttachmentApiTest` runs the delete on
  another thread *inside* an upload's ceiling transaction and awaits it
  with a timeout: it proves both that the delete does not wait behind the
  ceiling's `for no key update` and that the upload's `do nothing` insert
  then refuses with 410.
- The insert's "what did I conflict with" is a second statement rather
  than a CTE: under read committed the CTE's own snapshot would not see a
  row a concurrent delete just committed.
- Beyond the plan's file list, and only to keep docs true:
  `SyncDtos.RecordStorageDto` and `AccountDtos.AccountStorageResponse`
  KDocs named `GET /attachment/blobs` and a deduplicated blob; both now
  say the per-note join is exact. `backend/doc/architecture.md`'s index
  row named "the collection lock"; `slices/README.md` said "Three things"
  over a list of four.
- The persistence trap "The collection rail is a lock, not a comparison"
  is replaced, not just removed, by "An upload never writes the row it
  conflicts with" — the one thing a reader could now get wrong by
  "refreshing" a replay with `do update`.

## Client

- A 410 on *upload* is added to `BlobService._isRefusal`. Nothing here
  can reach it (a removal forgets the pending row in the same commit), but
  without it one such row would stop the upload pass for every other blob
  on every flush.
- The delete pass also forgets the `blobs` row before removing the bytes
  (`BlobStore.removeHeld`), not only the bytes: a download that stored the
  picture after it was removed would otherwise leave a row whose bytes are
  gone.
- `watchTrash` and `listItem` leave deleted pictures out too, beside the
  plan's `watchNotes` and `watchAttachments`: the criterion says "the
  card", and the trash and the conflict review draw the same card.
- The delete pass reports no `SyncActivity`: no body, one round trip, and
  the boundary keeps the status surfaces as they are.

## Gate

- The plan's recipe for backend tests ("the listing and `:collect` routes
  no longer exist") and its own grep ("`blobs:collect` ... nothing but
  ADR-0025") disagree: a test POSTing to the removed route names it. The
  test enumerates the routes `AttachmentController` maps instead, which
  proves both absences without the literal.
- On the real stack an unmapped path answers 401, not 404 (the error
  dispatch carries no session; `/no/such/path` does the same), where
  MockMvc answers 404. The smoke check asserts "not 200".
- `sync_engine_test`'s bootstrap-order test read the call log from its
  first entry; the delete step now precedes the bootstrap fetch, so it
  filters that step out. `rejoin_reconciliation_test`'s "seals nothing for
  a trash" compared the pending set exactly; forgetting the note now takes
  its picture out of it, so it checks that nothing new was added.
- A list collapse test with 4:3 pictures pushed the card below off the
  test screen (one landscape picture at full width is taller than two side
  by side); panoramas keep both on screen.
- `frontend/tool/golden_path_check.py` reads no blob table, so the new
  table needs no change there.

## Review round (maintainer, 2026-09-14)

- The first pass grepped for "sweep" and "collect" in the gate's names and
  missed the sweep argued in other words. The maintainer named
  `note_attachment.dart` (the reason an entry is refused, and the class
  KDoc), `note_attachments_table.dart` (why the relation exists),
  `note_attachment_test.dart`, the dead listing fakes in
  `sync_module_test.dart` and `app_test.dart`, and ADR-0035's row in
  `doc/adr/README.md` still saying "partly built".
- The refusal's reason, as the maintainer put it: dropping an entry means
  the next save pushes the note without the picture, and nothing ever
  deletes its blob. The table's: the drop rule's "is it still named" check
  (`namedAmong`) is a query.
- A wider grep ("orphan", "reference set", "dedup hit", "listing",
  "proposal") found two more of the same kind, fixed in the same pass: the
  `blobs` getter's KDoc in `test_live/live_backend_sync_test.dart` named
  the listing and the proposal, and `StorageCeiling.roomFor` still said
  "dedup hit". Left alone as still true: "the reference set only a client
  can read" in `AccountStorage.kt` / `AttachmentBlobStorage.kt` (which note
  names a blob), and ADR-0013's "orphan sweep", which is the cursor
  reconciliation.

## Review round 2 (maintainer, 2026-09-14)

- ADR-0014 §5 had written this task's temporary state as a decision: that
  a device which only hears of a delete does not free the bytes, because a
  copy may need them. F086 undoes that. §5 now keeps only that applying a
  version deletes nothing on the server, and that freeing bytes no note
  names belongs to the full copy (§8, F086); `built_note` carries the gap.
- Two follow-ups went into F085's `10-description.md` at the maintainer's
  request ("Carried over from F084"): a 410 on upload becomes reachable
  once a note pushes before its bytes, and is then answered by no longer
  owing the upload, remembering the delete and keeping the bytes; and the
  broken-tile text for a 404. That edit is to another task's directory, so
  `roady task review F084` does not commit it.
