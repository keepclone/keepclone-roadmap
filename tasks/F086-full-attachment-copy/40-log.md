# Log: F086

## Baseline, before the first edit (branch cut from `main` at `b04b524`)

```yaml
build_runner:   exit 0, wrote 234 outputs
dart_format:    not run before the first edit (it writes)
flutter_analyze: No issues found
flutter_test:   2431 passed, All tests passed
cairn_arch_check: no findings
cairn_adr_check:  no findings
deferral_grep: >-
  7 hits, each one this task removes: blobs_table.dart:10,14;
  blob_store.dart:107,247; blob_service.dart:157,339,377;
  attachments.md:88,144,171
F086_in_ADR-0014: lines 13 and 290
built:          "built: partial"
list_for_inspection: line 375
UnnamedBlobFree: nothing
addressesNamed:  nothing
keepsEveryAttachment_in_app.dart: nothing
kIsWeb_in_sync:  nothing
```

Every line's expectation is the opposite of its baseline, which is what
each is there to show; none contradicts itself.

## Corrections to the plan, and judgement calls it did not cover

```yaml
the_410_upload_keeps_its_row: >-
  The plan has §6 and attachments.md say the free takes the bytes of an
  upload refused as blob_deleted, and has the free read confirmed rows. But
  _answerRefusedUpload forgot the row (forgetPending), so the free could never
  find those bytes, and they would stay for good. That is a fact the plan got
  wrong, not two parts of it disagreeing, so corrected here: the row stays and
  leaves the pending set (BlobStore.settleDeletedUpload writes uploadedAt), and
  the free frees it once no note names it. Every clause of F085's 410 rule
  still holds (the debt goes, the address is remembered, the bytes stay until
  the free). The uploadedAt column's KDoc now says "stopped needing these
  bytes from this device" instead of "confirmed". forgetPending is left with
  the launch drop as its one caller.
a_failed_upload_ends_uploads_not_the_pass: >-
  With one pick-again loop, an upload the server cannot take ends this pass's
  uploads and lets the downloads have their turn. Ending the whole pass would
  change F085's behaviour (uploads stopped, then wanted downloads still ran),
  and a blob whose upload always 5xxes would have stopped every download.
  Tried uploads and downloads are remembered per pass so a refused upload is
  not picked again in the same pass.
any_status_is_about_the_blob: >-
  The plan says a 5xx or a body timeout backs the address off and ends the
  pass, and every transport failure ends it without backing off. It says
  nothing about a 4xx other than 404/410 (a proxy's 404 without the server's
  code, a 400). Such an answer came from a server, and treating it as a route
  failure would stall the backlog at the same blob every pass, the reason the
  plan rejects stopping on a 5xx without back-off. So "a status, or a body
  timeout" backs off. A 401 is still SessionRejected and ends the pass.
the_slice_clock: >-
  The plan says the slice is measured on the store's injectable clock.
  BlobStore keeps its clock private and nothing else needs it public, so
  AttachmentTransfers takes its own `now` (default DateTime.now). The app
  wires DateTime.now to both; tests hand both the same closure.
held_version_order: >-
  "A held version's pictures ranking with their note" landed as: right after
  the note's own pictures. A held version for a note that names no picture of
  its own has no rank in the query, and goes first: a note holding a version
  is one somebody was just typing into.
one_total_reader_for_payload_addresses: >-
  NoteAttachment.addressesIn reads an attachments list without refusing
  anything, and filters to valid blob addresses. The held-version read uses
  it, and NoteRecordHandler.blobsIn now delegates to it instead of a second
  copy. The address filter changes no result for the launch drop, which
  intersects with pending addresses.
the_count_after_a_deleted_answer: >-
  The count is named - held - deleted at the read; a download answered 410
  lowers it too (FetchOutcome.resolved), since that picture will never be
  "on this device yet". Bytes that did not hash stay counted.
docs_outside_the_files_list: >-
  frontend/doc/architecture/persistence.md ("Nothing evicts a row") and
  scope-and-limits.md ("nothing downloads a picture before something draws
  it", "a picture another device deleted keeps its bytes here") became false
  with this change and were corrected in the same pass.
```

## What the risks turned into

```yaml
sqlite_variable_limit: >-
  Did not show in the test run. A free over 33,000 confirmed addresses, one
  bound variable each, passes against the SQLite the VM tests load (this
  machine's system library, 3.37.2), so nothing is chunked. The SQLite the
  Android build bundles (sqlite3_flutter_libs, a prebuilt) was not checked:
  its compile options are not in the pub cache, and no device run was part of
  this task. The test stays, so a test library with the default 32,766 limit
  fails it loudly; on a device it would show as the free logging severe.
lock_left_held_on_a_throw: >-
  A store whose bytes write throws is followed by a store and a removal of
  the same address in blob_store_test; neither waits.
malformed_held_payload: >-
  A held version whose attachments are not a list, or whose entries are
  not maps, carry a non-string hash or a path, names nothing and throws
  nothing (note_service_test).
```

## Mutation checks

Each of these was applied to the code on its own, the named test failed,
and the code was restored:

