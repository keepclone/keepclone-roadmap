# Plan

## Analysis

What exists, and what each of it settles for this work:

```yaml
the server half, built (F068):
  PUT /attachment/blobs/{hash}: >-
    raw octet-stream body, 201 when stored and 200 on a dedup hit; refuses
    `hash_mismatch` and `blob_too_large`. The address is a lowercase SHA-256
    in hex, 64 characters (`attachment/dto/AttachmentDtos.kt`).
  GET /attachment/blobs/{hash}: raw bytes back, or 404 `blob_not_found`
  cap: 10 MiB on the uploaded bytes, enforced by the read

frontend/lib/core/crypto/crypto_suite.dart: >-
  `seal` draws a 24-byte XChaCha20 nonce and appends the 16-byte Poly1305
  tag to the ciphertext; `open` throws `DecryptionFailure`. `newKey()` is
  32 bytes.

frontend/lib/sync/domain/sync_codec.dart: >-
  The reference envelope: a fresh content key per record version, wrapped
  under `keyring.activeEpoch`, both seals binding the record id as AAD, all
  binary fields base64url. `Aead1SyncCodec` is what the blob envelope
  mirrors in structure and deliberately not in encoding.

frontend/lib/core/network/api_client.dart: >-
  Every call goes through `_sendRaw`, which is JSON in both directions. It
  is also the one place that attaches the bearer token, declares
  `Keepclone-Api-Version`, bounds both request phases and reports a refused
  session. A raw-body call has to go through it, not around it.

frontend/lib/sync/domain/sync_engine.dart:131 `_flush`: >-
  `_replayHeld` → `_fetchFirst` → `_pullAll` → `_pushQueued` →
  `_purgeSuperseded` → `_purgeFinishedRecords`. The blob upload goes between
  the pull and the push.

frontend/lib/sync/sync_module.dart:364 `_assemble`: >-
  The per-session stack: one `ApiClient` carrying the token, the codec built
  over the session's keyring, released when the session goes. Anything that
  seals with the account's keys or reaches the server belongs here.

frontend/lib/main.dart:23,42: >-
  `AppDatabase` and `SnapshotQueue` — the device-scoped things, built before
  any module and outliving every session. The blob directory is resolved
  here, beside where the database resolves its own.

frontend/lib/database/app_database.dart:93: >-
  `dart:io` and `NativeDatabase`. The client does not run on web today, and
  it is not this task that changes that.
```

## Implementation Strategy

Three seams, in `sync/`:

```text
BlobEnvelope   plaintext ⇄ the uploaded byte string. Knows the keyring and
               the framing; knows nothing about storage or the network.
BlobStore      the bytes and the row about them. Knows the drift table and
               the BlobBytes port; knows nothing about crypto or the wire.
BlobService    attach, open, uploadPending. The only thing that holds all
               three, and the only thing the rest of the app calls.
```

### The envelope

A blob is **self-contained**, and the address is SHA-256 over the whole
uploaded byte string:

```text
offset  size   field
------  ----   -----------------------------------------
0       1      format version (1)
1       4      epoch number, uint32 big-endian
5       24     wrapped-key nonce
29      48     wrapped content key (32 key + 16 tag)
77      24     content nonce
101     ...    ciphertext + Poly1305 tag

address = sha256(bytes 0..end), lowercase hex
```

Fixed offsets rather than length prefixes: every field has one size in
`aead-1`, and a length a reader trusts is a length an attacker sets. A
version byte that is not 1 is refused rather than guessed at, the way an
unknown `enc` is.

**No AAD.** A record binds its id because a host could otherwise splice one
record's ciphertext onto another. A blob has no such address to be moved to:
its name *is* the hash of these bytes, and the note that names it is sealed
under its own record id. ADR-0034 says this in as many words — "the blob's
content hash is not what protects this field, the note's own seal is".

Binary rather than the record envelope's JSON+base64url, because base64
would cost a third of 10 MiB on the wire and again in heap, twice over.

**Rejected: reusing `SyncCodec`.** The two look alike and are not the same
contract — one is a string in a JSON column, the other is a byte body at a
content address. A shared abstraction over them would have to be generic in
its encoding, which is the whole of what differs.

### Dedup

