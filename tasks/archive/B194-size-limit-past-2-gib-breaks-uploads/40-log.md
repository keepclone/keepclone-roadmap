- 2026-10-18 lead: prepared under a lead; ready, no signal; T048 is done. The 500MB ceiling (row 2) is a default from the docs, open to veto. Executor in its own worktree from 488d77c4.

## Execution, 2026-10-18

Branch `fix/B194-attachment-limit-at-or-over-2gib`, cut from `488d77c4`
in the executor's own worktree. The lead's brief took over the status
changes and the commits (see 50-result.md).

Plan assumptions, checked before the first edit:

```yaml
- maxBlobSize read in exactly two places: held. grep over backend/
  finds AttachmentService.kt:55 and ServerInfoController.kt:36 only
- readCapped the only narrowing to Int: held. The one toInt() in
  attachment/ and server/ is AttachmentService.kt:215
- no init block or validation on AttachmentProperties: held
- no backend test starts a context with a bad property: held. No
  ApplicationContextRunner, SpringApplicationBuilder or BindException
  anywhere in backend/src
- a constructor's IllegalArgumentException is reported as a bind
  failure naming the prefix, with the message as its reason: held.
  The start logs "Failed to bind properties under
  'keepclone.attachment' to ...AttachmentProperties: Reason:
  java.lang.IllegalArgumentException: <the message>"
```

The test mechanism, and one dead end:

- The refusals start an application of their own
  (`SpringApplicationBuilder` over a test configuration that binds
  `AttachmentProperties` alone) and assert on the captured start log.
  The full server was not used for them: with a bad cap its other beans
  (data source, Flyway) could fail first, in an order the test does not
  control. The highest cap runs the full server, Postgres included, and
  reads `/server/info`.
- First attempt passed the cap as a default property
  (`SpringApplicationBuilder.properties`). Every cap started: the
  `application.yml` on the classpath outranks default properties, so the
  shipped 10MB won. A debug print of the bound bean showed
  `maxBlobSize=10485760B`. The cap is now a command-line argument, which
  outranks `application.yml` as Compose's environment variable does.
  The KDoc on `startWith` says so.

Branch tip `de703ca5`. Suite: 223 tests on the base, 227 on the branch,
none failed.

Not run: the Risks' probe of a ~500MB blob through pgjdbc against a real
Postgres. The 500MB figure stays read from Postgres's documented limits.

## Review, 2026-10-18

Reviewer in its own worktree, detached at the tip `de703ca5` (base
`488d77c4`). Every run is `cd backend && ./gradlew test`, the whole
suite (doc/toolbox.md has no row for one class).

```yaml
runs:
  tip, --rerun-tasks:     227 tests, 0 failed
  mutation 2 (executor's, negative condition removed):
    227 tests, 1 failed: "a negative cap stops the server starting"
  mutation 3 (executor's, ceiling one byte higher):
    227 tests, 1 failed: "a cap one byte over the highest value stops
    the server starting"
  mutation 4 (executor's, "500MB" dropped from the message):
    227 tests, 3 failed: the three refusals
  own mutation, readLimit = toIntExact(maxBlobBytes) (one short):
    1 failed: AttachmentApiTest "an upload that lies about its length
    is refused all the same", expected 413 but was 400
  own probe, Compose's path (same run): the cap given only as the
    environment variable KEEPCLONE_ATTACHMENT_MAX_BLOB_SIZE, through a
    SystemEnvironmentPropertySource in place of the real one.
    4GB: the start throws and the log holds the refusal message.
    500KB: binds as 500KB over application.yml's 10MB. Both passed
  every probe edit reverted; git status clean after
criteria:
  - cap above the highest (4 GiB, 500MB + 1 byte) refuses the start,
    naming the setting and 500MB: shown. Tests and mutations 3, 4; the
    captured log reads "Failed to bind properties under
    'keepclone.attachment' ... Reason: IllegalArgumentException:
    keepclone.attachment.max-blob-size may not be negative or above
    500MB, ..."
  - negative cap refuses the same way: shown (mutation 2)
  - cap at 500MB starts the full server and /server/info answers
    524288000: shown (green on the tip; the class's own context)
  - uploads under the default and a lowered cap unchanged: shown. The
    1KB tests pass on the tip, and the own mutation proves they guard
    the read's count
  - README "Bounding one blob" states 500 MB, why, and the refused
    start: shown, lines 117-123
judged:
  production path: AttachmentProperties is bound by
    @ConfigurationPropertiesScan with constructor binding, so init runs
    whatever the source. The test's command-line path and Compose's
    environment variable go through the same binder and both outrank
    application.yml; the own probe ran the environment variable path
  500MB: Postgres holds at most 1 GB per value; hex output is 2N + 2
    characters inside one allocation under 1 GB, so the bound is about
    536,870,910 bytes; 500 MiB is 524,288,000. pgjdbc reads bytea as
    text until a statement is server-prepared, so the text bound is
    the one that applies. The KDoc states it exactly
  readCapped: the start check admits 0..524,288,000, so cap + 1 always
    fits an Int; toIntExact cannot throw for an admitted value
  rules: added lines are at most 80 characters; no mocking framework;
    nothing reads blob content beyond the existing digest
  boundaries: only the six files listed in 50-result.md change. Tomcat's
    swallow size, the 413 body and the declared-length refusal, the
    wire field, the digest check and BlobsRepository, and the 10MB
    default are untouched; nothing under core/ or mobile/
noticed:
  README line 119 and the start message say a blob above 500 MB could
    not be handed back. The real bound is about 512 MiB; 500 is the
    round figure under it, as the KDoc says. No reader acts wrongly on
    it, so it is not a finding
exit: accept
```
- 2026-10-18 lead: review round 1 at de703ca5, exit accept, 0 findings, reviewer ran its own probes (the Compose environment-variable path too). Rebased without conflict onto 79e74218: tip b0155835; ./gradlew test rerun by the lead (227 tests, 0 failed).
