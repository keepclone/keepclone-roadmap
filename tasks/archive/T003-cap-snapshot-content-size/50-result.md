# Commit

```text
feat(sync): cap a snapshot at one mebibyte

The log takes a row per version and caps versions at nothing, so
content_json was the blob that decided whether an account could use a
blind server as free storage -- while the wrapped keyring, the write
that is naturally bounded, already carried a 16 KiB ceiling.

The number is derived rather than picked: ~43 KB for a note at Keep's
~20k character limit (ADR-0011), plus base64url's ~4/3 expansion in the
aead-1 envelope, puts the largest legitimate note near 60 KB. Attachments
are what would break that estimate, and ADR-0014 keeps them out of line.

An oversized push is refused with a 400 naming the field. Nothing is
truncated: a server that cannot read an envelope cannot shorten one.
```

# Summary

`SnapshotDto.contentJson` carried only `@NotBlank`, while
`StoreKeyMaterialRequest.materialJson` had carried a size cap and a KDoc
arguing it since it was written. That asymmetry was backwards — the capped
blob is the one written once per account, the uncapped one is written once per
version with no limit on versions.

It now carries `@field:Size(max = 1_048_576)`. The refusal path needed no new
code: `PushRequest.snapshots` is already `@field:Valid`, so the constraint
cascades to every element, and `ApiExceptionHandler.handleValidation` already
maps the failure to a 400 whose body names the offending field.

# Changes

- **`backend/.../sync/dto/SyncDtos.kt`** — `SNAPSHOT_CONTENT_MAX_LENGTH =
  1_048_576` with KDoc carrying the derivation, and `@field:Size` on
  `contentJson`. Shaped to match `KEY_MATERIAL_MAX_LENGTH` in `AuthDtos.kt`:
  a private `const` beside the DTO, because an annotation argument has to be
  a compile-time constant and cannot come from `@ConfigurationProperties`.
  The KDoc also records that `@Size` counts UTF-16 code units, and that chars
  equal bytes here only because the envelope is JSON wrapping base64url.
- **`backend/.../sync/SyncApiTest.kt`** — two tests, below.
- **`backend/tool/smoke_test.py`** — the refusal over real HTTP, per the
  backend rule that a new guarantee gets a smoke check. Only the over-the-
  ceiling case, so the suite does not push a megabyte across the wire twice.

# Tests

`./gradlew test` — **75 tests, 0 failures, 0 skipped**. Both new tests
verified present in `build/test-results/`, not silently filtered out.

- `a snapshot at the size ceiling is stored whole` — pushes exactly
  1,048,576 characters, then pulls it back from the sibling device and
  asserts byte-for-byte equality. The round trip is the point: the cap must
  refuse, never truncate, since a shortened envelope would decrypt to
  nothing.
- `a snapshot one character over the ceiling is refused` — asserts 400, that
  the error names `contentJson` (so a client can tell this apart from a
  malformed record id, which fails the same way), and that nothing reached
  the log.

Both use `"x".repeat(n)`: plain ASCII, so no JSON escaping distorts the
length when the assertion is about exactly one character either side.

`tool/smoke_test.py` compiles; it was not executed, as it needs a live
server.

# Documentation

- **`doc/adr/0012-blind-append-only-log.md`** — new section
  *A ceiling on `content_json`* with the full derivation, plus two explicit
  boundaries: it is a size check and not a format check, and it bounds a
  record and not an account. Revisions entry added.
- **`backend/doc/architecture.md`** — both opaque blobs' ceilings stated
  together under *The API*, beside the other `push` and purge rails, pointing
  at ADR-0012 for the arithmetic. Deliberately not filed under "Four details
  that are load-bearing": those four are internals of how the log works, this
  is a rule at the request edge.

No other ADR moved. ADR-0011 supplies the size argument and is unchanged by
it; ADR-0014 (attachments stay out of line) is the reason the ceiling can be
this low. Both are referenced, neither is edited. `doc/adr/README.md` needs no
change — ADR-0012 keeps its title and its Accepted status.

# Follow-up

- **A per-snapshot cap does not bound a request or an account.** A push may
  carry any number of snapshots, and an account any number of records. That
  is **F035** (quotas and abuse protection), which already names T003 as the
  per-record half. Stated as a boundary in ADR-0012 rather than left implied.
- **An oversized record would now be a poison message.** `push` has a
  permanent rejection for the first time, and the client has no path for
  one: `SyncEngine._pushQueued` sends the whole queue in one request and
  throws before `forgetDelivered`, so one refused record wedges the entire
  outbox, and `SyncScheduler._classify` reports it as a defect rather than
  setting it aside. Nothing in the app can build a record that large today,
  so it is latent. **Recorded in F040** as the give-up-rule open question,
  since a background job is what turns a visible stall into an unattended
  retry loop; ADR-0024 is the inbound decision it should mirror.
