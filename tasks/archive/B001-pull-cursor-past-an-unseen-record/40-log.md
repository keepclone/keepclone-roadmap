# Execution Log

## 2026-08-06 — agent — context read, execution started

Read `00-meta.yml`, `10-description.md`, `20-prompt.md`, `30-plan.md`,
`doc/adr/0012-blind-append-only-log.md`, `doc/architecture.md`,
`backend/doc/architecture.md`, and the code the evidence names:
`SyncService.kt`, `ChangeLogStore.kt`, `SyncApiTest.kt`,
`support/ApiTestClient.kt`, `support/PostgresTest.kt`,
`tool/smoke_test.py`.

No dependencies (`depends_on: []`). Status moved `ready → in-progress`.

The diagnosis holds as written, and reading the two statements settles
which mechanism to use:

- **`maxSeq` reads `accounts.next_seq`**, the counter `push` increments
  under the advisory lock — not `max(seq)` over the log. So the mark is
  monotonic and unaffected by purges, which is what makes reading it
  *early* safe: under READ COMMITTED the value can only be stale, never
  ahead of the rows the later query returns.
- **Allocation order equals commit order** because of push's lock, so a
  committed `next_seq` of M means every row up to M is committed and
  visible. A row query issued after that read therefore cannot miss any
  sequence in `(cursor, M]`. A push that commits in between shows up in
  the page or stays above the mark; either way nothing is skipped.

That is the whole argument for the early read over taking
`pg_advisory_xact_lock` in `pull`: the lock would serialise the frequent
polling read against every write for no additional guarantee. Chose the
early read.

Test seam: the race lives between `pull`'s two reads, so a test needs a
hook exactly there. Plan is a hand-written `ChangeLogStore` subclass
(`@Primary`, kotlin-spring makes `@Repository` classes open) that runs a
registered action *after* the row query returns. The interleaved push has
to run on a thread of its own, or it would join the pull's thread-bound
transaction instead of committing beside it.

Next: write the failing test, confirm it fails against the current
implementation, then reorder the reads.

## 2026-08-06 — agent — the race reproduced, then closed

`PullCursorRaceTest` written first and run against the unchanged service.
Both cases failed for exactly the reason the finding names — the returned
cursor was `2` while `seq 2` had not been delivered:

```
Expecting actual:
  2L
to be less than:
  2L
```

Then reordered the two reads in `SyncService.pull` and both passed. The
final shape of the test was re-checked against the bug once more, by
swapping the two reads back: both cases fail again, so the test is pinned
to the ordering and not to something incidental.

Three things the code had to settle that the plan did not:

- **The partial-page branch takes `maxOf(lastDelivered, highWaterMark)`,
  not the mark alone.** A push that commits between the two reads can still
  make it into the page, and its row *was* delivered — clamping to the
  older mark would hand back a cursor below rows the caller already has and
  redeliver them on the next pull. Correct either way, wasteful one way.
- **The seam is a `@Primary` bean, not an overriding one.** Two beans of
  the same type coexist and `@Primary` picks the seam, so nothing needs
  `spring.main.allow-bean-definition-overriding`. `ChangeLogStore` is open
  because kotlin-spring opens `@Repository` classes.
- **Jackson 3 gives `JsonNode` its own `map(Function)`**, which shadows
  Kotlin's `Iterable.map` and returns a single value rather than a list —
  the node has to be read through `values()`. Noted at the call site; it is
  a compile error, not a silent one, so it does not need the architecture
  doc's trap list.

Next: documentation and the smoke check.

## 2026-08-06 — agent — validation

`./gradlew test`: **73 tests, 0 failures, 0 skipped**, including the two new
ones.

`tool/smoke_test.py` against the stack from `docker compose up --build -d`:
**49/49 checks passed**, including the added "the cursor stops at the last
snapshot delivered". The smoke test cannot force the interleaving from
outside the server, so it pins the observable half of the guarantee
deterministically rather than racing for the other half; the race itself
belongs to the Testcontainers test, which owns a seam.

Documentation: `backend/doc/architecture.md` gains the read order as a
fourth load-bearing detail, beside the advisory lock it is the read-side
counterpart to, and the API section's cursor bullet now names the limit the
ordering buys. `doc/architecture.md` at the root needed nothing: it
describes the cursor contract, which is unchanged — what changed is how the
backend keeps it. No ADR is affected; ADR-0012's reasoning about allocation
order is what the fix relies on rather than something it revises.

Status moved `in-progress → review`.
