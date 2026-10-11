# Plan: B135

## Open to veto

Prepared under a lead; the maintainer was not asked. Each row is a
default taken: what was chosen, what was rejected, and why.

```yaml
1-array-bind:
  chosen: >-
    Bind the ids or seqs as one array parameter:
    `record_id = any(:recordIds)`, `seq = any(:seqs)`.
  rejected: Split each statement into chunks below the bound.
  why: >-
    Chunks need a size constant, a loop and a merge, and
    `currentByRecordIds` would have to re-sort across chunks to keep
    log order. Postgres already plans `in (list)` as `= any(array)`,
    so the array form changes no query plan.
2-no-request-cap:
  chosen: No cap on how many records a push, fetch or purge names.
  rejected: >-
    Cap a push's record count, refused with a code the client splits
    on.
  why: >-
    It changes the wire contract on both sides (DTO,
    `wire-contract.md`, the core's push) for a bound that is gone once
    the array is bound.
3-all-four-sites:
  chosen: All four request-reachable statements, `purge` included.
  rejected: Only `tombstonedRecordIds`, the one B116 added.
  why: >-
    The other three give the same 500 on `records:fetch` and
    `snapshots:purge`. One file, one pattern.
4-forget-stays:
  chosen: "`DeviceCursorsRepository.forget` keeps `in (:deviceIds)`."
  rejected: Convert it too.
  why: >-
    No request reaches it. Its list is one page of the maintenance
    sweep, `keepclone.sync.maintenance-batch-size` (500).
5-no-push-paging:
  chosen: The core keeps sending its outbox as one push.
  rejected: The core sends its outbox in pages of a fixed size.
  why: >-
    A wire and core change. It would bound a body of tens of MB and
    one long server transaction, which is a different question from
    this failure; not taken here.
6-no-smoke-check:
  chosen: No `backend/tool/smoke_test.py` check.
  rejected: Add one.
  why: >-
    The bound is a driver fact, and the Testcontainers test proves it
    against real Postgres. A smoke check would send tens of MB to
    every stack it runs on.
7-trap-on-persistence-page:
  chosen: A trap section on `backend/doc/architecture/persistence.md`.
  rejected: An ADR, or a KDoc comment only.
  why: >-
    It is a fact about the driver, not a choice
    (`doc/architecture/traps/schema.yml`, `filter`). A comment reaches
    only whoever opens this file; a trap is listed by `cairn context`
    for every file under `sync/`.
8-tests-over-http:
  chosen: >-
    Tests drive the HTTP endpoints (MockMvc over real Postgres), in a
    new class in `backend/src/test/kotlin/com/keepclone/backend/sync/`.
  rejected: Call the repository with 65,535 ids.
  why: "`backend/CLAUDE.md`: drive the HTTP API, not services."
```

## Analysis

What the code does today, at 86f316a7:

- `SnapshotsRepository` (`backend/src/main/kotlin/com/keepclone/backend/sync/`)
  has four statements that take a list from a request as
  `in (:name)`: `currentByRecordIds` (201-218),
  `storageFiguresByRecordId` (264-286), `tombstonedRecordIds`
  (324-340) and `purge` (471-484).
- Spring's `JdbcClient` expands a named parameter holding an
  `Iterable` into one `?` per element (spring-jdbc 7.0.8,
  `NamedParameterUtils.substituteNamedParameters`). An array is not
  expanded; it is bound as one `?` and handed to the driver's
  `setObject`.
- pgjdbc's `PgPreparedStatement` refuses a statement with more than
  65,535 parameters, the limit of the Postgres wire protocol's 16-bit
  parameter count. Each of the four also binds `:accountId` (twice in
  `purge`), so the first failing size is 65,535 record ids or 65,534
  seqs.
- Callers: `SyncService.refusedRecords` (206-207) asks
  `tombstonedRecordIds` once per push with every distinct record id;
  `SyncService.fetchRecords` (493-495) passes `request.recordIds` to
  the first two; `SyncService.recordBytes` (318-321) calls
  `storageFiguresByRecordId` with one id; `purgeSnapshots` (517) passes
  `request.seqs` to `purge`.
- No `@ExceptionHandler` maps a `DataAccessException`, so the
  driver's refusal reaches the client as a 500. The core reads a 500
  as `ServerUnavailable` and ends the pass
  (`core/crates/keepclone-sync/src/http.rs:159`); the next pass sends
  the same outbox again.
- Postgres column types (`V1__init.sql`): `record_id varchar(64)`,
  `seq bigint`.

## Implementation Strategy

