# T048 — plan

Prepared 2026-09-27 from `eb105d44`. Three design points were open on
the draft; none needed the maintainer once the sources were read, and
each default is in "Open to veto" below. Nothing is held.

## Analysis

```yaml
server:
  AttachmentProperties.maxBlobSize (attachment slice) is the one number;
  AttachmentService refuses over it with 413 blob_too_large, by
  Content-Length first and by a read one byte past it.
  ServerInfoController (server slice) assembles /server/info from what
  each slice publishes; today it reaches account.RegistrationPolicy
  only (backend/doc/slices/server/meta.yml). /server/info is anonymous
  and exempt from the API floor (ADR-0029, versioning.md).
core, today:
  image.rs            MAX_BLOB_BYTES (10 MiB), ENVELOPE_OVERHEAD_BYTES,
                      MAX_PLAINTEXT_BYTES; re-exported from lib.rs
  account/attachments.rs describe_picture: the size check first, then
                      the sniff, the dimensions, the pixels
  /server/info        read by Command::ServerInfo (session.rs,
                      enrolment.rs server_info_over) before enrolment,
                      into api.rs ServerInfo; never by an open account
  meta table          key/value rows of this database: device_id,
                      server_base_url, peer_id, watching_since. A move
                      to another account drops every table, meta
                      included (Storage::clear_account_data)
  transfer.rs         transfer_start: the free, the plan, next_call;
                      TransferPlan.out is Upload | StorageRead |
                      Download; application/transfer.rs parks whatever
                      Request comes back and classes it by Carries only
  retry               Account::retry_refused_attachments ->
                      SyncEngine::retry_refused_blobs (ends every
                      download wait, clears every too_large mark via
                      blobs::clear_too_large_marks). No Command reaches
                      it; its only callers are
                      keepclone-sync/tests/attachments.rs
                      (a_picture_refused_too_large_waits_for_a_sync_the_
                      user_asks_for) and keepclone-core/tests/
                      attachments.rs (a_cleared_too_large_mark_reads_
                      owed_on_the_next_answer)
fake server:
  keepclone-sync/tests/support/fake_server.rs, shared by keepclone-core's
  tests: max_blob_bytes (default 10 MiB) enforced on PUT, set by
  set_max_blob_bytes; info() answers four fields and no size
shell:
  attach_pictures.dart maps PictureTooLarge to "That picture is too
  large to attach." with no number. Nothing there changes.
docs stating the fixed number:
  doc/architecture/wire-contract.md:193 "One blob is capped at 10 MiB"
  core/doc/architecture/attachments.md "Bytes are not pixels" trap
  ("MAX_BLOB_BYTES is 10 MiB"), the facade surface
  (retry_refused_attachments) and the 413 row ("retry_refused_
  attachments clears the mark"), and "A sync the person asks for ends
  the wait" under the stalled-download trap
ADRs:
  ADR-0014 names "the per-blob cap" and never a number as its decision
  (10 MiB appears only in r15 and an alternative, as illustration), so
  a configured cap contradicts nothing. ADR-0029 "To change": new
  fields on /server/info cost nothing; a server naming neither version
  is read as version 1, the precedent for a server naming no size.
```

## Implementation strategy

```text
SD  where the number goes

 operator        server                     core (engine)          core (account)
 max-blob-size ─▶ AttachmentProperties
                  │
                  ▼
                 GET /server/info ◀──────── first call of the first
                  { …, max_blob_bytes }     transfer pass after Open
                                  ─────────▶ meta: max_blob_bytes
                                             (kept across restarts;
                                              read this session: yes)
                                                          │
 shell: AttachPicture(bytes) ─────────────────────────────┼──▶ describe_picture
                                                          └──   bytes > kept - envelope
                                                                -> PictureTooLarge
                                                                   { size, kept - envelope }
 later, only if the operator lowered it after the seal:
                 PUT blob ── 413 ─────────▶ too_large mark, for good (unchanged)
```

```yaml
backend:
  ServerInfoResponse gains maxBlobBytes: Long (max_blob_bytes on the
  wire through the SNAKE_CASE strategy); ServerInfoController takes
  AttachmentProperties and publishes maxBlobSize.toBytes(). The server
  slice gains the edge server -> attachment via AttachmentProperties
  (meta.yml, slices README's edge table and port table).
  docker-compose.yml passes KEEPCLONE_ATTACHMENT_MAX_BLOB_SIZE on the
  way KEEPCLONE_ACCOUNT_STORAGE_DEFAULT_BYTES is passed (only when the
  shell sets it), and backend/README.md says how to bound a blob, beside
  "Bounding what an account stores" -- the lever the device check needs.
core, keepclone-sync (the engine owns the storage and the pass):
  - the path constant moves to wire.rs (one definition; api.rs imports
    it) with the default 10 MiB beside it
  - a new first call in transfer_start, while this engine has not read
    the number yet: GET /server/info, anonymous, Carries::Nothing; its
    answer, read for max_blob_bytes alone, is written to meta in its
    own transaction and marks the number read for this engine. An
    answer that is not a usable 200 writes nothing and leaves it unread,
    and the pass goes on to its uploads and downloads with no status
    of its own; a server that names no field is read as the default
  - a typed getter answers the kept number, or the default when none
  - retry_refused_blobs and blobs::clear_too_large_marks are removed
core, keepclone-core:
  - describe_picture compares against the kept number less
    ENVELOPE_OVERHEAD_BYTES (saturating) and carries that as
    limit_bytes; MAX_PLAINTEXT_BYTES goes, MAX_BLOB_BYTES becomes the
    default's name or is replaced by the engine's (one name for the
    concept: max_blob_bytes)
  - Account::retry_refused_attachments is removed
  - messages.rs is not edited: no variant, field or doc comment of the
    vocabulary moves, so the binding does not regenerate
fake server:
  info() answers max_blob_bytes from the one number set_max_blob_bytes
  already sets, so the fake publishes what it enforces, as the real one
  does. A test that needs a 413 lowers it after the read.
```

