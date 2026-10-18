# B194 plan

Prepared 2026-10-18 on `agent1` at `488d77c4` (main). Backend only.

## Open to veto

| # | Default | Why | The other choice |
|---|---------|-----|------------------|
| 1 | Refuse at start: the server does not start with a cap it cannot honour, and says why | The setting is read once at start; a check there tells the operator at once, in the log, before any phone has a picture held. Two `@ConfigurationProperties` classes already refuse a bad value this way (`SyncProperties`, `AccountStorageProperties`) | Start anyway and read without an `Int` count. A `ByteArray` cannot pass 2 GiB, so this needs streaming storage, which ADR-0014 §3 rejected |
| 2 | The highest cap is **500MB** (Spring's binary MB: 524,288,000 bytes) | The highest round value Postgres can both store in one `bytea` (1 GB per value) and hand back in text form (two characters per byte, so under 512 MiB). ADR-0014 §3 keeps blobs in `bytea` and leaves video out; a picture needs far less | `2 GiB - 2 bytes`, the read's own bound: the smallest change, but a cap from about 512 MiB up then starts and fails at the database for a large picture. Or `1GB`, Postgres's field limit, which fails on read-back and on the bind message just under it |
| 3 | A negative cap is refused at start too | Same class of bug: a negative cap below -1 also reaches `readNBytes` with a negative count (a 500 on a chunked upload), and `/server/info` then publishes a number the core cannot parse. One more condition in the same check, the same wording as `AccountStorageProperties` ("may not be negative") | Leave negatives alone as out of the finding's scope |
| 4 | A cap of 0 still starts | It behaves consistently today: every picture is refused as too large, which is what a zero says. Refusing it would be a new rule nobody asked for | Refuse anything under 1 byte |
| 5 | The README states the highest value with its reason (Postgres) and that the server will not start past it; no ADR edit | The ceiling follows from ADR-0014 §3, it does not change it. The README section is where the operator sets the cap | Write the ceiling into ADR-0014 as a consequence |
| 6 | The read's count is computed so it can never wrap silently again (an exact conversion, once, where the cap is read) | Belt and braces, one line; with the start check it cannot fire, but a later raise of the ceiling past `Int` would fail loudly instead of truncating | Keep `.toInt()` and rely on the start check alone |

No signal. The wire field `max_blob_bytes` keeps its name, type and
meaning; only the values a server can publish shrink. No ADR or
principle is crossed. Nothing a person can do changes.

## Analysis

```yaml
where the cap is set:
  keepclone.attachment.max-blob-size (application.yml:111, 10MB);
  Compose passes KEEPCLONE_ATTACHMENT_MAX_BLOB_SIZE
  (docker-compose.yml:58-62)
where it is parsed:
  AttachmentProperties.maxBlobSize: org.springframework.util.unit.DataSize
  (AttachmentProperties.kt:20). DataSize "MB" is 1024*1024. No check
where it is carried:
  AttachmentService.maxBlobBytes: Long (AttachmentService.kt:55)
  ServerInfoController.kt:36 -> ServerInfoDto.maxBlobBytes: Long
  (server/dto/ServerDtos.kt:36) -> wire max_blob_bytes on /server/info
  -> core u64 (keepclone-sync/src/wire.rs:254, limits.rs:85-92)
where it overflows (server side):
  AttachmentService.readCapped (AttachmentService.kt:214-216):
  (maxBlobBytes + 1).toInt() wraps at a cap of 2^31 - 1 and above
what the person sees today, cap >= 2 GiB:
  pictures show as not uploaded, the last sync as failed, and they never
  reach another device. 2 GiB to 4 GiB - 2: a 500 that holds every
  upload of the pass. 4 GiB - 1 and up: a 400 hash_mismatch on every
  picture longer than the wrapped count; each sent again every pass.
  Nothing is stored wrong: the digest check (AttachmentService.kt:101)
  refuses the short read. The description's "Context" works the cases
what the person sees today, cap ~512 MiB to 2 GiB:
  small pictures go up; one past Postgres's limits fails at the insert
  or the download with a 500 (unmapped DataAccessException)
precedent for the check:
  SyncProperties.kt:43-47 and AccountStorageProperties.kt:19-24 refuse
  a bad value in an init block with require(); neither is tested
tests that already hold the read's behaviour (cap 1KB):
  AttachmentApiTest.kt: "a blob exactly at the ceiling is stored" (181),
  "an oversized upload is refused with the error shape..." (148),
  "an upload that lies about its length is refused all the same" (163),
  "server info publishes the configured ceiling in bytes" (190)
```

## Implementation Strategy

Refuse, on `AttachmentProperties`, any cap above the highest value and
any negative cap, the way its two sibling property classes refuse
theirs. The highest value is a named constant beside the property, with
its reason in a KDoc (Postgres's per-value limit and the text read-back).
The message names `keepclone.attachment.max-blob-size` and the highest
value, so an operator reading the log knows what to change.

In `AttachmentService`, compute the read's count once from the bounded
cap with a conversion that cannot wrap silently (veto 6).

Rejected on the way:

```yaml
read without an Int count: a ByteArray caps at about 2 GiB and bytea at
  1 GB; going past either means streaming storage (ADR-0014 §3 said no)
clamp the cap silently to the highest value: the server would publish a
  number the operator did not set, and nothing would tell them
a jakarta.validation constraint: none exists for DataSize, and a custom
  one is more code than require() for one rule
```

## Files to Modify

```yaml
backend/src/main/kotlin/com/keepclone/backend/attachment/AttachmentProperties.kt:
  the highest-value constant with its reason; the start check (veto 1-4)
backend/src/main/kotlin/com/keepclone/backend/attachment/AttachmentService.kt:
  readCapped's count, computed once without a silent wrap (veto 6); the
  KDoc on upload/readCapped if it then says anything untrue
backend/src/main/resources/application.yml:
  the max-blob-size comment (lines 103-111): the highest value
backend/README.md:
  "Bounding one blob": the highest value, why, the server not starting
  past it and where that shows (the container's log)
backend/doc/architecture/api.md:
  the cap sentence near line 222 ("10 MiB unless configured"): the
  highest value
backend/src/test/kotlin/com/keepclone/backend/attachment/:
  a test for the start check; the executor picks the class and the
  mechanism
```

`backend/doc/slices/attachment/attachment.md` and
`doc/architecture/wire-contract.md` describe the cap without a range and
stay true; touch them only if a sentence there turns false.

## Task Checklist

1. Check the assumptions below against the tree.
2. Write the start-check tests; run them red at `488d77c4` (today the
   server starts with any cap).
3. Add the constant and the check to `AttachmentProperties`.
4. Make the read's count unable to wrap silently.
5. Update the comment, the README section and `api.md`.
6. Run the Definition of done.

Claims the tests must prove (the executor picks how):

```yaml
- a cap of 4 GiB stops the server starting, and what the operator
  sees names keepclone.attachment.max-blob-size and the highest value.
  Red at 488d77c4
- a cap one byte over the highest value stops it the same way
- a negative cap stops it the same way
- a cap exactly at the highest value starts the server, and
  /server/info answers it as max_blob_bytes in bytes
- the existing 1KB-cap tests (at the cap stored; one over 413 with or
  without a declared length) pass unchanged
```

"Stops the server starting" means the application context, not only
the constructor: a check that throws but is caught by binding would
pass a constructor-only test.

## Boundaries

```yaml
must not touch:
  server.tomcat.max-swallow-size and its comment (application.yml:21-31),
    and any WebServerFactoryCustomizer: B195 owns how the swallow size
    follows the cap. Its comment may still say 11MB; leave it
  the 413 body and status, and the declared-length refusal
    (AttachmentService.kt:96-98): B234 made blob_too_large a contract
  the README paragraphs on the reverse proxy (B234's text) beyond what
    the new sentence needs to sit beside them
  ServerInfoDto, the max_blob_bytes field's name, type or meaning; any
    file under core/ or mobile/ (no wire change; B236 is the core's)
  the digest check, BlobsRepository, the bytea column, Flyway migrations
  the 10MB default
not in scope:
  JVM heap sizing for large caps (an operator's question, as before)
  mapping IllegalArgumentException or DataAccessException to an answer:
    the start check removes the path that reached them
shared with B195:
  AttachmentProperties.kt (B195 may read the cap from it to size the
  swallow), application.yml, README "Bounding one blob". Whichever
  lands second rebases its doc sentences onto the other's
```

## Definition of done

Product checks (doc/toolbox.md, backend/CLAUDE.md):

```bash
cd backend && ./gradlew test        # needs a Docker daemon
```

Not needed: core, mobile or smoke checks; nothing outside `backend/`
changes. `cairn arch check` only if an import crosses a slice.

Assumptions about the tree at `488d77c4`, to check before the first
edit:

```yaml
- AttachmentProperties.maxBlobSize is read in exactly two places:
  AttachmentService.kt:55 and ServerInfoController.kt:36
- readCapped is the only narrowing of the cap to Int
- AttachmentProperties has no init block or validation today
- no backend test starts the context with a bad property; the start
  check's test is the first of its kind
- Spring Boot reports a constructor's IllegalArgumentException from a
  @ConfigurationProperties class as a bind failure naming the prefix,
  with the message as its reason
```

## Risks

```yaml
the 500MB figure is read from Postgres's documented limits, not
  measured: if a blob near it fails to store or read back through
  pgjdbc, the README claims too much. What would show it: an insert
  and a download of a ~500MB blob against a real Postgres, by hand.
  The executor may run that probe; it does not belong in the suite
the start failure message: Spring may wrap it so the operator sees
  only "Failed to bind properties under 'keepclone.attachment'". The
  test asserts what the operator sees, so a wrapped-away message fails it
an operator with a cap above 500MB in a .env: the server will not start
  after this lands. Nothing has shipped, so no deployment holds one
```
