# Result

## Commit

```text
feat(backend): give an account somewhere to keep its attachments

ADR-0014 designed the blob store and nothing stored a byte. A ninth
slice, attachment/, owns attachment_blobs and four calls over it: a
blob goes to the address its ciphertext hashes to, comes back
unchanged, lists as (hash, size) without ever selecting the bytes, and
can be proposed for collection.

The client names the address and the server verifies it, so a PUT is
idempotent by construction and a lost ack costs a round trip. The
10 MiB cap is enforced by the read one byte past the ceiling rather
than by Content-Length, because a converter that has already buffered
the body has spent exactly what the cap exists to bound.

Two of collection's four rails live here. The account-position check
is a locking read of the account row through a new account/ port and
not a comparison: an unlocked read answers truthfully and still lets a
push land between the answer and the delete, which closes that race
only nearly. The grace window is a predicate inside the delete, and a
re-upload of bytes the account already holds refreshes it -- attaching
an image it already has is the case that rail exists for.

Closes F068
```

## Summary

The server can now hold an account's encrypted attachments and hand them
back, which is what `F069` uploads to and `F071` reclaims from. It stores,
addresses and deletes them without ever looking inside one: the only thing
computed over the bytes is the SHA-256 that checks the address they were
sent to.

Where to look, in the order the risk sits:

```yaml
the lock: >-
  AccountSequence.hasAdvancedSince is a *locking* read — `for no key
  update`, so it conflicts with push's own update of `last_seq` and with
  nothing else. It is the only part of this change that fails silently if
  someone simplifies it, which is why there is a test that commits a push
  during a collect and why the reasoning is on three pages rather than one.
the cap: >-
  Enforced by reading one byte past the ceiling, never by the declared
  length. `server.tomcat.max-swallow-size` moved with it: past that bound
  Tomcat aborts a body the application declined to read, and a refusal
  arriving as a reset is one a client retries forever.
the table: >-
  No record id, no reference count, no device id, and the migration says
  why. `size_bytes` is stored so the listing statement never names `bytes`.
```

## Changes

```yaml
new:
  backend/src/main/resources/db/migration/V2__attachment_blobs.sql: >-
    `attachment_blobs`, keyed `(account_id, ciphertext_hash)` — which is also
    the keyset index the listing pages on, so there is no second index.
    `bytes` is `storage external` because ciphertext does not compress. The
    comments carry what the table may never learn, and why the one write to
    an existing row (the dedup refresh) is deliberate.
  backend/.../attachment/AttachmentController.kt: >-
    Four routes under `/attachment/blobs`. The upload binds an `InputStream`
    rather than a `ByteArray`, and answers 201 or 200 by whether the row is
    new.
  backend/.../attachment/AttachmentService.kt: >-
    The bounded read and the cap, the hash check, and the collect transaction
    in the order the rails need — check-and-lock, windowed delete, survivors
    read back rather than predicted. Five refusal types live here.
  backend/.../attachment/BlobsRepository.kt: >-
    Upsert returning whether it inserted (`xmax = 0`), fetch, keyset page,
    windowed delete-returning, survivors. The page statement does not name
    `bytes`, and that is the point of it.
  backend/.../attachment/AttachmentProperties.kt: cap, grace window, page size
  backend/.../attachment/dto/AttachmentDtos.kt: >-
    The hash pattern and the digest it describes, the wire shapes, and the
    codes a client acts on.
  backend/.../account/AccountSequence.kt: >-
    The rail-3 port. Its KDoc carries the part invisible at the call site:
    the read holds the account row until the caller's transaction ends.
  backend/doc/slices/attachment/{meta.yml,attachment.md}: the ninth slice
  backend/.../attachment/AttachmentApiTest.kt: 13 tests, over HTTP
  backend/.../attachment/BlobCollectionTest.kt: 8 tests, the two rails

modified:
  backend/.../account/AccountRepository.kt: >-
    One native query. JPA's `PESSIMISTIC_WRITE` can only render `for update`,
    which additionally conflicts with the `for key share` an insert
    referencing the account takes — that would queue an unrelated upload
    behind a collection.
  backend/.../config/ApiExceptionHandler.kt: five codes, one line each
  backend/src/main/resources/application.yml: >-
    `keepclone.attachment.*`, and `server.tomcat.max-swallow-size` raised to
    clear the cap with the reason beside it.
  backend/src/test/.../support/ApiTestClient.kt: >-
    Raw-body upload and download, the listing and the proposal. The upload
    takes an optional `declaredLength`, so a test can send a body that lies
    about its own size.
  backend/tool/smoke_test.py: >-
    A raw-body request path, sharing one `send()` with the JSON one so both
    declare the version and carry the token identically; then §9c and two
    isolation checks in §10.
  backend/doc/architecture{.md,/api.md,/persistence.md,/slices.md}: below
  backend/doc/slices/{README.md,account/account.md,config/meta.yml}: below
  backend/CLAUDE.md: the package list, the two new rules, the persistence note
  doc/architecture{.md,/wire-contract.md}: the server half is built
```

