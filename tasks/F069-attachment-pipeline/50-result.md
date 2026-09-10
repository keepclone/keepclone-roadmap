# Result

## Commit

```text
feat(sync): seal, keep and deliver what a note will attach

An attachment can now be turned into something a note could point at:
sealed under a fresh content key wrapped by the account's epoch, kept on
the device as a file with a row over it, delivered inside the flush, and
fetched back when something is about to draw it. Nothing here knows what
a note is - bytes go in, an address comes back.

The blob carries its own binary framing rather than the record envelope's
JSON: base64 would have cost a third of 10 MiB on the wire and again in
heap, twice over. It is specified in doc/encryption.md byte for byte,
because another client has to reproduce it. There is no AAD, because a
blob's name is the hash of its own bytes and the note naming it is sealed
under its own record id.

Attaching the same bytes twice is one blob and one upload: the lookup is
a hash of the plaintext, kept on the device and never on the wire, since
sending it would hand the server the confirmation-of-file oracle
convergent encryption was rejected to avoid. The index is deliberately
not unique - two devices sealing one image legitimately produce two
addresses - and answers with the oldest row.

Before this, uploading raw bytes had nowhere to go: ApiClient was
JSON-only in both directions. It grows putBytes and getBytes inside its
own policy rather than beside it, so the token, the version header, the
two bounds and the refused-session report still happen exactly once. A
blob call takes a longer bound on whichever phase carries its bytes,
which is the headers phase for an upload.

Closes F069
```

## Summary

The client half of ADR-0014, up to but not including the note that names a
blob. Three seams in `sync/`, each with one job:

```text
BlobEnvelope   plaintext ⇄ the uploaded byte string, plus the address
BlobStore      the bytes and the row about them, in that order
BlobService    attach, open, uploadPending — the only one anything calls
```

A reviewer looking for where this could be wrong should start at
`blob_envelope.dart` (the framing is a cross-client contract), then
`api_client.dart` (`_sendRaw` was split so a raw-body call goes *through*
the existing policy rather than around it), then `sync_engine.dart` (a
required callback, so all ten construction sites were edited deliberately).

## Changes

```yaml
new — the pipeline:
  frontend/lib/sync/domain/blob_envelope.dart: >-
    The framing, `seal`/`open`, the address, and `sha256Hex`, which computes
    both hashes because they are one digest over different bytes. A framing
    failure is `BlobEnvelopeException`; a key that does not open a
    well-framed blob is `DecryptionFailure`, propagated rather than wrapped,
    because only the second becomes readable when a keyring arrives.
  frontend/lib/sync/domain/blob_bytes.dart: >-
    The port. Three methods over an address, no idea what a blob is for.
  frontend/lib/sync/data/file_blob_bytes.dart: >-
    One file per address under a directory it is handed. Writes `<hash>.part`
    and renames, and refuses a name that is not 64 lowercase hex — an address
    reaches it from a note record, which is another device's content.
  frontend/lib/sync/data/blobs_table.dart: >-
    `ciphertextHash` (primary key), `plaintextHash` (indexed, not unique),
    `sizeBytes`, `storedAt`, `uploadedAt`. The sixteenth table.
  frontend/lib/sync/data/blob_repository.dart: >-
    Rows only. `storedAt` is a parameter rather than a clock, which is what
    lets the oldest-row rule be tested rather than raced.
  frontend/lib/sync/domain/blob_store.dart: >-
    The pair, and the only writer of it: bytes before row, `storeAttached`
    pending and `storeFetched` confirmed, and `returnToPending` for the
    sweep that will follow.
  frontend/lib/sync/data/attachment_api_client.dart: >-
    The two calls, and the server's refusal codes as constants.
  frontend/lib/sync/domain/blob_transport.dart: >-
    The interface and `HttpBlobTransport`. `blob_not_found` becomes a null
    rather than a throw: it is an answer, and the way on from it is to
    upload again.
  frontend/lib/sync/domain/blob_service.dart: >-
    `attach`, `open`, `uploadPending`, the size cap, the address check on
    the way in, and the activity report. The three failures it raises are
    distinct on purpose: too large, unavailable, address mismatch.

modified:
  frontend/lib/core/network/api_client.dart: >-
    `_sendRaw` split into `_exchange` (one request, with the whole policy
    around it) and a JSON decode over it; `putBytes` and `getBytes` on the
    same path. `_refuse` is the failure half, unchanged in behaviour and
    now reachable from a call whose success body is not JSON.
  frontend/lib/core/network/api_timeouts.dart: >-
    `blobBodyTimeout`, two minutes, with what it buys and what it costs.
  frontend/lib/sync/domain/sync_engine.dart: >-
    `DeliverPendingBlobs`, required, called after the pull and before the
    rejoin's early return — a blob answers no question about what the
    account still holds, so getting it to safety is never the unsafe half.
  frontend/lib/sync/sync_module.dart: >-
    `BlobService` in the per-session stack, reporting activity itself; the
    device-scoped `BlobStore` taken in; `blobService` published for the
    task that will draw one.
  frontend/lib/main.dart, frontend/lib/app.dart: >-
    The blob directory resolved beside the database's own file and handed
    down as a port; the store built in `app.dart` beside the other
    repositories.
  frontend/lib/database/app_database.dart: the table.

tests:
  frontend/test/sync/blob_envelope_test.dart: >-
    Round trip, the framing byte for byte, an empty attachment, and the
    five ways it refuses.
  frontend/test/sync/blob_store_test.dart: >-
    The store, and `FileBlobBytes` against a temp directory — the one place
    the `.part` rename can be proved.
  frontend/test/sync/blob_service_test.dart: >-
    Attaching, delivering and opening, including the restart and the two
    orderings' consequences.
  frontend/test/sync/http_blob_transport_test.dart: >-
    Raw bytes through `MockClient`, the headers, 200 and 201, and a blob
    the account no longer holds.
  frontend/test/support/test_blobs.dart: the in-memory port, shared.
  frontend/test/support/test_services.dart: a `blobStore` over it.
  ten SyncEngine and SyncModule construction sites: >-
    Each edited to say what it delivers, which is what a required
    parameter is for.
```

