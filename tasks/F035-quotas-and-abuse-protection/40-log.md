# Log

## Baseline (before the first edit, on `feat/F035-bound-account-storage` cut from `main` at a2daa15)

The task's ADRs (0035, 0036) were on `agent1` and not `main` when
execution began; the maintainer brought `main` level with it before the
branch was cut, so the branch starts from a `main` that carries them.

```text
./gradlew test --rerun-tasks      BUILD SUCCESSFUL, 163 tests, 0 failures, 17 classes
cairn arch check                  No findings
grep content_json|… StorageCeiling.kt AccountRepository.kt
                                  StorageCeiling.kt does not exist; AccountRepository.kt no hit
grep -rl StorageCeiling sync/ attachment/   no hit
grep -c roomFor|requireRoom KeyMaterialService.kt   0
grep "nothing yet refuses" api.md             line 168 — the sentence this task removes
grep "no account-wide ceiling" application.yml line 81 — the comment this task corrects
grep limit_req backend/README.md              no hit
grep "^built: full" ADR-0035                  no hit (built: none)
smoke_test.py                                 not run at baseline; needs a stack of one's own
```

Every line's baseline is the state the change is meant to move, so none
contradicts its own expectation.

## Where the plan was wrong, and what changed

- **Today's client does not classify 507 as a defect.**
  `frontend/lib/sync/domain/sync_failure.dart` maps every status >= 500 to
  `temporary`, so a 507 upload stays queued and is retried each tick. A push
  refusal carrying `account_full` is held by `SyncEngine._holdRejected` as
  `OutboxHold.rejectedPermanently`, as every reason but
  `record_version_moved` is — reported as permanent, and cleared only by a
  newer version or a user retry, never by space being freed. Neither
  arises on a stack that sets no limit; the second misleads on a bounded
  one, which is a follow-up rather
  than something this task changes (Boundaries: nothing under `frontend/`).
  `doc/architecture/wire-contract.md` says what today's client does.
- **Two test files, not one.** "Bounded by the default when one is
  configured, unbounded when none is" needs two Spring contexts. Followed
  the `ClosedRegistrationApiTest` precedent: `StorageCeilingDefaultApiTest`
  carries `default-bytes=64B`, `StorageCeilingApiTest` runs without one.
- **`config/meta.yml` also lists `ACCOUNT_FULL`.** The handler imports the
  code rather than spelling a literal, as it does for the attachment codes.
  Checked what `cairn arch check` makes of the `via` entries: it is
  file-grained, so `ACCOUNT_FULL` and `AccountFullException` are already
  covered by the `StorageCeiling` entry (same file). Removing that entry from
  `sync/meta.yml` reports two findings; the extra names are documentation.
- **Compose uses a value-less key**, `KEEPCLONE_ACCOUNT_STORAGE_DEFAULT_BYTES:`,
  not `${VAR:-}`. Compose passes it only when the shell sets it, so the
  Risk about an empty string binding to `DataSize` never arises. Verified:
  on the unbounded run the variable is absent from the container's `env`;
  on the bounded run it is `4096`.
- **The limit projection reads `limitUntil` as `Instant?`**, not
  `OffsetDateTime` (step 4). Spring Data converts the native tuple's value.
  The lapse tests are what prove it: a value read as null would count a
  lapsed limit as in force, and both lapse tests would fail.

## Decisions taken inside the plan's shape

- `roomFor`/`requireRoom` are `Propagation.MANDATORY`, where
  `AccountSequence` is plain `@Transactional`: the lock is worthless outside
  the caller's transaction, and MANDATORY makes that misuse throw instead of
  answering with a released lock.
- `V4` adds `check (storage_limit_bytes >= 0)`, and
  `AccountStorageProperties` refuses a negative default at startup. A
  negative limit typed to mean "unlimited" would otherwise refuse every
  write and say only that the account is full; null already means
  unlimited.
- The upload's dedup check stays outside the lock, as planned. Two edges
  follow and are written on `AttachmentService.store`: two devices uploading
  the same new blob at the last of the room can see the second refused
  though the first stored it (its retry is a dedup hit), and a blob
  collected between the check and the upsert comes back uncounted, bounded
  by one blob.

## Docs kept true outside the plan's file list

Each was made false, or found false, by this change:
`AccountSequence.kt` KDoc and the matching sentences in `account.md` and
`persistence.md` said an upload is never queued behind a collection (a new
blob now is); `AttachmentProperties.kt` KDoc said the account-wide figure
is not built; `backend/CLAUDE.md` said `lockAndReadLastSeq` is the one
native query outside `JdbcClient`; `doc/adr/README.md` listed ADR-0014 as
"not built" though its frontmatter says `full` since F071 — corrected in
the same pass as its revision line.

## Proving the tests can fail

Every new test passed first time, so the code was mutated and the class
rerun, each mutation reverted before the next:

```text
row lock removed from lockAndReadStorageLimit   racing uploads test fails
replays counted in bytesAdded                   replay + partly-stored tests fail
`<` instead of `<=` in roomFor                  5 exact-limit tests fail
acceptedBytes never accumulated                 group-order test fails
```

## Smoke test

The first bounded run died with `ConnectionResetError`: `docker compose up
-d` recreated the backend container, and `Api.wait_until_healthy` catches
`URLError` and `TimeoutError` but not a reset. Waited for health with curl
and reran — 99/99. Not changed here.

## After review: a correction, and the two unfiled items done on the branch

- **The first entry above has the mechanism wrong for uploads.** A blob
  upload never reaches `classifySyncFailure`. `BlobService.uploadPending`
  catches the `ApiException` itself, treats only `hash_mismatch` and
  `blob_too_large` as a refusal, and on anything else — a 507 included —
  logs, stops the blob pass and leaves the blob pending; the flush goes on
  to push. The note that references the blob waits under
  `OutboxHold.blobsNotYetStored`, the hold that is deliberately never
  reported as a fault. So the outcome ("retried each tick") was right, and
  what it misses is that the user is told nothing. The push half stands as
  written.
- **`Api.wait_until_healthy` fixed**, at the maintainer's request. Reproduced
  first against a stack of my own: recreating the backend container and
  running the unfixed script straight after exits with
  `ConnectionResetError` raised inside `wait_until_healthy`. urllib wraps
  an error sending the request in `URLError` but lets one raised by
  `getresponse()` through raw. The wait now also catches `ConnectionError`.
  After the same recreate the fixed wait saw 19 resets and then reached
  healthy, and the full bounded run passed 99/99.
- **`doc/architecture/scope-and-limits.md`** still listed the storage-metrics
  endpoint as unbuilt, stale since F027. The bullet now says the server half
  is built and names what the client still lacks (`F041`, `F077`).