The local row carries a second, **device-only** hash: SHA-256 of the
plaintext. `attach` looks there first and returns the address the account
already holds rather than sealing again, so the same bytes attached twice
are one local blob and one upload. It is computed on the download path too,
so bytes that arrived from a sibling and are later attached here from a
gallery reuse that sibling's address.

**The index is not unique, and that is not an oversight.** Two devices
sealing one image produce two addresses for one plaintext, and both can
legitimately end up on one device. The lookup answers with the oldest row.

### The bytes, behind a port

```dart
abstract interface class BlobBytes {
  Future<void> write(String ciphertextHash, List<int> bytes);
  Future<List<int>?> read(String ciphertextHash);
  Future<void> remove(String ciphertextHash);
}
```

`FileBlobBytes` writes `<dir>/<hash>` under a directory it is handed —
`main.dart` resolves it from `path_provider`, beside where the database
resolves its own file. A unit test hands an in-memory implementation and
never touches a filesystem, which is the port's first payer; an IndexedDB
implementation is where it would go if the database ever grows one.

**Two orderings are load-bearing.** A write goes to `<hash>.part` and is
renamed, so a process that dies mid-write cannot leave a truncated file that
looks whole. And the bytes are written *before* the row: an orphan file is
harmless and the next attach overwrites it, where a row without its file is
an index that lies.

### Delivery

`BlobTransport` (domain interface) over `AttachmentApiClient` (data), the
shape `SyncTransport`/`HttpSyncTransport`/`SyncApiClient` already has, so a
service test fakes the interface and one client test drives real bytes
through `MockClient`.

`ApiClient` grows `putBytes(path, bytes)` and `getBytes(path)` — inside it,
never beside it: the token, the version header, the two-phase bound and the
`SessionRejected` report all live in `_sendRaw` and a raw-body call that
went around them would be a second authentication policy.

A blob call takes its own body bound, `blobBodyTimeout`, in
`api_timeouts.dart` with the reason beside the two that are there: the
existing 20 s is sized for a pull page, and 10 MiB on a phone connection is
not one.

### Where the upload runs

`SyncEngine._flush` gains one step between `_pullAll` and `_pushQueued`.
The engine takes it as a callback, the way it takes `onActivity`:

```dart
typedef DeliverPendingBlobs = Future<void> Function();
```

Required rather than defaulted — a composition that silently uploads nothing
is exactly the failure this cannot afford — with existing engine tests
passing `() async {}` explicitly.

`SyncActivity.uploading` is reported by `BlobService`, not by the engine: the
rule is "reported only where there is work", and the service is what knows
whether anything is pending.

### What a failed upload does

```yaml
unreachable / 5xx / timeout: >-
  The row stays pending and the next flush tries again. Being offline is an
  expected state here, not an error to surface.
hash_mismatch: >-
  This build sealed or hashed wrongly. Logged severe, row left pending: a
  fixed build heals it, where dropping the row would lose the only copy.
blob_too_large: >-
  Unreachable — `attach` refuses before it seals. Logged severe if it ever
  arrives, for the same reason.
```

`attach` refuses plaintext above `10 MiB - 117` bytes (the header plus the
tag) with a typed failure. Giving that failure a surface is `F077`'s.

## Files to Modify

