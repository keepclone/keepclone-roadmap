# B195 plan

Prepared 2026-10-18 on `agent1` at `4975b90d` (main), under a lead,
read and not run. Backend only. Lands after `B194`.

## Open to veto

| # | Default | Why | The other choice |
|---|---------|-----|------------------|
| 1 | Tomcat's swallow size is **the highest cap the server accepts**, `B194`'s ceiling (500MB), whatever the cap is set to | The over-cap upload that reaches the server is a picture sealed under an earlier, higher cap. Its size is bounded by the highest cap ever set, not by today's. Every cap `B194` lets the server start with is then cleared, and the operator keeps nothing in step. The cost: a body the server refuses early (any 401, 413, 426 with a body) is read and thrown away up to 500MB instead of 11MB. Bandwidth only, no heap; a public deployment's proxy limit stops it first | **Follow the cap** (cap plus framing, the filed default): smaller cost, but a picture more than a margin over a lowered cap is still dropped, the description's own example among them. **Drain in the upload code only**: strangers stay at 11MB, but more code in `AttachmentService.kt`, which `B194` edits. **Unlimited**: the comment's stated reason against it stands |
| 2 | Set as a literal in `application.yml` (`server.tomcat.max-swallow-size`), held at or above `B194`'s ceiling constant by a test | One line, through Boot's own property; the test catches the two numbers drifting apart | A `WebServerFactoryCustomizer` that reads the constant: one number in one place, but about 20 lines over Boot 4's server API for a value that does not depend on the operator |
| 3 | The proof drives a real port with a client that sends the whole body before it reads the answer | MockMvc never runs Tomcat, so no existing test can see the swallow. The strictest client is red at the base whatever the timing; a client that reads while it sends may read the 413 at the base and prove nothing | Drive it with a client that reads while sending, as the phone's may: closer to the phone, not reliably red |
| 4 | No core or mobile change | The core already marks a 413 `blob_too_large` for good and goes on to the next upload (`transfer.rs`, `record_upload`); the words on the phone exist | None seen |
| 5 | Docs: the `application.yml` comment, `api.md`'s swallow sentence and one paragraph in README "Bounding one blob". No ADR edit | The swallow size follows from `B194`'s ceiling and ADR-0014's cap; it decides nothing new | Write it into ADR-0014 as a consequence |
| 6 | A proxy whose limit was lowered with the cap stays out of scope; README's proxy advice is unchanged | That picture never reaches the server: the proxy's 413 is `B234`'s path (sent again on every sync). Changing that advice is `D042`/`B234` text. Reported to the lead as a possible finding | Add a sentence to the proxy advice in this task ("keep the proxy's limit at the highest cap you have set") |
| 7 | `depends_on` gains `B194`; this lands after it and rebases its doc sentences onto `B194`'s | Row 1 reads `B194`'s ceiling constant, and both edit `application.yml`, README "Bounding one blob" and `api.md` | Land first with a literal 500MB and no constant to test against |

No signal. The wire contract does not change: the 413 and its body are
the ones `B234` made a contract, now reaching the client. No ADR or
principle is crossed. Nothing a person can do changes.

## Analysis

```yaml
the setting:
  server.tomcat.max-swallow-size: 11MB (application.yml:31). Boot passes
  it to Tomcat's connector. Not in docker-compose.yml, not in any
  keepclone.* property, not referenced in Kotlin
what Tomcat does with it:
  after the answer is written, Tomcat reads and throws away the rest of
  a body the application did not read, so the client can read the
  answer. When more than the swallow size is left, it reads that much
  and closes the connection. A client still sending gets a reset, and
  an answer it has not read yet is lost with it
the two refusals that leave a body unread (AttachmentService.kt):
  96-98   declared length over the cap: nothing read; the whole body is
          left to Tomcat
  214-216 no or a wrong length: cap + 1 bytes read; the rest is left to
          Tomcat (chunked bodies too)
  both throw BlobTooLargeException -> ApiExceptionHandler.kt:108-110,
  413 {"error": "blob_too_large"}
which bodies over the cap reach the server:
  the core refuses a picture over the kept max_blob_bytes before sealing
  (core/.../keepclone-core/src/account/attachments.rs:654-657; kept
  value or 10 MiB, limits.rs). So: pictures sealed under an earlier,
  higher cap. Bounded by the highest cap ever set; B194 bounds that by
  its ceiling
what the phone does with a reset (read, not run):
  Unreachable -> the pass sends no other upload, ends Unreachable; the
  status reads offline ("Offline. Your changes are saved on this
  device.", mobile/lib/sync/sync_words.dart:433); the tile "Not
  uploaded yet"; pending is ordered by sealed_at (blobs.rs:251-255), so
  this picture starts every later pass and every later picture waits
what it does with the 413 (already there):
  BlobExchange::TooLarge -> marked for good, the next upload goes on;
  tile "Too large to upload", sync screen "1 picture is too large for
  this server. Delete it from its note."
tests today:
  every backend test is MockMvc (no webEnvironment = RANDOM_PORT
  anywhere); AttachmentApiTest runs at a 1KB cap and holds the 413 body
  for both refusals (B234's V5)
docs that say the swallow clears the cap:
  application.yml:22-30, backend/doc/architecture/api.md:319-323
```

## Implementation Strategy

Raise `server.tomcat.max-swallow-size` to `B194`'s ceiling and rewrite
its comment: why it is the highest cap and not today's (a picture
sealed under an earlier cap), why it is still bounded, and that the
operator sets nothing for it. A test holds the configured value at or
above `B194`'s constant, so a later change to either shows.

