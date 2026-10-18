# B234 log

- 2026-10-18 lead: prepared under a lead. The preparer's SIGNAL (what a 413 the server did not send does to a picture) decided by the lead as S1 (sent again every pass, later pictures go on): S1 is ADR-0032's existing rule, so no written rule changes and no RFC is opened. The Noticed push finding filed as B236. Ready; needs a core slot and ./gradlew test for one assertion.

## Execution (executor under the lead, slot agent3, branch from 28dcc0ac)

The brief took over: the branch (cut from 28dcc0ac, not main), the
status changes (no `roady task start` or `review` here), and the commit
(made under the lead's permission). Signal: S1, the lead's.

Assumptions of the Definition of done, checked at 28dcc0ac before the
first edit:

- `blob_answer` maps every 413 to `TooLarge` without reading the body:
  **held**, now `http.rs:257` (the restart work moved it from 207).
  `Refusal::code` the only parse of `{"error": ...}`: **held in
  substance**. `restarted_log` (`http.rs:121-127`, ADR-0045's work,
  landed after 106ba3cb) also parses an `error` field, as part of the
  `LogRestarted` body, for a 409 only. It is not a code reader a 413
  could reuse, so the plan stands.
- `wire::BLOB_TOO_LARGE` referenced nowhere outside `wire.rs`: **held**
  (grep over `core/crates`: only `wire.rs:85`).
- `record_upload`'s `Refused` arm keeps the row pending and goes on;
  `Ended(Unreachable | ServerUnavailable)` ends the uploads: **held**,
  `transfer.rs:886-889` and `925-927`.
- `blobs::confirm` the only write that clears `too_large`: **held**
  (grep `too_large` in `keepclone-sync/src` and `keepclone-core/src`:
  the one `= 0` write is `blobs.rs:197`, in `confirm`).
- No core test answers an upload 413 except the fake's `max_blob_bytes`
  and `server_states.rs`'s record-path test: **held**. `UploadFault::
  Status` is used with 503, 429, 401 and 426 only.
- The backend throws `BlobTooLargeException` only at
  `AttachmentService.kt:97` and `216`, and nothing else in `src/main`
  answers 413: **held** (grep for the exception, `PAYLOAD_TOO_LARGE`,
  `CONTENT_TOO_LARGE` and `413`). `ServerDtos.kt:31` says "the upload's
  413 is permanent" in a doc comment: true of the server's own 413, and
  backend main code is outside the boundaries, so left.
- `Delivery`'s doc comments stay true: **held**. `Owed` says "not yet
  stored by the account, and not refused: a transfer pass sends it",
  which is what a proxy-refused picture now is; `TooLarge` says
  "refused by the account".

Beyond Files to Modify, named here: two doc comments in
`keepclone-core/src` that read every 413 as the server's —
`application/sync.rs` `record_transfer` ("A 413 ... do not" fail a
transfer; a proxy's now does) and `account/attachments.rs`
`UndeliveredAttachments::too_large`. Neither is `messages.rs`, so the
binding is not touched.

The fake's proxy covers blob uploads only, so the record-path tests
(V7) meet nothing new. Its 413 runs the blob-call hook, as the upload
fault does.

Mutations, each run and reverted:

- the guard dropped (the base's `413 => TooLarge`): the three new sync
  tests and the facade test fail (run on 28dcc0ac before the fix:
  `refused` not empty; `uploaded` empty; delivery `TooLarge` not `Owed`).
- S2 in place of S1 (a codeless 413 as `Ended(ServerUnavailable)`):
  `a_picture_under_the_proxys_limit_goes_up_in_the_pass_one_was_refused`
  fails, the later picture never sent.
- the guard inverted: the server's-413 tests
  `a_picture_refused_too_large_is_never_sent_again`,
  `the_outcome_names_the_address_a_413_refused_and_the_one_it_stored`
  and `ending_the_waits_sends_no_picture_refused_as_too_large` fail.
- backend: the read-path throw replaced by a bare 413
  (`ResponseStatusException`): only the length-lie test fails, at the
  new `errorIn` assertion (the status assertion before it passes).

Committed on the branch under the lead's permission: tip 8e50fdce.
- 2026-10-18 lead, review round 1: exit accept (0 findings; two nits: attachments.md:278 at 81 characters, and :874 'the only status whose body a blob call reads' literally false for a download's 2xx). Both fixed by the lead in agent1 and amended, tip 2f8b017d -> 8e50fdce (words: 'status' -> 'refusal'; a reflow); hashes in the log and result updated by the lead; the reviewer re-checks. Gates, four mutations and a body-shape probe rerun by the reviewer; every check could run.
- 2026-10-18 lead, review round 2: exit accept (0 findings), tip 8e50fdce.
