# B234 plan: a picture a proxy refused is sent again once the proxy is fixed

Prepared 2026-10-18 under the v2.1 lead, from `106ba3cb`. One question
is the maintainer's and is not defaulted: "Signal" below. Everything
else is prepared for every answer. The few lines that differ by answer
are marked **[S1]** or **[S2]**.

## Signal

**Decided by the lead on 2026-10-18: S1.** Not an RFC: S1 is already
the rule of ADR-0032's revision (a status no blob answer reads is sent
again), no ADR changes, nothing is lost, and the milestone's goal
(nothing lost or stuck for good) decides it. The lead's decision, not
reviewed; a veto becomes a follow-up task.

**The question, from the person's side.** The operator's reverse proxy
has a body limit below the server's cap. The person takes a 20 MB
photo with the app's camera. The server would store it; the proxy
answers 413 with its own page. What does the phone do with the photo,
and what does it show?

**Can the core tell the proxy's 413 from the server's? Yes, by the
body.** Checked at `106ba3cb`:

```yaml
server's 413:   always {"error": "blob_too_large"}
                ApiExceptionHandler.kt:108-110 maps BlobTooLargeException.
                It is thrown in two places only: AttachmentService.kt:96-98
                (by Content-Length) and 214-217 (by the read)
other 413s:     none. The upload body is a raw InputStream
                (AttachmentController.kt:54-59), so no multipart or form
                limit applies. Past Tomcat's max-swallow-size (11MB,
                application.yml:31) the answer is a reset, not a 413 (B195)
headers:        the server sets no response header of its own; JSON
                Content-Type is not proof, since a proxy can answer JSON
a wire field:   a server change that says what the body code already says
the core today: record calls already parse the code (http.rs:42-55,
                Refusal::code, "None for a body that names none, which a
                proxy's refusal is"); blob_answer does not (http.rs:207)
```

So the fork is not about telling them apart. It is about what follows
for a 413 that does not name `blob_too_large`.

| | What follows | What the person sees | Gains | Costs |
| --- | --- | --- | --- | --- |
| **S1** (recommended) | Read as a status no blob answer reads, as a proxy's 403 is today: the picture stays owed, the pass goes on to the next upload, and every pass sends it again | Tile: "Not uploaded yet". Sync screen: the note under "Pictures waiting to go out"; the headline says the last attempt failed and, after the window, "report it to whoever runs your server". Once the proxy is fixed, it goes up on the next pass with nothing to do | No message, binding or shell change. Pictures under the proxy's limit still go up. Already the rule of ADR-0032's 2026-09-24 revision ("refuses an upload with a status no blob answer reads"), so no ADR edit. Close to Keep, where a picture that has not gone up shows as not synced and is retried | The whole picture is sent again every pass (5 s while the app is in front) for as long as the proxy stays low: mobile data. The pass log says "the server refused 1 picture upload", though it was the proxy |
| **S2** | Read as a failed upload, like a 5xx (the description's fix shape): the picture stays owed and the pass sends no other upload | Same tile and the same failing headline | One behaviour for both of a proxy's answers (413 and a dropped connection), so the README describes one outcome | Every picture taken after it waits behind it, on every pass, until the proxy is fixed (`blobs::pending` is oldest first). Same data cost as S1 |
| **S3** | Keep `T048`'s rule as written: any 413 marks the picture for good. No core change; the task is cancelled | "Too large to upload"; "Delete it from the note" | Nothing to build | The camera photo never leaves the phone, even after the proxy is fixed. That is the data loss this task was filed for |
| **S4** | S1, plus words of its own: a new delivery state or status field, "refused by something in front of the server" | A sentence that names the proxy | The operator-facing cause is visible on the phone | Changes `messages.rs`, regenerates the binding and changes `mobile/`. The person can do nothing with it except report it, which the at-risk headline already asks |

**Recommendation: S1.** It keeps `T048`'s rule for the refusal the rule
was made for, the server's. It loses no picture, holds no other picture
back, and needs nothing new on the phone. Its data cost is the one a
400 or a proxy's 403 already has today (veto V3 names the way to bound
it).

## Open to veto

