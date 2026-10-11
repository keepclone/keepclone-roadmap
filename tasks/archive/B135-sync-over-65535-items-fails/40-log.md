# Log: B135

## Assumptions checked, at a9df9091

```yaml
in-colon-five-places:
  held: yes
  showed: >-
    grep "in (:" backend/src/main: SnapshotsRepository.kt 209, 275, 332,
    475 and DeviceCursorsRepository.kt 109 (forget).
callers:
  held: yes
  showed: >-
    grep of the four names: tombstonedRecordIds at SyncService.kt:207
    (refusedRecords), currentByRecordIds at :493 (fetchRecords),
    storageFiguresByRecordId at :320 (recordBytes) and :495,
    purge at :517 (purgeSnapshots).
api-test-client:
  held: yes, with a path the plan did not name
  showed: >-
    push, fetchRecords and purgeSnapshots are in
    backend/src/test/kotlin/com/keepclone/backend/support/ApiTestClient.kt.
driver-refusal-is-a-500:
  held: yes in production; MockMvc shows it differently
  showed: >-
    No @ExceptionHandler maps a DataAccessException (grep of
    ExceptionHandler( in src/main). Under MockMvc an unhandled exception
    is not turned into a 500: perform() rethrows it, so the red run
    fails with the exception rather than with a status.
persistence-page-has-no-bound-collection-section:
  held: yes
  showed: >-
    Headings of backend/doc/architecture/persistence.md: none about
    binding a list.
```

Also seen: the KDoc of `storageFiguresByRecordId` names
`[latestByRecordIds]`, a method that does not exist; the method is
`currentByRecordIds`. Folded in, since the change edits that KDoc's file.

## Red run, old statements, new tests

`./gradlew test` with `ManyRecordsApiTest` added and `SnapshotsRepository`
unchanged: 214 tests, 3 failed, all three new ones. Each failed with
`ServletException` caused by `DataIntegrityViolationException` caused by
`PSQLException: PreparedStatement can have at most 65,535 parameters.
Please consider using arrays, or splitting the query in several ones, or
using COPY. Given query has 65,538 parameters` (65,537 for the fetch).
The driver's message names the array fix itself. The push failed after
2.5 s, at the tombstone query, before storing anything.

## The storing push takes 25 minutes

The first version of the push test stored 65,536 well-formed records.
With the array binding it passed, but took 1,516.8 s of a 27-minute
suite (the suite was 5.5 minutes before). The bind limit is gone; what
is left is the push's per-record work in one transaction.

Not measured further. Unverified guess at the cause: each stored record
updates the same `accounts` row (`nextSeq`) and reads it again under
`for no key update` (`StorageCeiling.roomFor`), in one transaction, so
Postgres keeps every version of that row and each later read walks more
of them. The core's headers bound for a push is 10 s
(`core/crates/keepclone-sync/src/ports.rs`, `RequestBounds::default`),
so a phone gives up on such a push long before the 200 arrives.
Reported to the lead; not fixed here (`SyncService` is outside the
Boundaries, and veto row 5 left push paging out).

The plan's Risks leave how the pushed records are made cheap to the
executor, as long as the tombstone query sees them all. The push test
now sends 65,536 rows malformed by shape (a checkpoint with no
`pulled_through_seq`), one well-formed row and one row of a deleted
record. The tombstone query runs over every record the push names before
any shape check (`SyncService.refusedRecords`), so it still binds 65,538
ids; nothing malformed is stored, so the test is quick.

## Mutation

`tombstonedRecordIds` put back to `record_id in (:recordIds)` with the
list, the other three left as arrays: 214 tests, 1 failed, the push
test, with `PSQLException ... Given query has 65,539 parameters`. The
fetch and purge tests passed. This also shows the quick push test is red
against the old tombstone query. Restored afterwards.

## Rebase onto 2dbd33b5

At the lead's request, `git rebase 2dbd33b5`: no conflict, one commit,
new tip `d6cd23fd` (was `20d2cf9f`). The first `./gradlew test` afterwards
answered from Gradle's cache in 1 s, since no backend file changed. So
`./gradlew test --rerun-tasks` was run: 214 tests, 0 failed, BUILD
SUCCESSFUL in 1m 2s. `cairn arch check`: no findings.
- 2026-10-11 review round 1 at d6cd23fd: exit accept, 0 findings, no RFC. The reviewer ran its own probes; the classifier refused the --rerun-tasks form twice.
- 2026-10-11 lead rebased the branch onto main 8a53cd6b with no conflict; new tip 0119513b. Rerun in agent1: ./gradlew test BUILD SUCCESSFUL, cairn arch check no findings.