```yaml
removal_without_the_lock:          unnamed_blob_free_test, stored between the commit and the removal
no_notes_first_gate:               attachment_transfers_test, the notes come first
backlog_before_wanted:             attachment_transfers_test, a picture a drawing is waiting on
no_slice:                          attachment_transfers_test, the backlog ends once its slice is spent
every_failure_about_the_blob:      attachment_transfers_test, no headers in time / no response
no_failure_about_the_blob:         attachment_transfers_test, a 5xx / a body that stalled
```

## The done gate

```yaml
build_runner: exit 0
dart_format: 0 files changed
flutter_analyze: No issues found
flutter_test: >-
  First full run after the docs: 2487 passed, 1 failed. The failure was
  attachment_grid_view_test.dart:588, "a picture the account did not have
  yet is drawn in the tile already on screen once a later pass fetches it",
  with Bad state: No element from find.byType(RawImage). It passed the full
  run before that and the one after (2488 passed), and 22 targeted runs (16
  alone, 10 of them beside two other suites, 6 of the whole file). A
  worktree of main to compare against could not be built from the
  scratchpad: the toolchain guard runs fvm only from this frontend/. The
  test waits for the redraw with two 50 ms real-time windows; the tile's path
  after an arrival is announced is unchanged by this task.
cairn_arch_check: no findings
cairn_adr_check: no findings
greps: as the plan expects
```

## Review, first round (maintainer, 2026-09-14)

The three calls stand as the maintainer's: a refused upload keeps its row,
a failed upload stops only the uploads, any status backs a download off.
Four fixes came back:

```yaml
sqlite_variable_limit_is_a_bug: >-
  The maintainer: flutter test loads the system SQLite, which Ubuntu builds
  with a much higher limit; the app ships sqlite3_flutter_libs' SQLite, where
  a standard build allows 32766, so the free over about 33,000 pictures fails
  on a phone. The earlier entry calling it unverified was the wrong call.
  NoteRepository.namedAmong now asks 10,000 addresses to a statement. The
  plan's Strategy had left that method untouched; its answer does not
  change, only how many statements ask it. The free test runs on a database
  wrapped in a drift QueryInterceptor that refuses any statement binding more
  than 32766 variables, over 33,766 addresses; with chunks of 40,000 it
  fails. package:sqlite3 exposes no way to lower the limit itself, so the
  interceptor is how the test sees the phone's limit. The surprise is a trap
  in persistence.md, bound to frontend/lib/*/data/**.
grid_test_fixed_windows: >-
  attachment_grid_view_test's arrival test waits in a bounded loop of runAsync
  and pump (up to 500 turns of 10 ms) until the address is wanted, and again
  until a tile holds a decoded image, instead of three fixed 50 ms windows.
  The first one also raced: fetch finds nothing to fetch if the tile's open
  has not made the address wanted yet.
adr_index_row: doc/adr/README.md's ADR-0014 row said "partly built"; it now matches `cairn adr list --table`
architecture_index_row: >-
  frontend/doc/architecture.md's attachments.md row listed "what nothing
  evicts"; it now names the full copy, the pass order, kept once hashed, the
  free and the lock.
```

`cairn adr check` passed with the ADR-0014 index row stale. Rendering
`cairn adr list --table` against the README also shows the 0016 and 0028
rows disagreeing with their records; those predate this task and are left
as they are.

The gate after the review fixes: build_runner exit 0, format 0 files
changed, analyze clean, 2488 tests passed, `cairn arch check` and
`cairn adr check` no findings, gate greps as the plan expects.

## Review, second round (maintainer, 2026-09-14)

The four fixes stand. The 0016 and 0028 README rows are not drift (the
maintainer): `cairn adr list --table` appends the built_note text and the
hand-kept index leaves it out, so they stay as they are, and the earlier
entry saying they disagree was wrong.

```yaml
the_other_fixed_waits: >-
  The four remaining fixed 50 ms windows in attachment_grid_view_test.dart
  now wait in the bounded loop. "The bytes it kept are the bytes it draws"
  waits until a picture is drawn. "Two tiles drawing one blob ask the
  pipeline once" waits until both have drawn before it reads the ask count,
  since a second ask could only come from a load still running. The two
  absence checks, "a picture the account says is deleted draws no glyph" and
  "a picture sealed under an epoch this keyring does not hold yet keeps the
  placeholder", wait on a count of opens the pipeline has answered (thrown or
  not, _CountedPipeline) and then pump once more. The pipeline is asked when
  a load starts, so a "no glyph" check right after that ask would pass before
  the answer reached the tile.
mutations: >-
  BlobDeleted or DecryptionFailure drawing the glyph, a deleted address
  being downloaded again, and a cache key per provider instance each fail
  their test after the loop. Mutating BlobImage's == did not fail the
  ask-once test, because the image cache keys on obtainKey's string, not on
  the provider.
blob_image_kdoc: >-
  BlobImage's KDoc still said the blob store's "rule is that nothing
  evicts". The plan's deferral grep matches "Nothing evicts" with a capital
  N, so this lowercase one passed it; corrected, and a case-insensitive
  search finds no other.
```

The gate after the second round: build_runner exit 0, format 0 files
changed, analyze clean, 2488 tests passed, `cairn arch check` and
`cairn adr check` no findings. No fixed 50 ms wait remains in
attachment_grid_view_test.dart, and a case-insensitive search for "nothing
evicts" finds nothing.