Defaults taken in preparation, for whichever answer the signal gets.

| # | Default taken | Alternative | Why the default |
| --- | --- | --- | --- |
| V1 | The signal is the body's `error` code, parsed as `Refusal::code` parses a record call's. Only `blob_too_large` marks a picture. An empty body, HTML, or JSON naming another code does not | A JSON `Content-Type`; a new header the server sets | The code is already the wire contract and the server's only 413 carries it. A content type is shared with JSON-answering proxies. A header is a server change for nothing new |
| V2 | The picture is sent again on every pass. No wait of its own | A per-address wait, like a stalled download's put-off (4 minutes doubling to an hour) | A 400 or a proxy's 403 is sent again on every pass today, and so is a 5xx. A wait only for this case is new machinery for one operator mistake. If the data cost matters, it matters for all three, and is its own task |
| V3 | No `messages.rs`, binding or `mobile/` change. `Delivery::TooLarge`'s doc comment ("refused by the account as past its per-blob ceiling") stays true | S4 | The tile and the sync screen already say what is true (Signal, S1/S2) |
| V4 | No migration for pictures a proxy marked before this change | Clear such marks on upgrade | Nothing has shipped. Such a mark cannot be told from the server's anyway: the body was never stored |
| V5 | Backend, test only: `AttachmentApiTest.kt`'s "an upload that lies about its length is refused all the same" (162-175) also asserts the body names `blob_too_large`, as the length test above it (147-160) does. No main-code change | No backend edit | After this change the phone retries any 413 without that code. That makes the body of the read-path 413 a contract, and today no test holds it |
| V6 | No proxy stack and no device check. The fake server gets a proxy with a body limit in front, which answers 413 with a page that is not the server's JSON | An own stack with an nginx container in front, and the live tests or a phone against it | Whether nginx's 413 or a reset reaches the phone is `D042`'s open risk. Either way this goal holds: a reset is already a failed upload, sent again. The change itself is a parse of a body the fake can give exactly |
| V7 | A push refused 413 by a proxy stays out of scope (Noticed, below) | Widen to the record path | This task is the picture. The push path holds its rows `RejectedPermanently` (`push.rs:236-238`, `322-334`), which is a separate finding with a separate shape |
| V8 | The surprise is documented as a trap in `core/doc/architecture/attachments.md`, binding `http.rs` and `transfer.rs`: "A 413 marks a picture only when the server says so" | A paragraph without a trap block | The next reader who "simplifies" `blob_answer` back to `413 => TooLarge` loses camera photos again; a trap is what `cairn context` hands them |

## Analysis

What happens at `106ba3cb`:

```text
SD  a picture between the proxy's limit and the server's cap

phone (core)                       proxy (limit 11m)       server (cap 50 MB)
  | PUT /attachment/blobs/{hash} 20 MB -->|
  |<---- 413, the proxy's HTML page ------|      (never reached)
  | blob_answer: 413 -> TooLarge (body not read)        http.rs:207
  | record_upload: mark_too_large, for good             transfer.rs:906-909
  | pending() leaves it out from now on                 blobs.rs:250-259
  | only confirm() clears the mark                      blobs.rs:194-200
```

