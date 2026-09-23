# T048 — plan (draft, re-scoped 2026-09-23)

The plan below replaces the retry plan prepared at e9f2ba1. It is a
draft: the three decisions under "Open" change what the executor
builds, so the task is back in the backlog until they are answered.

## Analysis

- The server's limit is one property (`AttachmentProperties.maxBlobSize`)
  and one check (`AttachmentService`, 413). `/server/info` is assembled
  in `ServerInfoController` from what each slice publishes; the
  attachment slice would publish its maximum there.
- The core reads `/server/info` only while connecting a device
  (`enrolment.rs:548-562`, `session.rs:253`). After that it never asks
  again, so a number read at enrolment goes stale if the administrator
  changes it.
- The core's check is one comparison in `describe_picture`
  (`account/attachments.rs:286-291`) against a constant. It becomes a
  comparison against a number the account keeps.
- `retry_refused_attachments` and `retry_refused_blobs` have no caller
  but two crate tests, and the maintainer's rule gives them none.

## Open (put to the maintainer before this is ready)

| # | question | default proposed | other ways |
| - | --- | --- | --- |
| O1 | when the core reads the number after enrolment, and where it keeps it | read `/server/info` once per Open (with the first pass), keep the number in the account's meta table; use 10 MiB until the first read | read it at enrolment only (stale if the server changes); read it on every pass (one more request each time); carry it on an authenticated answer the core already reads |
| O2 | ADR-0014 states the 10 MiB cap | a dated revision: the cap is the server's number, published in `/server/info`; 10 MiB is the default and the value used before the first read | leave the ADR and document it in `attachments.md` only |
| O3 | the unused retry code | remove `retry_refused_attachments`, `retry_refused_blobs` and `clear_too_large_marks` with their two tests: no caller is planned | keep them for a later admin tool |

## Implementation strategy (under the defaults)

```yaml
backend:  ServerInfoResponse gains maxBlobBytes (snake_case on the
          wire: max_blob_bytes); ServerInfoController reads it from
          AttachmentProperties
core api: ServerInfo gains max_blob_bytes (serde default for a server
          that sends none: 10 MiB)
core:     the account keeps the number (meta); Open's first pass reads
          /server/info and stores it; describe_picture compares against
          it less ENVELOPE_OVERHEAD_BYTES; PictureTooLarge carries it
retry:    removed (O3)
shell:    nothing new: F116 already maps PictureTooLarge to a sentence
          from its two numbers
```

## Files (expected)

```yaml
backend/src/main/kotlin/com/keepclone/backend/server/: ServerInfoController.kt,
  dto/ServerDtos.kt; a test beside AuthApiTest's server-info checks
core/crates/keepclone-core/src/: api.rs, image.rs, account/attachments.rs,
  the pass or Open path that reads /server/info, the meta storage
core/crates/keepclone-sync/src/: transfer.rs, blobs.rs (O3 only)
core/crates/keepclone-core/tests/: attachments.rs, a server-info test
core/doc/architecture/: attachments.md, application-api.md
doc/architecture/: wire-contract.md or versioning.md (the /server/info body)
doc/adr/0014-*.md (O2)
generated: frb_generated.rs, mobile/packages/keepclone_core/lib/src/rust
```

## Boundaries

- The 413 path, `Delivery::TooLarge` and `blobs::pending`'s filter do
  not change: a refusal stays permanent.
- No retry command, no *Sync now* change, no Retry on `F135`'s rows.
- `frontend/` is read-only.

## Definition of done

```sh
cd backend && ./gradlew test
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
grep -rn "retry_refused" core/crates | wc -l     # 0 under O3's default
```

## Risks

- `F116` (ready) words the too-large refusal from `PictureTooLarge`'s
  numbers; a changed number reaches it with no shell edit.
- `B092` (ready) edits `transfer.rs`; under O3 this task does too, and
  whichever lands second rebases.