Rejected on the way:

```yaml
read at enrolment only:     an operator who raises the limit is never
                            learnt; the phone refuses pictures the server
                            would take until the device joins again
read on every transfer:     one more request every five seconds for a
                            number that changes by hand, if ever
carry it on /account/storage: that answer is read only while the account
                            is full (push.rs, transfer.rs)
carry it on the 413 body:   learnt only after a picture was already
                            refused; kept out (V4)
keep it in memory only:     a restart offline would refuse against 10 MiB
                            until the first pass
add it to ServerDescription or api.rs ServerInfo: the shell has no use
                            for it, and it would be a bindings change
```

## Files to modify

```yaml
backend/src/main/kotlin/com/keepclone/backend/server/:
  ServerInfoController.kt      publish the number
  dto/ServerDtos.kt            maxBlobBytes, with its why
backend/src/test/kotlin/com/keepclone/backend/:
  server/ApiVersionApiTest.kt or a server-info test beside it: the
  default; attachment/AttachmentApiTest.kt (already at 1KB) or its own
  @SpringBootTest: the configured value
backend/doc/slices/server/meta.yml, server/server.md, slices/README.md
backend/doc/architecture/api.md  the /server/info row
backend/README.md, docker-compose.yml  the operator's lever
core/crates/keepclone-sync/src/: wire.rs, transfer.rs, blobs.rs, engine.rs
  (the getter, if it lives there)
core/crates/keepclone-sync/tests/: attachments.rs (the refused-too-large
  test loses its retry tail), support/fake_server.rs (info)
core/crates/keepclone-core/src/: image.rs, lib.rs, api.rs, enrolment.rs
  (the moved path), account/attachments.rs
core/crates/keepclone-core/tests/: attachments.rs (the new refusal; the
  cleared-mark test goes), application_transfer.rs and application_sync.rs
  where a test answers calls by hand
core/doc/architecture/attachments.md, application-api.md
doc/architecture/wire-contract.md  the cap is the server's, published
```

## Task checklist

1. Baseline: the gates below on `main`, and the four `grep` lines'
   counts, before the first edit.
2. Backend: the field, the edge, the tests (default and configured);
   `cairn arch check` clean.
3. Engine: the path and default in `wire.rs`; the read as the first
   call of a transfer pass while unread; the kept number and its
   getter; the fake answers it.
4. Account: `describe_picture` against the kept number; the constants.
5. Remove the retry: the engine function, `clear_too_large_marks`, the
   account method; trim or drop their two tests.
6. Tests that must hold (claims, not recipes):
   - after one transfer pass against a fake at a maximum below 10 MiB,
     a picture between the two numbers is refused with that limit, no
     blob row exists and no PUT went out
   - the number survives closing and reopening the account with no
     server answering
   - before any read, and against a server that names none, the limit
     is 10 MiB less the envelope
   - a read that is unreachable or answers 5xx leaves the number as it
     was, the pass still makes its uploads, and the next pass asks
     again; one that succeeded is not asked again by that session
   - a picture sealed under the old number and refused 413 after the
     server lowered it is `TooLarge` and stays so across passes
   - a move to another account forgets the number
7. Docs: every page in "Files to modify", in the same pass; the
   attachments.md sentence that says a sync the person asks for ends a
   download wait goes with the code that did.
8. Gates; the device walk.

## Boundaries

- **The 413 path does not change**: `Delivery::TooLarge`, the
  `too_large` column, `blobs::pending`'s filter and the status's
  `notes_with_pictures_too_large` stay as they are. A refusal stays
  permanent.
- **No retry, no Command, no *Sync now* change**, no Retry on `F135`'s
  rows.
- **No message change**: `application/messages.rs`, `core/bindings/`
  and `mobile/packages/keepclone_core/` are not edited, doc comments
  included (frb copies them into the generated Dart).
- **No shell change**: nothing under `mobile/lib`. The sentence stays
  "too large to attach." (V5).
- **The read moves no status**: it is not an attempt the status reads,
  sets no offline, and a 401 or 426 there cannot sign the device out or
  stop it — it goes without the bearer, to an endpoint exempt from the
  floor.
- **`AttachmentService` and the 413 body do not change** (V4); the
  server still reads no byte of a blob (ADR-0001).
