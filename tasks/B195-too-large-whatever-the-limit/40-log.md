- 2026-10-18 lead: prepared under a lead; ready, no signal. Waits for B194 to land. The preparer's possible finding (a proxy limit lowered with the cap re-sends an earlier sealed picture forever) is the proxy 413 case B234 settled and B236 (filed, milestone none) carries; nothing new filed.
- 2026-10-18 lead: B194 landed (b0155835). Executor starts in its own worktree from b0155835.

## Execution, 2026-10-18

Branch `fix/B195-say-too-large-whatever-the-limit`, cut from `b0155835`
under the lead's brief (it took over `roady task start` / `review` and
gave permission to commit on the task branch).

Assumptions from the plan, checked on the tree at `b0155835`:

```yaml
- B194 landed, ceiling a named constant: held.
    AttachmentProperties.HIGHEST_MAX_BLOB_SIZE, DataSize.ofMegabytes(500)
- swallow size set only in application.yml: held. git grep for
    max-swallow / maxSwallow finds application.yml:31 and api.md:320
    only; nothing in Kotlin, test properties, docker-compose.yml or the
    Dockerfile
- no backend test starts a real port: held. No webEnvironment,
    RANDOM_PORT or LocalServerPort in backend/
- Boot 4 binds it as a DataSize and hands Tomcat an int: held.
    TomcatServerProperties.getMaxSwallowSize() is a DataSize;
    TomcatWebServerFactoryCustomizer.customizeMaxSwallowSize takes an
    int. 524288000 fits. The test reads the int back from the running
    connector (11534336 on the base)
- the core's upload sends a Content-Length: held as read.
    keepclone-sync ports.rs carries the body as Vec<u8>
```

Dead end, the raised-cap body size. The first raised-cap test sent
13MB at a 12MB cap (13MB unread, 2MB past an 11MB swallow) and passed
on the base. The strict client finished sending into the sockets'
buffers and read the 413 before the reset. A later mutation (13MB
swallow) let a chunked body with 22MB unread (9MB past) pass too; 11MB
and more past it failed. So the loopback buffers take in close to
10MB. All three socket tests now send 48MB. Written down as a trap in
`backend/doc/architecture/testing.md`, bound to the new test, since
the next real-port test would be green on any swallow size otherwise.
testing.md was not in Files to Modify.

Noticed: the unread-past-the-swallow figure on a phone
depends on its network's buffers, so on the base a picture only a few
MB past 11MB may still have got its 413. That narrows which pictures
were dropped; it does not change the fix.

The claim-4 test first also asserted "not negative". The unlimited
mutation (-1B) failed on the >= ceiling assertion first, so the second
one could never fail alone; folded into one assertion with the reason
in its comment.

Not done, by judgement: a `tool/smoke_test.py` check. backend/CLAUDE.md
asks one for a new endpoint or guarantee; the 413 body is B234's
guarantee and the plan names no by-hand check. Sending 48MB to a stack
is what the real-port test now does in the suite.

The optional reproduction with the phone's HTTP client was not run: it
needs the core's live attachment tests, and the lead's brief says not
to build the core. The Risks' question (does reqwest read the 413
before the reset) stays open.

Branch tip `d289eda5`, one commit; suite 227 on the base, 231 on the
branch, all passing.

## Review, 2026-10-18

Reviewer under the lead, own worktree detached at `d289eda5`, base
`b0155835` (`git merge-base main HEAD`). Exit: **accept**.

```yaml
criteria:
  - criterion: cap raised past 11MB, declared over it, sent whole, read
      after sending, gets the JSON 413 blob_too_large
    shown: yes
    by: TooLargeAtARaisedCapTest green at the tip; red with the swallow
      size back at 11MB (java.net.SocketException: Broken pipe,
      TooLargeOverASocketTest.kt:122)
  - criterion: cap lowered, more than 11MB over it, declared or not,
      same answer
    shown: yes
    by: the two socket tests in TooLargeOverASocketTest green at the
      tip; both red at 11MB (Broken pipe, lines 64 and 75)
  - criterion: swallow size bounded, at least the highest cap, not
      unlimited
    shown: yes
    by: the bound test reads Tomcat's connector; red at 11MB, red alone
      at -1B (AssertionError, line 95; the socket tests pass, as an
      unlimited swallow reads everything)
  - criterion: application.yml comment, api.md, README say what the
      swallow size is, why, and that the operator sets nothing
    shown: yes
    by: read in git diff b0155835; each says the highest cap, the
      sealed-under-a-higher-cap reason and that nothing is set. 500MB
      / 500 MB / 500 MiB match B194's notation in each file
```

Probes, each a full `./gradlew test` with application.yml's swallow
size changed, then restored (`git status` clean after):

```yaml
tip (500MB):  BUILD SUCCESSFUL, 3m 24s
11MB (base):  231 run, 4 failed, the four new tests; 3 Broken pipe
-1B:          231 run, 1 failed, the bound test
30MB (own):   231 run, 3 failed; the chunked test passed. It leaves
  38MB unread, 8MB past a 30MB swallow; the declared ones leave 18MB
  past and failed. Matches the trap's measured threshold (about 10MB
  of loopback buffers)
```

Socket test, judged:

```yaml
proves the phone's case: yes for the criteria. The core sends a
  Content-Length with a Vec body; the client here sends the same
  framing and reads only after sending, the strictest order, which is
  what criterion 1 names. A client that reads early can only do
  better. With a 500MB swallow the server reads any body a cap ever
  allowed, so the answer no longer depends on buffers or timing on any
  network
open reqwest question: not needed by the criteria. It bears only on how
  often the base dropped the 413 on a phone, not on the fix
determinism: margins of 27MB (chunked) and 37MB (declared) past an
  11MB swallow against ~10MB of buffers here
  (/proc/sys/net/ipv4/tcp_rmem max 6291456, tcp_wmem max 4194304,
  Linux defaults)
speed: each class about 3.2s with its context; the tests 0.06-0.14s
larger buffers: a host whose tcp_rmem + tcp_wmem maxima sum past about
  27MB lets the chunked test pass at an 11MB swallow; past about 37MB,
  all three. The bound test still fails on any host for any value
  under 500MB, so a lowered value is caught everywhere
trap in testing.md: true as measured here and on Linux defaults
```

Boundaries and veto rows 1-7: held. `git diff --stat b0155835` touches
application.yml, api.md, README.md, testing.md and the new test only.
AttachmentProperties.kt, AttachmentService.kt, ApiExceptionHandler.kt,
docker-compose.yml, core/ and mobile/ untouched. README's proxy
paragraphs and B194's sentences unchanged; the new README paragraph
sits after B194's 413 sentence. Added lines within 80 characters except
the trap's `binds` path. No mocks; the body is filler and is not read
or logged. `cairn arch check`: no findings. `cairn context` on the test
names the new trap.

Noticed:

- the trap gives "close to 10MB" without naming what sets it, the
  kernel's tcp_rmem and tcp_wmem maxima
- backend/CLAUDE.md asks a `tool/smoke_test.py` check for a new
  guarantee; the executor reads the 413 as B234's, and the smoke test
  has no too-large check from B234 either. Not a finding here
- 2026-10-18 lead: review round 1 at d289eda5, exit accept, 0 findings, reviewer ran its own probes. Rebased without conflict onto 08e5928e: tip 0901209e; ./gradlew test rerun by the lead.