```yaml
new:
  frontend/lib/sync/domain/blob_envelope.dart: >-
    The framing, `seal`/`open`, the address, and the version byte. Holds the
    keyring and the suite.
  frontend/lib/sync/domain/blob_bytes.dart: the port
  frontend/lib/sync/domain/blob_store.dart: >-
    The bytes and the row about them, over `BlobRepository` and `BlobBytes`.
    The two orderings below live here, in one place, rather than in whoever
    happens to be writing.
  frontend/lib/sync/domain/blob_service.dart: >-
    `attach`, `open`, `uploadPending`, the size cap, hash verification on the
    way in, and the activity report.
  frontend/lib/sync/domain/blob_transport.dart: >-
    The interface, and `HttpBlobTransport` over the api client, mirroring
    `http_sync_transport.dart`.
  frontend/lib/sync/data/blobs_table.dart: >-
    `ciphertextHash` (primary key), `plaintextHash` (indexed, not unique),
    `sizeBytes`, `storedAt`, `uploadedAt` — null meaning the server has not
    confirmed it.
  frontend/lib/sync/data/blob_repository.dart: rows only
  frontend/lib/sync/data/file_blob_bytes.dart: the file-backed port
  frontend/lib/sync/data/attachment_api_client.dart: the two calls
  frontend/doc/architecture/attachments.md: >-
    The client pipeline: the three seams, the framing, why dedup is local,
    what nothing evicts, and where the upload runs.

modified:
  frontend/lib/core/network/api_client.dart: putBytes, getBytes
  frontend/lib/core/network/api_timeouts.dart: blobBodyTimeout
  frontend/lib/database/app_database.dart: the sixteenth table
  frontend/lib/sync/domain/sync_engine.dart: >-
    `DeliverPendingBlobs`, and one step between the pull and the push.
  frontend/lib/sync/sync_module.dart: >-
    `BlobService` in the per-session stack beside the engine, and published
    so the next task's editor can reach it.
  frontend/lib/main.dart: the blob directory, and `FileBlobBytes` over it
  frontend/lib/app.dart: passes it through to the sync module
  doc/encryption.md: "## The blob envelope", after the record envelope
  doc/architecture/wire-contract.md: >-
    "The client half is not built" becomes: sealing, storing, uploading and
    fetching are; the reference and collection are not.
  frontend/doc/architecture.md: the index row
  frontend/doc/slices/sync/{meta.yml,sync.md}: the doc list, and what sync
    now owns that is not a record
  frontend/doc/architecture/persistence.md: the table's row

new tests:
  frontend/test/sync/blob_envelope_test.dart
  frontend/test/sync/blob_store_test.dart
  frontend/test/sync/blob_service_test.dart
  frontend/test/sync/http_blob_transport_test.dart
```

## Task Checklist

1. `BlobEnvelope`: seal, open, address. Round trip; a wrong epoch key;
   tampered bytes; a version byte that is not 1; a body too short to hold
   the header.
2. The table, `BlobRepository`, the `BlobBytes` port with `FileBlobBytes`,
   and `BlobStore` over the two. Prove the two orderings: an interrupted
   write leaves nothing readable, and no row ever names bytes that are
   absent.
3. `BlobService.attach`: the plaintext-hash lookup, the size cap, the row.
   Prove attaching twice is one blob and one pending upload, across a
   restart, and that it works with the transport refusing every call.
4. `ApiClient.putBytes`/`getBytes` and `AttachmentApiClient`, driven through
   `MockClient`. Prove the body is the raw bytes, that the version header
   and the token are on it, that 200 and 201 are both success, and that
   `blob_not_found` is recognisable to a caller.
5. `BlobService.uploadPending`: pending set, confirm on success, retry after
   a failure, and a blob returned to the pending set uploaded again.
6. `BlobService.open`: local first; download, verify the address, open,
   store. Prove that bytes which do not hash to their address are refused
   and not stored, and that a blob no key opens fails as
   `DecryptionFailure` and leaves nothing cached as valid.
7. Wire it: the engine's step between the pull and the push, the module's
   per-session stack, `main.dart` and `app.dart`. Prove the upload runs
   before the push and that a flush with nothing pending reports no
   activity.
8. Docs, in the same pass: the envelope in `doc/encryption.md`, the pipeline
   page, the wire contract's sentence, the slice record, persistence, the
   index.

## Boundaries

**The outbox hold is not built here.** Nothing in this task adds a sixth
value to `OutboxHold`, touches `SyncEngine._gate`, `_passGate` or
`_holdFor`, `record_attention.dart`, `record_attention_text.dart` or
`SyncStatus._needingAttention`. `blobs-not-yet-stored` is a fact about a
note referencing a hash, the gate asks the domain that owns the record
(ADR-0023), and the note has nowhere to name a hash until the field exists.
It lands with the field, in the task being split out of `F070`.

**No note learns about a blob.** No `attachments` field on the note payload,
no change to `NoteRecordHandler`, `payloadFields`, `holdsContent`,
`NotePreview` or any note table or screen. `mime`, `width` and `height` are
the reference's, not the blob's — this task's `attach` takes bytes and
answers with an address.

**`SyncCodec` is untouched**, and no abstraction is extracted over it and
`BlobEnvelope`. A record envelope is a JSON string in a text column; a blob
is a byte body at a content address. What they share is the key hierarchy,
which is `CryptoSuite` and already shared.