## Tests

```text
fvm flutter analyze     No issues found
fvm dart format .       nothing left to reformat
fvm flutter test        All tests passed (2045, from 1991)
cairn arch check        no findings
```

The five greps in the plan's gate, each empty at the baseline:

```text
plaintextHash in the transport or the api client   nothing
BlobEnvelope|BlobService|BlobStore in notes/, core/  nothing
blobsNotYetStored                                  nothing
path_provider under lib/sync/                      nothing
'^## The blob envelope' in doc/encryption.md        one line
```

Not run, and named as out of the gate by the plan: `backend/./gradlew test`
(no Kotlin changed), `tool/smoke_test.py` and `test_live/` (both need the
shared stack), `tool/golden_path_check.py` (no screen changed).

**Nothing here has run against a real server.** The wire shape is asserted
through `MockClient` against the backend's own DTOs and error codes; the
first thing that will exercise it for real is whatever names a blob from a
note.

## Documentation

```yaml
doc/encryption.md: >-
  "## The blob envelope", between the record envelope and the suite: the
  byte table, why binary, why fixed offsets, why no AAD, and that the
  plaintext hash is device-local.
doc/architecture/wire-contract.md: >-
  "The client half is not built" replaced by what is built and what is
  still missing — the reference and the sweep.
frontend/doc/architecture/attachments.md: >-
  New. The three seams, dedup, the two orderings, where the bytes live,
  what a failed upload does, and what is not here.
frontend/doc/architecture/sync-scheduler.md: >-
  A new trap beside the existing bounds one: an upload spends its bytes in
  the headers phase, so bounding the body would have been the wrong bound.
  `cairn context` returns it for `attachment_api_client.dart`.
frontend/doc/architecture/persistence.md: the row, and what `blobs` is.
frontend/doc/architecture/scope-and-limits.md: >-
  "Attachments are designed and unbuilt" was about to become false. Not on
  the plan's list; corrected because it would have been a confidently wrong
  doc the moment this landed.
frontend/doc/architecture.md, frontend/doc/slices/sync/{meta.yml,sync.md}: >-
  The index row, the doc list, and what sync now owns that is not a record.

left alone deliberately:
  doc/adr/0014: >-
    `built: none` stays. ADR-0014's own revision says F071 is what turns it
    from a design into a description of what was built, and the sweep is
    not here.
  frontend/CLAUDE.md: >-
    Its web claim is a real finding and a task of its own; the port this
    task builds is justified by the tests that use it.
```

## Follow-up

```yaml
ADR-0028 owes one corrected line: >-
  Its 2026-09-10 revision says `blobs-not-yet-stored` "lands with F069".
  It does not: the hold is a fact about a note referencing a hash, and no
  note can name one yet. This task's description records the correction and
  its Boundaries kept it out; the record itself is untouched, because
  editing another decision's revision history is not this task's to do.
the two calls nothing uses: >-
  `BlobBytes.remove` and `BlobStore.returnToPending` exist with no caller in
  `lib/`. Both are the sweep's, and `returnToPending` is what the acceptance
  criteria required proving. If F071 slips far enough that they are still
  unreferenced, they are the first thing a reader will ask about.
the body is buffered end to end: >-
  10 MiB of Dart heap in each direction, plus plaintext and ciphertext
  during sealing. Accepted here and symmetric with the server's own accepted
  cost; streaming is a change to `ApiClient`'s shape.
blobBodyTimeout is a number nobody measured: >-
  Two minutes, reasoned from 10 MiB at ~85 kB/s. It says so where it is
  defined. A measurement on a real phone connection is what should replace
  it.
hashing and sealing run on the UI isolate: >-
  SHA-256 and a seal over 10 MiB run where the frame does. `compute()` is
  the known answer; the plan's stance is to measure before paying for an
  isolate hop, and nothing has measured yet.
```
