# B195 result

Branch `fix/B195-say-too-large-whatever-the-limit`, cut from `b0155835`;
tip `d289eda5`, one commit.

## Commit

```text
fix(backend): tell the phone a picture is too large at any cap

Tomcat read and threw away at most 11MB of a body the server refused,
then closed the connection. A picture sealed under an earlier, higher
cap and more than 11MB over today's was answered with a reset instead
of the 413 blob_too_large. The phone took it for being offline, sent
the picture on every sync, and every later picture waited behind it.

The swallow size is now the highest cap the server accepts, 500MB,
whatever the cap is set to; nothing for the operator to set. The
first real-port tests send the whole body before reading, and one
holds the swallow size in force at or above B194's ceiling.

Closes B195
```

Committed on the task branch by the executor; the lead's brief gave
that permission and took over `roady task start` / `roady task review`
(no roady status command was run here).

## Summary

`server.tomcat.max-swallow-size` goes from 11MB to 500MB, B194's
`HIGHEST_MAX_BLOB_SIZE` (veto rows 1, 2). A new test file drives a real
port with a hand-written HTTP/1.1 client that sends the whole body
before it reads a byte (row 3). It is the suite's first real-port
test. AttachmentService, AttachmentProperties, the 413 body and status,
Compose, core and mobile are untouched.

## Acceptance Criteria

```yaml
- criterion: with the cap raised past 11MB, an upload declaring a
    length over the cap and sending its whole body gets the JSON 413
    blob_too_large, read by a client that reads only after sending
  evidence: TooLargeAtARaisedCapTest (cap 12MB), "an upload declared
    over a raised cap is answered too large": 48MB declared, sent
    whole, then read; asserts 413 and error blob_too_large
  shown: green on the branch; red at the base swallow (11MB) with
    java.net.SocketException: Broken pipe; red at 13MB (mutation 3,
    the "follow the cap" alternative of row 1), same exception
- criterion: with the cap lowered, an upload more than 11MB over it gets
    the same answer, with or without a declared length
  evidence: TooLargeOverASocketTest at the shipped 10MB cap, standing
    for a lowered one: "a picture far over a lowered cap is answered too
    large" (48MB declared) and "a chunked body far past the cap is
    answered too large" (48MB chunked, no Content-Length; 38MB unread
    after the read refuses at cap + 1)
  shown: green on the branch; both red at 11MB and at 13MB, Broken pipe
- criterion: the swallow size has a bound, no lower than the highest cap
    and not unlimited
  evidence: "a refused body is read to the highest cap, never
    unbounded" reads maxSwallowSize from the running Tomcat connector
    and asserts >= HIGHEST_MAX_BLOB_SIZE (Tomcat reads a negative value
    as unlimited, so the same assertion refuses that). The value is a
    literal 500MB in application.yml, not unlimited
  shown: red at the base (11534336 < 524288000); red at -1B (mutation
    1: -1 < 524288000); red at 524287999B (mutation 2); red at 13MB
- criterion: application.yml's comment, api.md and README "Bounding one
    blob" say what the swallow size is, why, and that the operator sets
    nothing for it
  evidence: git diff b0155835 d289eda5 over the three files. The comment
    names the highest cap, why not today's cap (a picture sealed under
    an earlier, higher cap), "the operator sets nothing for it", and the
    test. api.md's swallow sentence: 500 MiB, the same reason, "The
    operator sets nothing for it". README: a new paragraph after B194's
    413 sentence, "there is nothing to set for it"
  shown: at b0155835, git grep max-swallow finds no README line and
    api.md's sentence says "raised to clear the cap"
- claim 5, AttachmentApiTest's refusals unchanged:
  evidence: AttachmentApiTest's 20 tests, the file untouched, pass in
    the branch suite
```

Mutations, each a full `./gradlew test` with application.yml changed and
then restored (231 tests each run):

```yaml
- base, max-swallow-size 11MB (final tests): 4 failed, the four new
    ones; three Broken pipe, one 11534336 >= 524288000
- 1, -1B (unlimited): 1 failed, the bound test (-1L >= 524288000L);
    the three socket tests pass, as an unlimited swallow reads all
- 2, 524287999B (one byte under the ceiling): 1 failed, the bound test
- 3, 13MB (cap plus framing at the 12MB cap): 4 failed; three Broken
    pipe, one 13631488 >= 524288000
```

## Changes

```yaml
backend/src/main/resources/application.yml:
  max-swallow-size 500MB; its comment says why the highest cap and not
  today's, that the operator sets nothing, and which test holds it
backend/src/test/kotlin/com/keepclone/backend/attachment/TooLargeOverASocketTest.kt:
  new. TooLargeOverASocketTest (shipped cap: claims 2, 3, 4),
  TooLargeAtARaisedCapTest (12MB cap: claim 1), and a file-private
  send-then-read HTTP/1.1 client. Enrolment goes through MockMvc
  against the same context
backend/doc/architecture/api.md:
  the swallow sentence in "The blob cap is enforced by the read": 500
  MiB, why, nothing to set, the test
backend/README.md:
  "Bounding one blob": one paragraph after the 413 sentence; B194's
    text and the proxy paragraphs unchanged
backend/doc/architecture/testing.md:
  a trap bound to the new test: a real-port test of a refused body
  passes on any swallow size unless more than ~10MB (the loopback
  buffers) is left unread past it. Not in Files to Modify; measured
  during this task (40-log.md)
```

## Tests

```yaml
cd backend && ./gradlew test, base b0155835: BUILD SUCCESSFUL, 227
  tests, 0 failed
cd backend && ./gradlew test, branch (tree of d289eda5): BUILD
  SUCCESSFUL, 231 tests, 0 failed (the 227 and 4 new)
cairn arch check: no findings
by hand: none. The optional reproduction with the phone's HTTP client
  was not run: it needs the core's live tests, and the lead's brief
  rules out building the core
```

## Documentation

Updated: the application.yml comment, api.md's swallow sentence, one
README paragraph, a trap in testing.md. Left alone, as the plan says:
the README proxy paragraphs (B234, D042), ADR-0014 (row 5),
`backend/doc/slices/attachment/attachment.md` and
`doc/architecture/wire-contract.md` (they name no swallow size).

## Follow-up

None filed.

Open: whether reqwest on the phone read the 413 before the reset at
the base is still not reproduced (the plan's first Risk). The trap's
measurement suggests a picture only a few MB past 11MB may have got its
413 even then; the fix holds either way.

Noticed: no `tool/smoke_test.py` check was added (the 413 body is
B234's guarantee and the plan names no by-hand check); 40-log.md says
why.

Tip after the rebase onto 08e5928e: 0901209e (the same change; suite rerun green by the lead, 231 tests).
