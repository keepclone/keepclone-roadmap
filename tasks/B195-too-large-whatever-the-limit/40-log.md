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
