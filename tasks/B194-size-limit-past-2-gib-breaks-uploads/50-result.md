# B194 result

Branch `fix/B194-attachment-limit-at-or-over-2gib`, cut from `488d77c4`;
tip `de703ca5`, one commit.

## Commit

```text
fix(backend): refuse to start with a blob cap postgres cannot hand back

A cap of 2 GiB or more wrapped the read's byte count to an Int: up to
4 GiB every upload was answered 500, from 4 GiB every picture was
refused as hash_mismatch, and nothing told the operator. A cap from
about 512 MiB up started too, and a large picture then failed at the
database. The server now refuses to start with a cap above 500MB or
below zero, and its log names the setting and the 500MB limit. The
read's count is converted exactly, so it can never wrap silently.

Closes B194
```

Committed on the task branch by the executor; the lead's brief gave
that permission and took over `roady task start` / `roady task review`
(no roady status command was run here).

## Summary

`AttachmentProperties` now refuses, in its `init` block, a
`keepclone.attachment.max-blob-size` that is negative or above
`HIGHEST_MAX_BLOB_SIZE` (500MB, 524,288,000 bytes). Spring reports it as
a bind failure at start, with the message as its reason. The reason for
500MB (one `bytea` value, at most 1 GB, read back at two characters per
byte) is in the constant's KDoc, the `application.yml` comment, the
README and `api.md`. `AttachmentService` computes the read's count once
with `Math.toIntExact`, so a cap past `Int` would fail the start instead
of truncating. The 413 body, the declared-length refusal, the digest
check, Tomcat's swallow size and the wire field are untouched.

## Acceptance Criteria

```yaml
- criterion: a cap above the highest value (4 GiB among them) stops the
    server starting, and the failure names the setting and the value
  evidence: AttachmentPropertiesTest, "a cap of 4 GiB stops the server
    starting and says why" and "a cap one byte over the highest value
    stops the server starting" (524288001B). Each starts the binding in
    an application of its own and asserts that the start throws and
    that the start log holds "keepclone.attachment.max-blob-size may not
    be negative or above 500MB"
  shown: red against 488d77c4's main sources (both "Expecting code to
    raise a throwable"); green on the branch. The log the operator sees:
      Failed to bind properties under 'keepclone.attachment' to
      com.keepclone.backend.attachment.AttachmentProperties:
        Reason: java.lang.IllegalArgumentException:
        keepclone.attachment.max-blob-size may not be negative or above
        500MB, the largest blob Postgres stores and hands back as one
        bytea value
- criterion: a negative cap stops the server starting the same way
  evidence: "a negative cap stops the server starting" (-1B), same
    assertion
  shown: red at 488d77c4; green on the branch; red again with the
    negative condition removed (mutation 2)
- criterion: a cap exactly at the highest value starts, and /server/info
    publishes it in bytes
  evidence: "a cap at the highest value starts and is published in
    bytes": the full server, Postgres included, at 500MB;
    max_blob_bytes is 524288000
  shown: red with the ceiling made exclusive (mutation 1): the context
    fails with IllegalArgumentException at AttachmentProperties.kt:29
- criterion: uploads under the default and a lowered cap behave as today
  evidence: AttachmentApiTest at 1KB, unchanged: "a blob exactly at the
    ceiling is stored", "an oversized upload is refused with the error
    shape and stores nothing", "an upload that lies about its length is
    refused all the same", "server info publishes the configured ceiling
    in bytes", and every other test in the class
  shown: all pass in the full suite on the branch, as on the base run. They drive readCapped, whose count now comes from
    readLimit: a wrong count there would fail the at-the-cap or the
    one-over test
- criterion: README "Bounding one blob" states the highest value, why,
    and that the server does not start past it
  evidence: git grep "500" over backend/README.md finds lines 117-122
    on the branch ("**500 MB is the highest cap.**", the bytea reason,
    "the backend does not start: its log ... names
    keepclone.attachment.max-blob-size and the 500 MB limit"); at
    488d77c4 the only hit is the 500KB example on line 114
```

Mutations, each run with `./gradlew test --tests
com.keepclone.backend.attachment.AttachmentPropertiesTest` and reverted:

```yaml
- base: 488d77c4's backend/src/main checked out over the branch
  result: 4 tests, 3 failed (the three refusals, "Expecting code to
    raise a throwable"); the highest-cap test passes, as it should
- 1, ceiling exclusive (<= became <):
  result: 4 failed; the highest-cap test fails on the context
    (IllegalArgumentException at AttachmentProperties.kt:29), the other
    three with it, since the class's context no longer loads
- 2, negative condition removed:
  result: 1 failed, "a negative cap stops the server starting"
- 3, ceiling one byte higher (toBytes() <= HIGHEST + 1):
  result: 1 failed, "a cap one byte over the highest value stops the
    server starting"
- 4, message without the value ("above the highest value"):
  result: 3 failed, the three refusals, on the log assertion (line 76)
```

The exact conversion (`Math.toIntExact`, veto row 6) has no test: with
the start check it cannot fire, which is what the plan says of it.

## Changes

```yaml
backend/src/main/kotlin/com/keepclone/backend/attachment/AttachmentProperties.kt:
  HIGHEST_MAX_BLOB_SIZE (500MB) with its reason; an init block that
  refuses a negative cap or one above it, naming the setting and 500MB
backend/src/main/kotlin/com/keepclone/backend/attachment/AttachmentService.kt:
  readLimit = Math.toIntExact(maxBlobBytes + 1), computed once and used
  by readCapped
backend/src/main/resources/application.yml:
  the max-blob-size comment names 500MB, why, and that the server does
  not start past it
backend/README.md:
  "Bounding one blob": a paragraph on the 500 MB ceiling, its reason,
  and what the log and Compose do past it
backend/doc/architecture/api.md:
  the cap sentence names the 500 MiB ceiling
backend/src/test/kotlin/com/keepclone/backend/attachment/AttachmentPropertiesTest.kt:
  new; the four claims above. TheCapAlone, beside it, is the test
  configuration that binds the cap alone
```

## Tests

```yaml
cd backend && ./gradlew test (base 488d77c4): BUILD SUCCESSFUL,
  223 tests, 0 failed
cd backend && ./gradlew test --rerun-tasks (branch, the tree of
  de703ca5): BUILD SUCCESSFUL, 227 tests, 0 failed (the 223 and the 4
  new ones)
by hand: none. The Risks' probe of a ~500MB blob against a real
  Postgres was not run
```

## Documentation

Updated: the `application.yml` comment, the README's "Bounding one blob",
`api.md`'s cap sentence, the constant's KDoc. Left alone, as the plan
says: `backend/doc/slices/attachment/attachment.md` and
`doc/architecture/wire-contract.md` (they give no range and stay true);
the max-swallow-size comment and README proxy paragraphs (B195, B234);
ADR-0014 (the ceiling follows from §3, it does not change it).

## Follow-up

None filed. B195 lands second or first against the same three files;
whichever is second rebases its sentences onto the other's (the plan's
"shared with B195").

Noticed: the 500MB figure is from Postgres's documentation, not
measured through pgjdbc (the plan's first Risk).

Tip after the rebase onto 79e74218: b0155835 (the same change; suite rerun green by the lead).