```yaml
core/crates/keepclone-sync/src/:
  http.rs:
    1-8      module doc: "a 413 and a 507 are a refusal of these bytes
             against a refusal of this account"
    36-55    Refusal { status, body } and code(): the record calls' parse
    63-92    BlobExchange; 76-77 TooLarge "these bytes are past the
             per-blob ceiling"; 81-84 Refused "anything else the server
             refuses the call with"
    189-217  blob_answer; 207 `413 => BlobExchange::TooLarge`; 215
             `_ => BlobExchange::Refused`
  transfer.rs:
    139-154  TransferOutcome; 142 refused "(a 413)"; 144-147 rejected
             "a proxy's 403. Still owed, and sent again ... on every pass"
    200-212  TransferMoved, the same two fields (203, 205)
    869-929  record_upload: 882-889 unreachable/5xx -> Failed (the pass
             sends no other upload); 903-910 TooLarge -> mark_too_large;
             920-927 Refused -> rejected, row stays pending, pass goes on
  wire.rs:68-70  BLOB_TOO_LARGE = "blob_too_large", used nowhere today
  blobs.rs:236-244 mark_too_large; its doc: "no pass sends them again"
core/crates/keepclone-core/src/application/:
  sync.rs:205-225   record_transfer: Completed with rejected > 0 is a
                    failed attempt (Ending::Refused, Cause::Server)
  pass_log.rs:83-102 "completed, but the server refused 1 picture upload"
  messages.rs:1515-1526 Delivery { Delivered, Owed, TooLarge }
fake server (keepclone-sync/tests/support/fake_server.rs, shared with
keepclone-core's tests):
  774-778   upload_blob: over max_blob_bytes -> 413 {"error":
            "blob_too_large"}, the server's own answer
  173-180   UploadFault::Status(u16) answers {"error": "injected"};
            614-615
  no proxy: nothing answers some uploads and lets smaller ones through
tests that hold the server's 413:
  keepclone-sync tests/attachments.rs:384
    a_picture_refused_too_large_is_never_sent_again
  keepclone-sync tests/attachments.rs:588
    the_outcome_names_the_address_a_413_refused_and_the_one_it_stored
  keepclone-sync tests/server_states.rs:141-158 a push answered 413 by
    answer_every_request_with: the record path, untouched here
  keepclone-core tests/attachments.rs:236ff,
    tests/application_sync.rs:2461ff: the server's 413 via the fake
shell (unchanged): delivery_mark.dart:29 "Not uploaded yet",
  31-34 "Too large ..."; sync_words.dart:147 "Pictures waiting to go
  out", 72-73 "report it to whoever runs your server", 365-372
docs that say today that a proxy's 413 marks the picture:
  backend/README.md:122-138           "Bounding one blob", D042's words
  doc/architecture/wire-contract.md:235-240, 313-315
  backend/doc/architecture/api.md:306-317
  core/doc/architecture/attachments.md:225-227 (pending:), 427-432
    (too_large:), 596-603 (the 413 row), 607-612 (the rejected row)
  core/doc/architecture/application-api.md:482-496 (TooLarge "when the
    account refused it with a 413"), 1662-1664 (status table), 1691-1693
  doc/architecture/deployment.md:144-148 (points to the README; true
    either way)
ADRs: ADR-0032 r2026-09-24 already makes "an upload refused with a
  status no blob answer reads" a failed attempt and keeps "a picture
  refused as too large" off it. ADR-0035's rejected alternative
  "Answering 413 for a full account" is about the server's 413. ADR-0014
  names no 413. None changes.
```

`cairn context` on `http.rs` and `transfer.rs`: slice `core/sync`,
bound by ADR-0014, 0038, 0040, 0042. The traps aimed at them include
"A 507 is not a 5xx" (`blob_answer` reads 507 before the 5xx sweep) and
"A failed upload ends the uploads, not the pass" (`transfer.rs`). Both
stay true. Other open tasks in these files: B211, B213, B214, B231,
B235, T118, B189 (ready).

## Implementation Strategy

One read in `blob_answer`: a 413 whose body names `blob_too_large` is
`TooLarge`, as today. Any other 413 is:

- **[S1]** `BlobExchange::Refused`. `record_upload` already keeps it
  owed, names it `rejected` and goes on to the next upload. The status
  already reads it as a failed attempt.
- **[S2]** `BlobExchange::Ended(PassOutcome::ServerUnavailable { status:
  413 })`. `record_upload` already keeps it owed and ends the pass's
  uploads.

Reuse the record calls' parse of `{"error": ...}` rather than a second
one. Name the code by `wire::BLOB_TOO_LARGE`. Nothing in `transfer.rs`'s
control flow changes. Its comments, and the doc comments of the 413
variant and fields, say "the server's 413".

The fake server gets a proxy in front: a body limit of its own, under
which uploads pass through to the account as now. Over it, uploads are
answered 413 with a body that is not the server's JSON, and the account
never sees them. Raising or removing it is "the operator fixed the
proxy".

Rejected on the way:

