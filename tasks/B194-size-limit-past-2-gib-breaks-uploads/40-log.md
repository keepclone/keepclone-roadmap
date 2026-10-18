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
