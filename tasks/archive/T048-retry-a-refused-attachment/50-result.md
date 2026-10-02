# T048 — result

## Commit

On `feat/T048-retry-a-refused-attachment`, base `5bd312a6` (rebased
after review round 1), three commits (committed by the executing agent
at the lead's instruction):

```text
226bb204 feat(backend): publish the largest blob the server stores on /server/info
94d63808 feat(sync): refuse a picture over the server's limit before sealing it
eb6f78e3 doc(sync): say that the blob cap is the server's, read once a session

         Closes T048        (footer of eb6f78e3)
```

## Summary

`GET /server/info` now carries `max_blob_bytes`, the server's
`keepclone.attachment.max-blob-size` in bytes of the sealed blob. The
engine reads it as the first call of the first transfer pass of each
open session — anonymous, without the version header, and around the
status classifier, so no answer to it signs out, calls the app too old,
sets offline or ends the pass — and keeps it in the account's `meta`
table. `describe_picture` refuses a picture over that number less the
envelope, first among its checks, so a picture the server would refuse
is refused on the device before it is sealed. Until a read succeeds, and
for a server naming no number, the cap is 10 MiB. A 413 still marks a
picture `TooLarge` for good; the retry that cleared the mark (which no
command reached) is removed.

```text
SD  a session's first transfer pass

 engine                         server
 transfer_start: free, plan
   limits unread? ── GET /server/info (no token, no version) ─▶
                 ◀─ 200 {service: keepclone, max_blob_bytes}
                                               meta: max_blob_bytes
                 ◀─ anything else, a 200 naming another service or
                    none included ──────────── nothing written, still unread
 next_call: uploads, then downloads (unchanged)
 later passes this session: no read once one succeeded
```

## Changes

```yaml
backend:
  server/ServerInfoController.kt   takes AttachmentProperties, publishes
                                   maxBlobSize.toBytes()
  server/dto/ServerDtos.kt         maxBlobBytes: Long, with its why
  tests                            ApiVersionApiTest: default 10485760;
                                   AttachmentApiTest (1KB): 1024
  tool/smoke_test.py               /server/info names max_blob_bytes
  doc/slices/server/meta.yml, README.md, server/server.md
                                   the server -> attachment edge
  doc/architecture/api.md          endpoint row; the cap is configured
                                   and published, and why
  README.md                        "Bounding one blob"; the endpoint row
docker-compose.yml                 KEEPCLONE_ATTACHMENT_MAX_BLOB_SIZE,
                                   passed only when the shell sets it
core/keepclone-sync:
  src/wire.rs      SERVER_INFO_PATH and SERVICE (one definition each; the
                   facade and enrolment import them),
                   DEFAULT_MAX_BLOB_BYTES, ServerLimits { service,
                   max_blob_bytes }
  src/limits.rs    new: max_blob_bytes() getter, the request, the answer
                   (a 200 naming service keepclone -> meta + read flag;
                   anything else, a proxy's or a portal's JSON included,
                   -> nothing)
  src/engine.rs    limits_read: bool, in memory per engine
  src/transfer.rs  Out::Limits as the first call while unread;
                   retry_refused_blobs removed; the 413 comment
  src/blobs.rs     clear_too_large_marks removed; comments
  tests/support/fake_server.rs  info() publishes the max it enforces;
                   stop_publishing_max_blob_bytes, answer_server_info_with,
                   answer_server_info_with_body, server_info_reads
core/keepclone-core:
  src/account/attachments.rs  describe_picture against the kept number
                   less ENVELOPE_OVERHEAD_BYTES (saturating);
                   retry_refused_attachments removed
  src/image.rs, lib.rs  MAX_BLOB_BYTES and MAX_PLAINTEXT_BYTES gone
  src/api.rs, enrolment.rs  the path and SERVICE from keepclone_sync::wire
  src/application/sync.rs  is_offline's comment names the read
docs:
  doc/architecture/wire-contract.md  the cap is the server's, published;
                   a 413 is never sent again (was: until a sync)
  core/doc/architecture/attachments.md  new trap "The byte cap is the
                   server's, and its read is no attempt" (binds limits.rs,
                   transfer.rs, account/attachments.rs); the retry and
                   "a sync the person asks for ends the wait" go
  core/doc/architecture/application-api.md  where attach's limit comes
                   from; a transfer with nothing to send asks the cap
  core/doc/slices/sync/sync.md  limits.rs
```

Not edited, as the boundaries say: `application/messages.rs`,
`core/bindings/`, `mobile/`, `frontend/`, `doc/adr/`,
`AttachmentService` and the 413 body, `blobs::pending`'s filter,
`Delivery::TooLarge`, `notes_with_pictures_too_large`.

## Tests

```yaml
core cargo test --no-fail-fast:   1440 passed, 0 failed, 53 ignored
                                  (on 5bd312a6; the first baseline, on
                                  4f4693cf, was 1417 / 0 / 53)
core cargo clippy --all-targets -- -D warnings:  clean
core cargo fmt --check:           clean
core cargo build -p keepclone-flutter:  compiles
binding regeneration, then git status --porcelain core/bindings/flutter
  mobile/packages | grep -v '^??' | wc -l:  0
generator's 'randomly pick one' check:     prints nothing
backend ./gradlew test --rerun:   207 run, 0 failed (baseline: the two
                                  new tests failed against main's
                                  controller, 205 passed)
cairn arch check:                 no errors; the 10 "unused via" notices
                                  are all core slices, none this change's
grep retry_refused / clear_too_large_marks in core:  0 (baseline 10)
grep MAX_PLAINTEXT_BYTES in core:  0 (baseline 8)
grep max_blob_bytes in wire-contract.md + api.md:  4 (baseline 0)
git diff --name-only 5bd312a6 -- mobile frontend doc/adr messages.rs: 0
```

The touched test files (sync `attachments`; core `attachments`,
`enrolment`, `application_transfer`, `application_sync`, `session`)
ran 20 times on the rebased tip (the pictures' addresses are random):
all green every time.

Mutations checked by hand after review round 1:

```yaml
read on every pass:  the three held-call tests fail —
  a_keystroke_is_answered_while_an_upload_is_out,
  ..._while_a_download_is_out and ..._while_the_storage_read_after_a_
  507_is_out — each asserting the held request (PUT /attachment/blobs/…,
  GET /attachment/blobs/…, GET /account/storage); 8 more in
  application_transfer.rs fail with them
any 200 JSON taken as the server's (the service check removed):
  a_200_that_is_not_the_servers_answer_keeps_the_number_said_before
  fails on {"service": "portal", "max_blob_bytes": 10}; its {} case is
  refused by the required field as well
read after the uploads:  a_keystroke_is_answered_while_the_cap_read_is_
  out asserts the read went out before the upload
```

```yaml
keepclone-sync tests/attachments.rs:
  a_transfer_pass_reads_the_servers_cap_before_its_first_upload
  an_open_session_reads_the_servers_cap_once
  before_the_server_has_said_a_cap_the_default_holds
  a_server_that_names_no_cap_is_read_as_the_default   (also: a number
    said before is replaced by the default)
  a_cap_read_the_server_fails_keeps_the_number_and_the_pass_uploads
    (503; asked again next pass; not again once answered)
  an_unreachable_cap_read_keeps_the_number_said_before (restart on file)
  a_401_or_a_426_on_the_cap_read_signs_nothing_out_and_stops_nothing
  the_cap_read_carries_no_token (no headers, Carries::Nothing)
  a_200_that_is_not_the_servers_answer_keeps_the_number_said_before
    ({} and a body naming another service: 4096 kept, asked again)
  a_picture_refused_too_large_is_never_sent_again  (was ..._waits_for_a_
    sync_the_user_asks_for; the retry tail is gone, 3 passes, 1 PUT)
keepclone-core tests/attachments.rs:
  before_the_server_has_said_a_cap_a_picture_is_held_to_the_default
  a_picture_over_the_servers_cap_is_refused_on_the_device_before_sealing
    (4096 on the fake, 5008-byte picture: refused with 4096 - 117,
     no entry, no owed row, no blob call)
  a_picture_under_the_servers_cap_is_attached
  a_server_that_names_no_cap_is_read_as_the_default
  the_servers_cap_holds_after_a_reopen_with_no_server_answering
  a_picture_the_server_refused_after_lowering_its_cap_stays_too_large
  (a_cleared_too_large_mark_reads_owed_on_the_next_answer removed)
keepclone-core tests/enrolment.rs:
  a_move_to_another_account_forgets_the_first_servers_blob_ceiling
keepclone-core tests/application_transfer.rs:
  a_keystroke_is_answered_while_the_cap_read_is_out (holds the read,
    asserts it went before the upload)
  held_against_unheld asserts which request the held call sent
  the tests that hold "the first call" now arrange a shell that has read
  the cap, so the call they hold is still the upload / download /
  storage read they are about (40-log.md)
keepclone-core tests/application_sync.rs, session.rs: one transfer
  first; answer every call, not one (40-log.md)
```

## Device walk — owed to the next device batch

Not run: the emulator was in use elsewhere and a release APK build
contends for the shared cargo target. From the branch's worktree root:

```sh
# 1. a stack of the branch's own, capped at 500 KB (512000 bytes)
KEEPCLONE_ATTACHMENT_MAX_BLOB_SIZE=500KB WEB_PORT=9148 BACKEND_PORT=8148 \
  docker compose -p keepclone-t048 up --build -d
curl -s http://localhost:8148/server/info     # "max_blob_bytes":512000

# 2. a release APK carrying this branch's core
cd core && ANDROID_NDK_HOME=$ANDROID_HOME/ndk/28.2.13676358 \
  cargo ndk -t arm64-v8a -t x86_64 \
    -o ../mobile/android/app/src/main/jniLibs \
    build --release -p keepclone-flutter
cd mobile && fvm flutter build apk --release \
  --target-platform android-arm64,android-x64
adb install -r build/app/outputs/flutter-apk/app-release.apk
# join the account at http://10.0.2.2:8148 on the emulator
```

```yaml
walk:
  1: open the app, wait five seconds (one transfer pass), pick a
     camera-sized picture (over 500 KB after the picker's 2560 px / q88):
     the notice says it is too large to attach, and no tile appears
  2: pick a small screenshot (under 500 KB): it attaches and goes up
  3: the 413 that remains (also the walk F135 could not do):
     - bring the stack up at 10MB instead:
         KEEPCLONE_ATTACHMENT_MAX_BLOB_SIZE=10MB WEB_PORT=9148 \
           BACKEND_PORT=8148 docker compose -p keepclone-t048 up -d
     - force-stop and open the app, wait five seconds (it reads 10 MB)
     - make the server unreachable:
         docker compose -p keepclone-t048 stop backend
     - attach a picture over 500 KB (accepted: the kept number is 10 MB)
     - bring the backend back at 500KB (same session, no second read):
         KEEPCLONE_ATTACHMENT_MAX_BLOB_SIZE=500KB WEB_PORT=9148 \
           BACKEND_PORT=8148 docker compose -p keepclone-t048 up -d
     - wait for a transfer: the tile reads too large, the sync screen
       names the note, and both stay so after the next pass
  after: docker compose -p keepclone-t048 down -v
```

Stopping the backend stands in for the plan's "go offline": what the
step needs is an attach while the session holds the old number and
cannot learn the new one.

Step 3: dropped by the maintainer on 2026-10-03: never run on a device;
not tracked further.

## Documentation

Updated: the wire contract, the backend API page, the backend README,
the server slice's page, registry and edge table, the core attachments
page (new trap; retry, the too-large row, the wait paragraph), the
application API page, the sync slice page. Left alone: ADR-0014 and
ADR-0029 (V2: neither states a number as its decision; new
`/server/info` fields are additive), `messages.rs`'s doc comment on
`PictureTooLarge` ("Over the byte cap", still true), `doc/encryption.md`
and `doc/toolbox.md`'s "10 MiB" mentions (the default, as illustration).

## Follow-up and findings

- **Nothing ends a stalled download's wait but the clock** now that the
  retry is gone; `U022` already asks whether Sync now should. Not
  filed again.
- **A raised cap outgrows the download bound.** `RequestBounds::picture`
  (2 min) is sized for 10 MiB; an upload's bound grows with its bytes
  but a download's does not, so a server configured above 10 MiB can
  serve a picture a slow link never finishes fetching. Adjacent to
  `B166`; worth a line there or a task of its own.
- **`core/doc/slices/sync/sync.md`'s file list omits `transfer.rs` and
  `blobs.rs`** (it now lists `limits.rs`); the list has drifted from
  the crate.
- **From review round 1:** `AttachmentService.readCapped` computes
  `(maxBlobBytes + 1).toInt()`, which overflows for a configured
  `max-blob-size` of 2 GiB or more; and `server.tomcat.max-swallow-size`
  is fixed at 11MB, so a cap raised past it turns the 413 into a reset.
  `backend/README.md`'s "Bounding one blob" names the proxy but not
  this. Both are reachable now the number is an operator's lever.
- **Rebase note:** B179, B165 and B166 edit `transfer.rs`.