A new test class drives a real port: an upload over the cap, sent
whole before the answer is read, gets the JSON 413. It is the first
real-socket test in the suite, which is why no existing test saw this.

Docs: `api.md`'s swallow sentence and one README paragraph. Nothing in
`core/` or `mobile/`.

Rejected on the way:

```yaml
follow the cap (cap + framing): leaves a picture more than a margin
  over a lowered cap dropped; veto 1
a keepclone.* property for it: an operator setting is what the goal
  rules out
Expect: 100-continue from the client: a core change and a request
  shape change, for what the server can answer alone
refuse a cap above 11MB at start, and document both: the operator
  keeps two numbers in step, which the goal rules out
```

## Files to Modify

```yaml
backend/src/main/resources/application.yml:
  server.tomcat.max-swallow-size and its comment (lines 21-31) only
backend/src/test/kotlin/com/keepclone/backend/attachment/:
  a new test class on a real port (claims 1-3), and the claim 4 check;
  the executor picks the class layout and the client
backend/doc/architecture/api.md:
  the swallow sentence in "The blob cap is enforced by the read"
  (lines 319-323)
backend/README.md:
  "Bounding one blob": one paragraph after the 413 sentence (lines
  117-120): a refused picture is read to its end and answered 413, up
  to the highest cap; nothing to set
```

## Task Checklist

1. Check the assumptions below against the tree, with `B194` landed.
2. Write the real-port tests; run them red on the base (swallow 11MB).
3. Raise the swallow size and rewrite its comment.
4. Add the check that holds it at or above `B194`'s ceiling.
5. Update `api.md` and the README paragraph, rebased onto `B194`'s
   sentences in both.
6. Run the Definition of done.

Claims the tests must prove (the executor picks how):

```yaml
1 with the cap raised past 11MB, an upload declaring a length over the
  cap and sending all of it, read only after it is sent, gets 413 with
  {"error": "blob_too_large"}. Red on the base
2 with a lowered cap, a declared upload more than 11MB over it gets the
  same answer. Red on the base
3 the same for a body with no declared length (chunked) more than 11MB
  past the cap. Red on the base
4 the swallow size in force is bounded and is at least B194's ceiling
5 AttachmentApiTest's refusals (one byte over, with and without a
  declared length) pass unchanged
```

"Red on the base" means a reset or a failed write where the 413 should
be, not a test that fails for another reason. A body of a few tens of
MB is enough for 1-3; none needs one near the ceiling.

## Boundaries

```yaml
must not touch:
  AttachmentProperties.kt: B194's; read its ceiling constant, change
    nothing
  AttachmentService.kt: both refusals, readCapped and their order stay
    as B194 leaves them; no draining in the application (veto 1)
  the 413's status and body, ApiExceptionHandler.kt: B234 made
    blob_too_large a contract
  application.yml's keepclone.attachment block (lines 103-111): B194's
  README's reverse-proxy paragraphs (B234's and D042's text): veto 6
  docker-compose.yml: no new variable; nothing for the operator to set
  any file under core/ or mobile/: B236 (a proxy's 413 on a push) is the
    core's; no shell change
  ServerInfoDto and max_blob_bytes: no wire change
not in scope:
  a proxy's 413 or dropped connection (B234, B236, D042)
  JVM heap sizing for large caps (B194, an operator's question)
  any other server.tomcat.* setting
shared with B194:
  application.yml (different blocks), README "Bounding one blob",
  api.md (B194 near line 222, this one 319-323). B194 lands first; this
  task rebases its sentences onto B194's, keeping B194's text
```

## Definition of done

Product checks (`doc/toolbox.md`, `backend/CLAUDE.md`):

```bash
cd backend && ./gradlew test        # needs a Docker daemon
```

Not needed: core or mobile checks (no file there changes), and no
by-hand check. A reproduction with the phone's own HTTP client is
optional (Risks); if the executor runs one, it runs against a stack of
its own (`backend/README.md` says how), never the shared one on `:8080`.

Assumptions about the tree, to check before the first edit:

```yaml
- B194 has landed, and AttachmentProperties carries its ceiling as a
  named constant the test can read
- server.tomcat.max-swallow-size is set only in application.yml; no
  Kotlin, test property, Compose file or Dockerfile sets it
- no backend test starts a real port today
- Spring Boot 4 still binds server.tomcat.max-swallow-size as a
  DataSize and hands Tomcat an int; 500MB fits
- the core's upload sends a Content-Length (a Vec<u8> body), so claim 1
  is the phone's case and claim 3 the read path's
```

## Risks

```yaml
the reset at the phone is read, not reproduced: the 413 is written
  before Tomcat starts throwing the body away, and reqwest may read it
  while still sending. If it does, today's phone already sees the 413
  in most runs, and this fix is for clients that read after sending
  (F155's uploader among them) and for the timing that loses it. What
  would show it: an over-cap upload of a picture more than 11MB over a
  lowered cap, from the core's live attachment tests against the
  executor's own stack. A log line either way; the server fix stands
claim 1-3 tests not red on the base: a client that reads early can
  pass on the base. The test client must send everything before it
  reads; a green-on-base test proves nothing
a 500MB swallow holds a request thread while a slow client sends a
  refused body: the same as an accepted upload of that size today, and
  the same as 11MB sent slowly. Accepted in veto 1
the shared doc sentences conflict on rebase: B194's text wins; this
  task adds its paragraph beside it
```
