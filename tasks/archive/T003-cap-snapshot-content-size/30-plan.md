# Analysis

Position 6 of 34 in the v1 execution order.

Backend batch while the context is loaded: one annotation, one test, and it
closes the asymmetry against the already-capped key-material blob.

`SnapshotDto.contentJson` carries only `@field:NotBlank`
(`sync/dto/SyncDtos.kt:49`), while `StoreKeyMaterialRequest.materialJson`
carries `@field:Size(max = KEY_MATERIAL_MAX_LENGTH)` with a KDoc that argues
the number (`auth/dto/AuthDtos.kt:60-87`). The snapshot blob is the one that
is written once per version, with unbounded versions per record, so it is the
wrong one to leave open.

The mechanics are already in place:

- `PushRequest.snapshots` is `@field:Valid`, so element-level constraints
  cascade to every `SnapshotDto` in the list.
- `ApiExceptionHandler.handleValidation` maps
  `MethodArgumentNotValidException` to `400` with
  `{"error": "snapshots[0].contentJson: <message>"}`, which is the clear 400
  the task asks for. Nothing new is needed there.
- `snapshots.content_json` is Postgres `text`, so the database imposes no
  competing ceiling.

## Choosing the number

The prompt proposes 1 MiB. Checked against what a legitimate record actually
weighs:

- ADR-0011 puts a note at Keep's ~20k character limit at **~43 KB** of
  document JSON, and a typical note at ~1.5 KB.
- That plaintext then goes through the `aead-1` envelope
  (`doc/encryption.md`): AEAD tag plus base64url of the ciphertext, so ~4/3
  expansion — call it **~60 KB** on the wire for the largest legitimate note.
- The account-scoped records are the other growth axis. The labels record
  holds the whole label set as one map; even a thousand labels is ~100 KB
  before the envelope. Settings and devices are smaller still.
- Attachments are the thing that would blow past any such ceiling, and they
  are deliberately not inlined (ADR-0014).

**1 MiB (1,048,576) it is** — roughly 17× the largest legitimate note and
still an order of magnitude clear of an implausibly large label set, so it
refuses nothing a client would send and refuses using the log as free
storage.

One caveat worth recording in the KDoc: `@Size` counts UTF-16 code units, not
bytes. The envelope is JSON wrapping base64url, so it is ASCII and the two
coincide. That is a property of the envelope, not of the annotation.

# Implementation Strategy

Mirror `AuthDtos.kt` exactly — a private `const` next to the DTO, KDoc that
argues the number rather than stating it, and `@field:Size(max = …)`. No
`@ConfigurationProperties`: an annotation argument must be a compile-time
constant, and the existing cap sets the precedent.

The ceiling is a property of the change-log row (i.e. a snapshot), so
ADR-0012 is where the decision goes, with the operational statement in
`backend/doc/architecture.md`. No other ADR's reasoning moves: ADR-0011
supplies the size argument and is unchanged by it, and ADR-0014 (attachments
stay out of line) is the reason the ceiling can be this low — both are
referenced, neither is edited.

# Files to Modify

- `backend/src/main/kotlin/com/keepclone/backend/sync/dto/SyncDtos.kt` —
  the constant, its KDoc, the annotation.
- `backend/src/test/kotlin/com/keepclone/backend/sync/SyncApiTest.kt` —
  just-under accepted, just-over refused with 400.
- `backend/tool/smoke_test.py` — the same refusal over real HTTP, per the
  backend rule that every new guarantee gets a smoke check.
- `backend/doc/architecture.md` — the ceiling, under the load-bearing
  details.
- `doc/adr/0012-blind-append-only-log.md` — the decision and its argument,
  plus a Revisions entry.

# Task Checklist

- [ ] Add `SNAPSHOT_CONTENT_MAX_LENGTH = 1_048_576` and
      `@field:Size(max = …)` on `SnapshotDto.contentJson`, with KDoc arguing
      the number the way `KEY_MATERIAL_MAX_LENGTH` does.
- [ ] Test that a snapshot at the ceiling is stored and comes back byte for
      byte, and that one character over is refused with 400.
- [ ] Add the oversized-push check to `tool/smoke_test.py`.
- [ ] Document the ceiling in `backend/doc/architecture.md`.
- [ ] Record the decision in ADR-0012 with its argument and a Revisions
      entry.
- [ ] Run `./gradlew test`.

# Risks

- **The just-under test moves a 1 MiB body.** Through MockMvc that is
  in-process and cheap, but it is the largest payload in the suite; if it
  proves slow, assert the refusal only and drop the round-trip assertion.
- **A per-snapshot cap does not bound a request.** A push may carry any
  number of snapshots, so the total body stays unbounded. That is F035's
  scope (quotas and abuse protection), which names T003 as the per-record
  half; recorded as follow-up rather than widened into here.
- **A client that manages to build an oversized record now gets a hard 400
  on every retry.** Nothing in the app can currently produce one — the
  editor is bounded well below this — but the outbox has no poison-message
  handling, so it would retry forever. Follow-up, not this task.