Rewrite the four `where` clauses to compare against one array
parameter and bind the list as an array (a `String` array for record
ids, a `Long` array for seqs). Everything else in each statement stays:
the `account_id` filter, `SUPERSEDED`, `order by s.seq`, `group by`,
`deleted = true`, and `purge`'s rail (`seq not in (select max(seq) ...
group by record_id)`, a subquery and not a bound list). The early
return on an empty list stays.

Then add the trap section to `persistence.md`, beside the two pgjdbc
sections already there, binding
`backend/src/main/kotlin/com/keepclone/backend/**`. Its heading states
the claim (a collection bound to `in (:name)` becomes one parameter per
element, and pgjdbc refuses a statement over 65,535); its prose says to
bind an array with `= any(:name)` instead.

Rejected on the way: see the veto table, rows 1, 2 and 5.

## Files to Modify

```yaml
backend/src/main/kotlin/com/keepclone/backend/sync/SnapshotsRepository.kt:
  the four statements and their .param calls; KDoc where a reason
  belongs (why an array), no narration of the change
backend/src/test/kotlin/com/keepclone/backend/sync/<new>ApiTest.kt:
  the tests below, named after the behaviour
backend/doc/architecture/persistence.md:
  the trap section
```

## Task Checklist

1. Check the assumptions below against the tree; a broken one is a
   line in `40-log.md`.
2. Write the tests first and see each fail on the current `in (...)`
   form; record the failure (status and exception) in the log.
3. Change the four statements.
4. See the new tests pass and the whole backend suite pass.
5. Show each new test is sensitive: put one site back to `in (...)`
   and see its test fail. The executor picks the mutation.
6. Add the trap section; run `cairn arch check`.
7. Write `50-result.md`.

Claims the tests must prove (the mechanism is the executor's):

- A push naming 65,535 or more distinct records is answered with a 200
  rather than a 500.
- A records fetch naming 65,535 or more ids is answered with a 200,
  and the rows and storage figures of the records the account holds
  among those ids come back, as they do for a small fetch.
- A purge naming 65,534 or more seqs is answered with a 200, drops a
  named version that is not its record's newest, and keeps the newest.
- The existing tests of the tombstone refusal, `records:fetch` and
  `snapshots:purge` in `SyncApiTest` still pass, which is what shows
  the small-request answer did not change.

## Boundaries

- **Do not change the wire contract.** `sync/dto/SyncDtos.kt`,
  `SyncController.kt`, `doc/architecture/wire-contract.md` and
  everything under `core/` and `mobile/` stay as they are. A change
  there is a signal to the lead, not part of this task.
- **Do not add a request cap or validation** on the size of
  `snapshots`, `record_ids` or `seqs` (veto row 2).
- **Do not change what the four statements answer.** Same rows, same
  order (`order by s.seq`), the same `SUPERSEDED` filter, and `purge`'s
  rail unchanged. The rail is what stops a client deleting a note's
  only content (`backend/CLAUDE.md`).
- **Do not touch `SyncService`.** The refusal order (shape, tombstone,
  position, room) and the request-order walk are ADR-0028 and ADR-0012
  ground; this task changes how one query binds, not when it runs.
- **No migration, column or index.** The existing
  `(account_id, record_id)` index serves `= any(...)` as it serves
  `in (...)`.
- **Never read `content_json`** (ADR-0001). The statements read
  `record_id`, `seq`, `deleted`, `kind` and `content_bytes` today.
- **`DeviceCursorsRepository` stays as it is** (veto row 4).
- **`frontend/` is frozen**; it is not touched.

## Definition of done

Product checks the paths imply (`doc/toolbox.md`):

```bash
cd backend && ./gradlew test
cairn arch check
```

Assumptions about the current tree, for the executor to check first:

- `in (:` appears in `backend/src/main` at exactly five places: the
  four in `SnapshotsRepository.kt` and `DeviceCursorsRepository.forget`.
- `tombstonedRecordIds` is called only from
  `SyncService.refusedRecords`; `currentByRecordIds` only from
  `fetchRecords`; `storageFiguresByRecordId` from `fetchRecords` and
  `recordBytes`; `purge` only from `purgeSnapshots`.
- `ApiTestClient` already has `push(token, body)`,
  `fetchRecords(token, recordIds)` and `purgeSnapshots(token, seqs)`.
- Today the driver's refusal reaches the client as a 500, not as a
  mapped error code.
- `persistence.md` has no section yet about bound collections.

## Risks

- **A push storing 65,535 records is slow.** Each record costs several
  statements in one transaction (`findSeq`, `nextSeq`, the insert, the
  room check). The test's duration in the Gradle report shows it. The
  claim is the 200; how the pushed records are made cheap is the
  executor's choice, so long as the push's tombstone query is the one
  that sees them all.
- **Array binding.** pgjdbc binds a Java `String[]` and `Long[]` as
  arrays through `setObject`; if the type it picks cannot be compared
  to `varchar(64)` or `bigint`, the statement fails on the first test
  run, visibly. A type cast in SQL or an explicit array value is the
  fix, inside this file.
- **A second bound behind the first.** MockMvc skips Tomcat, but the
  request still passes through Jackson 3's read constraints. If a large
  body is refused there, that is a different limit: report it in the
  result and to the lead rather than raising a setting silently.
- **Query plans.** Postgres turns `in (list)` into `= any(array)`
  itself, so no plan should change; a slower existing test would be
  the sign one did.
