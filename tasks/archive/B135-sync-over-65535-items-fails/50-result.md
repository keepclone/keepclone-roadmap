# Result: B135

## Commit

```text
fix(sync): answer a sync of more than 65,535 items instead of a 500

Four statements behind push, records:fetch and snapshots:purge bound a
request's list as one parameter per element. pgjdbc refuses a statement
with more than 65,535 parameters, so a device owing that many records
got a 500 on every pass. They now bind the list as one array and match
it with = any(...).

Closes B135
```

Committed on `fix/B135-sync-over-65535-items-fails` by the executor, as
the lead's brief allowed. Tip `d6cd23fd`, one commit on `2dbd33b5`. Steps the lead's brief took over from the
skill: `roady task start`, `roady task review` and the store commit.

## Summary

`SnapshotsRepository` binds the record ids or seqs of all four
request-sized statements (`currentByRecordIds`,
`storageFiguresByRecordId`, `tombstonedRecordIds`, `purge`) as one array
parameter, `= any(:name)`, instead of `in (:name)`, which `JdbcClient`
expands to one `?` per element. Nothing else in the statements changed:
same filters, same order, same `SUPERSEDED` filter, `purge`'s rail
unchanged. No wire change, no cap, `SyncService` and
`DeviceCursorsRepository` untouched. A trap section on
`backend/doc/architecture/persistence.md` says why.

Look first at the push finding under Follow-up: the 500 is gone, but a
push that really stores 65,536 records took 25 minutes in the test.

## Acceptance Criteria

```yaml
none-of-the-four-binds-one-parameter-per-element:
  evidence: >-
    grep "in (:" backend/src/main: at base, five places (the four and
    DeviceCursorsRepository.forget, 40-log.md); now only forget. The four
    read "= any(:recordIds)" or "= any(:seqs)" and pass toTypedArray().
    The red run's driver message gives the parameter count the old form
    produced: 65,537 and 65,538.
  showed: pass

push-of-65535-or-more-records-is-a-200:
  evidence: >-
    ManyRecordsApiTest "a push of more records than a statement can bind
    is answered": 65,538 distinct records in one push, through
    POST /sync/push against Postgres. 200; the one well-formed record
    stored; the record the account deleted refused record_deleted (the
    tombstone query found it among 65,538 ids); the 65,536 malformed rows
    refused pulled_through_seq_missing.
  can-fail: >-
    Red at base: ServletException caused by PSQLException "PreparedStatement
    can have at most 65,535 parameters ... Given query has 65,538
    parameters". Red again with only tombstonedRecordIds put back
    (65,539 parameters, 40-log.md "Mutation").
  showed: pass

fetch-of-65535-or-more-ids-is-a-200-with-rows-and-figures:
  evidence: >-
    "a fetch of more records than a statement can bind answers alike":
    65,536 ids, three of them held by the account (one with two versions,
    one deleted, one plain), spread at the start, middle and end. 200, and
    the JSON answer equals the answer to a fetch naming only those three:
    4 rows in log order and 3 figure entries.
  can-fail: "Red at base: PSQLException, 65,537 parameters."
  showed: pass

purge-of-65534-or-more-seqs-is-a-200-and-keeps-the-newest:
  evidence: >-
    "a purge of more seqs than a statement can bind keeps each newest":
    seqs 1 to 65,536, covering all three the account holds. 200,
    purged_count 1; a fetch afterwards returns the two newest versions
    and not the older one.
  can-fail: "Red at base: PSQLException, 65,538 parameters."
  showed: pass

persistence-page-says-why-an-array:
  evidence: >-
    New section "A list bound to `in (:name)` is one parameter per
    element, and a statement holds at most 65,535" with a trap block
    binding backend/src/main/kotlin/com/keepclone/backend/**.
    `cairn context .../sync/DeviceCursorsRepository.kt` now lists it
    under traps; at base the page had no such heading (40-log.md).
    `cairn arch check`: no findings.
  showed: pass
```

## Changes

```yaml
backend/src/main/kotlin/com/keepclone/backend/sync/SnapshotsRepository.kt: >-
  The four statements bind one array; the class KDoc says why. A KDoc
  link to a method that does not exist ([latestByRecordIds]) now names
  currentByRecordIds.
backend/src/test/kotlin/com/keepclone/backend/sync/ManyRecordsApiTest.kt: >-
  New. Three tests, one per endpoint, each sending 65,535 + 1 ids or
  more through MockMvc against Testcontainers Postgres.
backend/doc/architecture/persistence.md: >-
  The trap section. Also a missing blank line before the
  `pg_advisory_xact_lock` heading.
```

## Tests

```yaml
red-run:
  command: cd backend && ./gradlew test   # new tests, old statements
  result: 214 tests, 3 failed (the three new ones), BUILD FAILED in 5m 36s
  output: >-
    PSQLException: PreparedStatement can have at most 65,535 parameters.
    Please consider using arrays, or splitting the query in several ones,
    or using COPY. Given query has 65,538 parameters
mutation-run:
  change: tombstonedRecordIds back to in (:recordIds)
  result: 214 tests, 1 failed (the push test, 65,539 parameters)
final-run:
  command: cd backend && ./gradlew test
  result: 214 tests, 0 failed, 0 skipped; BUILD SUCCESSFUL in 1m 46s
  new-test-durations: push 2.4 s, fetch 0.6 s, purge 0.2 s
  existing: >-
    SyncApiTest's tombstone refusal, records:fetch and snapshots:purge
    tests pass unchanged (48 tests in the class).
cairn-arch-check: no findings
by-hand: none; the plan names no stack check (veto row 6)
```

## Documentation

- `backend/doc/architecture/persistence.md`: the trap section, beside
  the two pgjdbc sections.
- Left alone: `doc/architecture/wire-contract.md` (the wire did not
  change), no ADR (a driver fact, veto row 7).

## Follow-up

**A push that stores 65,536 records takes about 25 minutes.** The first
version of the push test stored 65,536 well-formed records. With the
array binding it passed with a 200, after 1,516.8 s; the whole suite went
from 5.5 to 27 minutes. A phone waits 10 s for a push's answer
(`core/crates/keepclone-sync/src/ports.rs`, `RequestBounds::default`,
`headers`), so a device owing that many records still never gets an ack:
the 500 is gone, the stuck sync is not. Cause not measured; the guess is
that each record updates and re-reads the same `accounts` row in one
transaction (`nextSeq`, `StorageCeiling.roomFor`), and each read walks
more old versions of that row. Fixing it touches `SyncService`, outside
this task's Boundaries, and veto row 5 left push paging out. Reported to
the lead with these facts; the push test now uses rows malformed by
shape so the suite stays quick (40-log.md).

## Noticed

- The storing version of the push test ran 1,516.8 s, over a minute;
  it is not in the final tree.
- A push that stores 65,536 records takes about 25 minutes (Follow-up);
  the lead filed it as its own task.

Accepted tip after the lead's rebase onto `8a53cd6b`: `0119513b` (the reviewed change, unchanged in content).