**No eviction, no budget, no `last_read` column.** The maintainer settled
this: every fetched blob stays. Adding a ceiling here would be scope nobody
asked for, and the retention rule the pin implies has nothing to protect
against until one exists.

**`apiVersion` does not move.** F068's endpoints are additive under
ADR-0029, and `wire-contract.md` already describes them as built.

**Nothing implements `GET /attachment/blobs` or `:collect`.** The listing
and the proposal are `F071`'s, and building half of them here would leave a
sweep nobody drives.

**No surface for a refused attachment.** `attach` throws; giving the user a
sentence about it is `F077`'s.

**`frontend/CLAUDE.md`'s web claim is left alone.** That the docs say this
client ships to web while `AppDatabase` opens through `dart:io` is a real
finding and a task of its own; the port this task builds is justified by the
unit tests that use it, not by a platform the database blocks.

**No new pub dependency.** `crypto` (SHA-256) and `path_provider` are both
already in `pubspec.yaml`.

## Definition of done

```sh
cd frontend && fvm flutter analyze                        # no issues
cd frontend && fvm flutter test                           # all green
cd frontend && fvm dart format .                          # nothing reformatted
cairn arch check                                          # no findings

# the plaintext hash is device-only and never crosses the wire
grep -rn "plaintextHash" frontend/lib/sync/data/attachment_api_client.dart \
                          frontend/lib/sync/domain/blob_transport.dart
                                                          # returns nothing

# the pipeline is sync's, and no other slice reaches into it
grep -rn "BlobEnvelope\|BlobService\|BlobStore" frontend/lib/notes/ \
                                                 frontend/lib/core/
                                                          # returns nothing

# the hold is the next task's, not this one's
grep -rni "blobsNotYetStored\|blobs-not-yet-stored" frontend/lib/
                                                          # returns nothing

# the port is the only door to the bytes
grep -rn "path_provider\|getApplicationSupportDirectory" frontend/lib/sync/
                                                          # returns nothing

# the envelope is specified where another client would look for it
grep -n "^## The blob envelope" doc/encryption.md          # one line
```

The baseline for the three greps is established before the first edit;
each names something only this change can create.

Not in the gate, deliberately: `backend/./gradlew test` (this task changes
no Kotlin), `tool/smoke_test.py` and `test_live/` (both need the shared
machine-wide stack and belong to no task's gate), and
`tool/golden_path_check.py` (it drives the golden path, which gains nothing
here — no screen changes).

## Risks

```yaml
the whole body is buffered:
  what: >-
    `http.Request` holds the body in memory and `http.Response` holds the
    answer, so a 10 MiB blob is 10 MiB of Dart heap in each direction, plus
    the plaintext and the ciphertext during sealing.
  shows_as: an out-of-memory kill on a low-end Android device
  stance: >-
    Accepted, and symmetric with the server's own accepted cost (ADR-0014
    r5). Streaming both ends is a change to `ApiClient`'s shape and is not
    this task's.

the body bound:
  what: 20 s is sized for a pull page, not for 10 MiB on a phone connection
  shows_as: >-
    an upload that never completes and a blob that stays pending forever on
    a slow link, with the app reporting nothing wrong
  stance: >-
    `blobBodyTimeout` is a separate constant with its reasoning written
    beside the existing two. It is a number chosen without measurement, and
    it says so.

the engine grows a step:
  what: >-
    `_flush` gaining work ahead of the push moves timing several engine
    tests assert on
  shows_as: existing sync tests failing for a reason unrelated to blobs
  stance: >-
    The callback is required, so every existing construction site is edited
    deliberately rather than inheriting a default nobody read.

the dedup index:
  what: >-
    A unique constraint on the plaintext hash would look right and would
    fail on a legitimate state — two devices sealing one image, both
    addresses ending up here.
  shows_as: >-
    a download throwing at the moment a sibling's copy of an image this
    device already attached arrives
  stance: >-
    Non-unique index, lookup answers with the oldest row. There is a test
    for exactly that pair.

hashing on the UI isolate:
  what: SHA-256 and a seal over 10 MiB run where the frame does
  shows_as: a dropped frame when a large image is attached
  stance: >-
    Measure before moving it. `compute()` is available and this project
    already names it as the answer; adding an isolate hop for a cost nobody
    has observed is the more expensive mistake.
```