## Tests

```yaml
cd backend && ./gradlew test:
  result: BUILD SUCCESSFUL — 21 new tests, and the pre-existing suite green
  baseline: >-
    The same command on `main` came back BUILD SUCCESSFUL with every task
    UP-TO-DATE, so it executed no test; the run above is the first that
    actually ran one on this branch. Nothing was failing before and nothing
    is failing now.

cairn arch check: no findings, with the ninth slice and its three new edges

the lock, checked by removing it: >-
  `for no key update` was taken out of the query and the suite re-run. Exactly
  one test failed — "a push cannot commit while a proposal holds the account"
  — and the other seven collection tests still passed. The lock was put back
  and the suite is green again. That is what says the test pins the lock
  rather than the feature.

by hand, against a running stack:
  cd backend && python3 tool/smoke_test.py: NOT RUN — see Follow-up
```

**What the new tests pin**, beyond the happy path:

- the same bytes twice leave one row, and the second answers 200
- an upload naming the wrong address stores nothing, and leaves a blob
  already at that address alone
- an oversized upload is refused with the `{"error": …}` body — asserted on
  the body and not only the status — and one that *lies about its length* is
  refused identically
- a blob exactly at the ceiling is stored, so the bound is not off by one
- a blob is unreachable from another account's token by hash, and that
  account's own listing is empty
- the listing pages, a second page continues where the first ended, and
  `next_after` is absent rather than null on the last one
- a listed blob carries two properties and no third
- a stale proposal is refused whole and every named blob survives; the same
  proposal lands once it names where the account actually is
- a blob younger than the window survives and is reported as `too_young`
- a dedup hit makes an old blob young again
- a push cannot commit while a proposal holds the account
- an absent hash answers 404 with the code `F069` acts on

## Documentation

Updated in this change:

- `backend/doc/slices/attachment/` — the slice's own page: why this is not a
  second table in `sync/`, the rules that live here, the two rails, and what
  the table may never learn
- `backend/doc/architecture/persistence.md` — the eighth table's row, and two
  new load-bearing details: `external` storage with `size_bytes` beside it,
  and **the collection rail is a lock, not a comparison**, as a `trap:` block
  naming the code it is about
- `backend/doc/architecture/api.md` — the four endpoints and the rules over
  them; the "both opaque blobs are capped" paragraph is now three caps and
  says where each is checked and why there
- `backend/doc/slices/README.md`, `account/account.md`, `config/meta.yml` —
  the ninth row, the edges, and the port table. `account.md` carries the
  lock's reasoning because the edge's *point* is the lock, and no registry
  field can hold that
- `backend/doc/architecture/slices.md` — why `attachment/` is a separate cut
  when it looks like a second `sync/`
- `backend/CLAUDE.md`, `backend/doc/architecture.md`, `doc/architecture.md`
- `doc/architecture/wire-contract.md` — "Designed, not built" is gone; the
  server half is described as built and the client half and collection are
  named as still missing

Deliberately left alone:

- **`ADR-0014`'s `built:` stays `none`.** `F071` is what turns that record
  from a design into a description, and it names the revision in its own
  criteria.
- **"Attachments, per ADR-0014" stays in `doc/architecture/scope-and-limits.md`.**
  The feature is unbuilt after this task; nothing on a device can attach one.
- `API_VERSION` — a new endpoint is additive (ADR-0029).
- `SNAPSHOT_CONTENT_MAX_LENGTH` and the key-material cap; the three caps are
  three numbers about three different things and were not generalised.

## Follow-up

```yaml
smoke_test.py was not run:
  why: >-
    It runs against a stack on :8080, which is machine-wide — every worktree
    shares it, and rebuilding it replaces everybody's. It belongs to no
    task's done gate for that reason. The checks are written and the file
    parses; they have not been executed against a running server.
  how: cd backend && docker compose up --build -d && python3 tool/smoke_test.py

heap under concurrent uploads:
  what: >-
    Ten concurrent 10 MiB uploads is 100 MB of heap in the worst case, and the
    container sets no heap size. ADR-0014 accepts the cost of `bytea` and
    names no number; this task did not set one either.
  where: a finding for `F035`, which owns enforcement, not a silent addition here

the client half:
  F069: uploads to this, and is what the `blob_not_found` code is for
  F071: the sweep, rails 1 and 2, and ADR-0014's `built:` field
  F027: the storage-metrics endpoint, which counts this table