```yaml
a new Delivery or status field: S4 in the Signal; a binding and shell
  change for a sentence the person cannot act on
Content-Type or a new server header as the signal: V1
a wait of its own for a proxy-refused picture: V2
clearing too_large marks when /server/info is read: the server's mark
  must stay, and a proxy's mark could not be told from it after the fact
  (V4)
```

## Files to Modify

```yaml
core/crates/keepclone-sync/src/http.rs:
  blob_answer reads the 413's body; module doc, the TooLarge variant's
  doc and the Refused variant's doc say which 413 is which
core/crates/keepclone-sync/src/transfer.rs:
  comments only: TransferOutcome.refused / TransferMoved.refused
  "(the server's 413)"; the rejected doc [S1] names a proxy's 413 beside
  its 403; the TooLarge arm's comment (903-905)
core/crates/keepclone-sync/src/blobs.rs:
  mark_too_large's doc names the server's refusal (no code change)
core/crates/keepclone-sync/src/wire.rs:
  BLOB_TOO_LARGE's doc: the one 413 that marks a picture
core/crates/keepclone-sync/tests/support/fake_server.rs:
  a proxy with a body limit in front of the blob uploads
core/crates/keepclone-sync/tests/attachments.rs:
  the new claims below
core/crates/keepclone-core/tests/ (attachments.rs or application_sync.rs):
  the facade/status claims below
backend/src/test/kotlin/com/keepclone/backend/attachment/AttachmentApiTest.kt:
  the read-path refusal asserts its body (V5)
docs:
  core/doc/architecture/attachments.md: the pending: line, the
    too_large: case, the 413 row and [S1] the rejected row of "What
    each answer to an upload does"; the new trap (V8)
  core/doc/architecture/application-api.md: 482-496 (TooLarge is the
    server's 413), the status table row 1662-1664 [S1: a 413 the server
    did not send joins "an upload rejected"; S2: it is ServerUnavailable],
    1691-1693
  doc/architecture/wire-contract.md: 235-240 and 313-315
  backend/doc/architecture/api.md: 306-317
  backend/README.md: "Bounding one blob" 122-138, AC3
```

## Task Checklist

1. Check the assumptions below against the tree. A broken one is a
   log line.
2. The fake's proxy. Then the claims below as failing tests on the
   unchanged classifier, where they can fail.
3. `blob_answer`'s read of the body.
4. Comments and doc comments in `keepclone-sync`.
5. The backend test's body assertion (V5).
6. Docs, in the same pass. Read the README paragraph as the operator,
   and the attachments page as a developer diagnosing a picture that
   will not go up.
7. The Definition of done's checks.

**Claims the tests must prove** (each names what it proves, not how):

- A 413 whose body does not name `blob_too_large` (an HTML page, an
  empty body, JSON naming another code) leaves the picture owed and
  unmarked: `undelivered().too_large` does not hold it, and
  `blobs::pending` still offers it.
- After that refusal, once the proxy lets the bytes through, the next
  pass's upload is answered 201, the picture is confirmed, and the
  account holds the bytes. Nothing in between was done by the person.
- The server's own 413 still marks for good. The existing
  `a_picture_refused_too_large_is_never_sent_again` holds unchanged, and
  so does `the_outcome_names_the_address_a_413_refused_and_the_one_it_stored`.
- **[S1]** In the pass where the proxy refuses the first picture, a
  picture sealed after it that is under the proxy's limit is uploaded.
  The refused one is named `rejected` and not `refused`.
- **[S2]** In that pass no other upload goes out, the pass ends
  `ServerUnavailable { status: 413 }`, and the downloads still run.
- Through the facade, the refused picture's delivery reads `Owed`, not
  `TooLarge`, and the status reads the transfer as a failed attempt, not
  offline. Once the bytes are confirmed, it reads `Delivered`.
- The backend's read-path 413 (a lying `Content-Length`) names
  `blob_too_large` in its body.

## Boundaries

- **The server's 413 path does not change.** `mark_too_large`,
  `blobs::pending`'s filter, the `too_large` column, `Delivery::TooLarge`
  and `notes_with_pictures_too_large` stay as they are. `T048`'s rule
  holds for the server's refusal.
