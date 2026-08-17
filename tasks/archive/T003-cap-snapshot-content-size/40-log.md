# Execution Log

## 2026-08-06 — agent — context read, plan refined, status → in-progress

Read `00-meta.yml`, `10-description.md`, `20-prompt.md`, the root and backend
`CLAUDE.md`, `schema.yml`, `instructions.md`, and the code the task names:
`sync/dto/SyncDtos.kt`, `auth/dto/AuthDtos.kt`,
`config/ApiExceptionHandler.kt`, `V1__init.sql`, `SyncApiTest.kt`,
`KeyMaterialApiTest.kt`, `tool/smoke_test.py`. Also ADR-0011, ADR-0012,
`doc/encryption.md` (the record envelope) and both architecture docs.

`depends_on` is empty, so nothing gates this.

Four things the plan did not previously say, all confirmed against the code:

- `PushRequest.snapshots` is already `@field:Valid`, so an element-level
  `@Size` cascades. No controller or service change is needed.
- `ApiExceptionHandler.handleValidation` already turns a
  `MethodArgumentNotValidException` into a 400 carrying
  `"<field>: <message>"`. The "clear 400" the acceptance criteria ask for
  falls out of the annotation; nothing to add there.
- `snapshots.content_json` is Postgres `text`, so no competing DB ceiling.
- `@Size` counts UTF-16 code units. The `aead-1` envelope is JSON wrapping
  base64url, so it is ASCII and chars equal bytes — worth stating in the
  KDoc, because the equivalence is a property of the envelope, not of the
  annotation.

Confirmed 1 MiB rather than inheriting it: ADR-0011's ~43 KB for a note at
Keep's ~20k character limit, plus ~4/3 base64url expansion in the envelope,
gives ~60 KB for the largest legitimate note — so 1 MiB is ~17× that, and
still well clear of an implausibly large labels record. Attachments, the one
thing that would break the estimate, are deliberately not inlined
(ADR-0014).

Decided ADR-0012 is the right home: the ceiling is a property of the
change-log row (i.e. snapshot), which is what that ADR governs. Re-read the
index for ADRs whose reasoning the change touches — ADR-0011 supplies the
size argument and is not altered by it, ADR-0014 is the reason the ceiling
can be this low. Both get referenced, neither gets edited.

Next: implement the constant and annotation, then tests, smoke check, docs.

## 2026-08-06 — agent — implemented

`SyncDtos.kt`: `SNAPSHOT_CONTENT_MAX_LENGTH = 1_048_576` with KDoc carrying
the argument, and `@field:Size(max = …)` on `SnapshotDto.contentJson`.

`SyncApiTest.kt`: two tests. The at-the-ceiling one pushes a 1 MiB snapshot
and pulls it back from the sibling device to prove the cap does not truncate;
the over-the-ceiling one asserts 400 and that the error names the field, so
a client can tell this apart from a malformed record id.

Built the oversized content with `"x".repeat(n)` — plain ASCII, no JSON
escaping to distort the length, which matters when the assertion is about
exactly one character over.

`tool/smoke_test.py`: the same refusal over real HTTP, in section 3. Sends
just over the ceiling only — the at-the-ceiling case is covered in the suite
and does not need a megabyte over the wire twice.

`backend/doc/architecture.md`: put the ceiling in "The API" rather than under
"Four details that are load-bearing" as first intended. Those four are all
internals of how the log works — sequence allocation, the advisory lock,
`pull`'s read order, idempotency — whereas this is a rail on what `push`
accepts, so it belongs beside the other push and purge rails. Documented both
opaque blobs together, since the pair is the point.

ADR-0012: new "A ceiling on `content_json`" section under the row
description, with the arithmetic and the explicit statement that this is a
storage bound and not a format check. Revisions entry added. `doc/adr/README.md`
needed no change — the status stays Accepted and the title is unchanged.

Next: run `./gradlew test`.

## 2026-08-06 — agent — validated, status → review

`./gradlew test` passes: 75 tests, 0 failures, 0 skipped, and both new tests
are present in the results rather than silently filtered out. No changes to
the frontend, so nothing there to run. `tool/smoke_test.py` compiles; it is
not run here because it needs a live server.

Two things left open deliberately, both recorded in `50-result.md` as
follow-up rather than pulled into scope:

- A per-snapshot cap does not bound a whole push, which may carry any number
  of snapshots. That is F035's half of the problem, and F035 already names
  T003 as the per-record half.
- A client that somehow produced an oversized record would now get a hard
  400 on every retry, and the outbox has no poison-message handling. Nothing
  in the app can currently build one, so this is latent.

## 2026-08-06 — agent — status code questioned, 400 confirmed; F040 updated

User asked whether 413 would be more correct than 400. Kept 400, and the
deciding fact is that a push is a batch: `SyncEngine._pushQueued` sends the
whole queue in one request, so request size and field size are decoupled in
both directions — a large body of small snapshots is accepted, a small one
carrying an oversized snapshot is not. 413 asserts something about the
request entity that the server is not checking, and its implied recovery
("send less") would send a client to split the batch, which never helps when
one record is over. It would also collide with the 413 a reverse proxy in
front of a self-hosted instance already returns for a real body limit.

Noted but deliberately not acted on: the validation body is Bean Validation
prose rather than a stable code, unlike `invalid_api_key` and its
neighbours. That is an API-wide question about how every validation failure
identifies itself, not a property of this field, so it stays out of T003.

Then, at the user's request, wrote the poison-message finding into **F040**
rather than leaving it as a line in this task's follow-up. Verified the
mechanism first instead of asserting it: `_pushQueued` throws before
`forgetDelivered`, so the whole batch stays queued, and
`SyncScheduler._classify` routes a 400 to `SyncFailed` with no quarantine
path — one bad snapshot wedges all outgoing sync, not just itself. Filed it
under F040's existing retry-policy open question, cross-referenced ADR-0024
as the inbound decision to mirror, extended the Evidence list, and updated
`ai_confidence_reason` to name the new unexamined question. `ai_confidence`
stays at 2: this adds a question, it does not answer one.

Worth flagging for review: the wedge is present in the **foreground** path
today, so F040 (v5) is the right home for the give-up *decision* but not
necessarily for fixing the stall. A separate bug task was not created,
because that is a prioritisation call.