- **Pending pictures are not re-judged** against a newly lowered
  number; the server's 413 stays the only thing that marks one (V6).
- **No ADR edit**; `frontend/` is read-only.
- The order of `describe_picture`'s checks stays: size first.

## Definition of done

```sh
cd backend && ./gradlew test                                # green
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings        # clean
cd core && cargo test                                       # green
cd core && cargo build -p keepclone-flutter                 # compiles
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate \
  && git -C ../../.. status --porcelain core/bindings/flutter \
       mobile/packages | grep -v '^??' | wc -l              # 0
cairn arch check                                            # clean
grep -rn -e retry_refused -e clear_too_large_marks core | wc -l   # 0
grep -rn MAX_PLAINTEXT_BYTES core | wc -l                   # 0
grep -rn max_blob_bytes doc/architecture/wire-contract.md \
  backend/doc/architecture/api.md | wc -l                   # 2 or more
git diff --name-only main -- mobile frontend doc/adr \
  core/crates/keepclone-core/src/application/messages.rs | wc -l  # 0
```

**Device walk** (by hand; results in `50-result.md`). A stack of the
branch's own (`doc/toolbox.md`, "A stack that is nobody else's") with
`KEEPCLONE_ATTACHMENT_MAX_BLOB_SIZE=500KB`, and a release APK built from
the branch (the core changed, so the `.so` is rebuilt with `cargo ndk`).
On the emulator, joined to that stack:

1. Open the app, wait five seconds, pick a camera-sized picture: the
   notice says it is too large to attach, and no tile appears.
2. Pick a small screenshot: it attaches and goes up.
3. The 413 that remains, which is also the walk `F135` could not do:
   bring the stack up at `10MB`, open the app and wait five seconds,
   go offline, attach a picture over 500 KB, bring the stack back at
   `500KB`, go online: the picture reads too large on its tile and the
   sync screen names its note, and it stays so on the next pass.

## Open to veto

Defaults taken in preparation. Each is the obvious one from the
person's side; a veto changes the named step only.

| # | default taken | the other ways | why this one |
| - | --- | --- | --- |
| V1 | The core reads `/server/info` once per open session, as the first call of the first transfer pass, and keeps the number in the account's `meta` table; 10 MiB until the first read | at enrolment only; every pass; on `/account/storage`; in memory only (see "Rejected on the way") | A raised limit reaches the phone on its next launch and a lowered one too, for one small anonymous request per launch; an offline restart still refuses against the last number the server said |
| V2 | No ADR revision | a dated ADR-0014 revision saying the cap is the server's | ADR-0014 never states a number as its decision, and ADR-0029 names new `/server/info` fields as additive; the number lives in `wire-contract.md` and `attachments.md` |
| V3 | Remove `retry_refused_attachments`, `retry_refused_blobs` and `clear_too_large_marks` whole, with the retry tails of their two tests | keep the engine function's other half (it also ends every download wait) under a name that says so | Nothing reaches either half and no test covers the wait half; keeping it would keep a doc line saying a sync the person asks for ends a wait, which is not true today (filed as a finding) |
| V4 | The 413 body stays `{"error": "blob_too_large"}` | it names `max_blob_bytes` too, and the core keeps the number from it | It teaches the number only after a picture was already refused; the next launch's read does the same without a second source |
| V5 | The shell's sentence stays "That picture is too large to attach.", with no number | name the limit in MB | Keep's refusal names no number either; `limit_bytes` is on the `Failure` for a shell that wants it later, and a shell change would widen this task to `mobile/` |
| V6 | Pending pictures are not re-judged when a lower number arrives; the server's 413 marks them | mark them `TooLarge` locally without the upload | The server is the authority on its own limit; a local mark would be a second rule that can disagree with it, and it saves one refused upload per picture in a rare case |
| V7 | The server's number is taken as it comes, both ways: no core ceiling above it, and a number below the envelope refuses every picture | clamp it to a core-side range | The maintainer's rule is "the server's limit"; the pixel cap already bounds what a device decodes |
| V8 | `server -> attachment` via `AttachmentProperties` itself | a new published policy class in `attachment/` | The properties class is already a bean and the one place the number is; a class wrapping one getter adds a name and no rule |
| V9 | The compose file and `backend/README.md` gain the operator's lever | leave them; a device check edits a local copy | It is the setting the server now publishes, and the device walk needs it |

## Risks

- **Tests that answer transfer calls by hand** (`application_transfer.rs`,
  parts of `application_sync.rs` and the engine's `attachments.rs`) meet
  a first call they did not expect. What shows it: a test answering the
  read as if it were an upload. Tests driving `transfer_pass()` to its
  end are unaffected.
- **Tests that set a small maximum and attach after a transfer pass**
  now see a refusal at the attach instead of a 413. Each such test is
  about the 413, and lowers the number after the read.
- **B179, B165, B166** (backlog) edit `transfer.rs`; whichever lands
  second rebases.
- **The phone's picker** keeps most pictures under any sensible limit,
  so the change is invisible without a lowered server number; the
  device walk above is the only place it shows on a phone.