- **`blob_answer`'s other arms do not move.** 507 is still read before
  the 5xx sweep ("A 507 is not a 5xx"). 404, 410, 2xx and the
  `Refused` catch-all stay. No body read for any status but 413.
- **The record path is untouched.** `record_answer_of`, `REFUSED`
  (`http.rs:106`), `push.rs`'s `hold_whole_request` and
  `server_states.rs`'s 413 test stay as they are (V7).
- **No message change.** `application/messages.rs`, `core/bindings/`
  and `mobile/packages/keepclone_core/` are not edited, doc comments
  included: frb copies them into the generated Dart.
- **No shell change.** Nothing under `mobile/`.
- **No backend main code.** Only the test in V5. `ApiExceptionHandler`,
  `AttachmentService`, `application.yml` and the 413 body stay; the
  server reads no byte of a blob (ADR-0001).
- **No new wait or schedule** for a proxy-refused picture (V2).
  `transfer.rs`'s control flow, the budget and the upload order stay.
- **No ADR edit.** `frontend/` is read-only.
- **The README names no proxy but nginx** and quotes no shell string,
  as `D042` left it (its V3 and V7). It still says to keep the proxy's
  limit above the cap.

## Definition of done

Product checks the paths imply (`doc/toolbox.md`):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo build -p keepclone-flutter
cd core && cargo build --target wasm32-unknown-unknown -p keepclone-wasm
cd backend && ./gradlew test
cairn arch check
cairn adr check
```

`cargo build -p keepclone-flutter` shows the binding still compiles
without regeneration. The wasm line covers `keepclone-sync` on the
browser target. The live tests (`toolbox.md`, the `live_*` row) are not
asked for: no live test has a 413, and the change is a parse the fake
answers exactly (V6).

Assumptions about the tree at `106ba3cb`, checked before the first
edit:

- `blob_answer` maps every 413 to `TooLarge` without reading the body
  (`http.rs:207`), and `Refusal::code` is the only parse of
  `{"error": ...}` in `keepclone-sync/src`.
- `wire::BLOB_TOO_LARGE` is referenced nowhere outside `wire.rs`.
- `record_upload`'s `Refused` arm keeps the row pending and lets the
  pass go on; its `Ended(Unreachable | ServerUnavailable)` arm ends the
  pass's uploads (`transfer.rs:882-889, 920-927`).
- `blobs::confirm` is the only write that clears `too_large`.
- No test in `core/` answers an upload with a 413 except through the
  fake's `max_blob_bytes` (the server's body), and the one record-path
  test in `server_states.rs`.
- The backend throws `BlobTooLargeException` only at
  `AttachmentService.kt:96-98` and `214-217`, and nothing else in
  `backend/src/main` answers 413.
- `messages.rs`'s `Delivery` doc comments stay true after the change.

## Risks

- **A proxy that rewrites the server's error pages** (nginx
  `proxy_intercept_errors`) turns the server's 413 into its own page.
  The picture is then sent again on every pass and never marked. Its
  failure shows on the sync screen; the README paragraph should say
  the proxy must pass the server's 413 through unchanged.
- **Data on a metered link** while a proxy stays below the cap: the
  whole picture goes again on every pass in front (V2). It shows as
  the transfer failing on every pass in the pass log.
- **`F155`** (background upload, v2.1 backlog) moves the upload into a
  shell job that hands back "200, 201, 410, 413, 400, 507". If it hands
  back a status alone, the shell's 413 loses the body this change reads.
  Whichever lands second carries the body, or the code, across that
  port.
- **`B195`** and **`B194`** also edit "Bounding one blob". The paragraph
  stays separate from the cap's sentences, so whichever lands second
  merges by hand.
- **B211, B213, B214** edit `transfer.rs` and `http.rs`. Whichever lands
  second rebases.

## Noticed

- A push refused 413 by a proxy holds every row of that push
  `RejectedPermanently` (`push.rs:236-238`, `322-334`; `http.rs:106`
  lists 413 among the permanent refusals with no body check). A proxy
  with nginx's 1m default in front could do that to a large note.
  Outside this task (V7); the lead decides whether it is filed.
- `blob_answer` reads 507 without its `account_full` body. A proxy
  answers no 507, so it is a nit.
