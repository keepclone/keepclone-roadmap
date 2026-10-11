# Stop a sync of more than 65,535 items failing on the server

# Abstract

Four server queries pass one database parameter per item a request
names, and the database driver refuses a statement with more than
65,535 parameters, so the request is answered with a 500. A device
pushes everything it owes as one request, so a person whose device owes
65,535 or more notes at once (a Keep import, a device enrolled with many
local notes) sees sync stop for good: every pass ends as "server
unavailable" and nothing from that device ever arrives.

# Context

Found in `B116`'s review, 2026-09-25. No phone sends that many today in
practice, but nothing on either side bounds it.

## Where the number comes from

The Postgres wire protocol counts a statement's parameters in an
unsigned 16-bit field, so 65,535 is its maximum. The driver, pgjdbc
(`org.postgresql:postgresql`, its version from Spring Boot's dependency
management; 42.7.11 was read), refuses a larger statement before
sending it: `PgPreparedStatement`
throws "PreparedStatement can have at most 65,535 parameters", read in
the driver's bytecode and not yet reproduced. Spring's `JdbcClient`
(spring-jdbc 7.0.8) turns a named parameter holding a collection into
one `?` per element; an array it binds as a single `?`.

## The queries, at 86f316a7

```yaml
backend/src/main/kotlin/com/keepclone/backend/sync/SnapshotsRepository.kt:
  201-218 currentByRecordIds: record_id in (:recordIds), plus :accountId
  264-286 storageFiguresByRecordId: the same
  324-340 tombstonedRecordIds: the same
  471-484 purge: seq in (:seqs), plus :accountId twice
backend/src/main/kotlin/com/keepclone/backend/sync/SyncService.kt:
  206-207 push: groups by record_id, asks tombstonedRecordIds once
  493-495 POST /sync/records:fetch: the first two, with the ids as sent
  517     POST /sync/snapshots:purge: purge, with the seqs as sent
```

So a push fails at 65,535 distinct records (65,536 parameters with the
account), a fetch at 65,535 ids, a purge at 65,534 seqs. Rows of one
record count once in a push. The answer is a 500, which the core reads
as "server unavailable" and retries every pass
(`core/crates/keepclone-sync/src/http.rs:159`).

## Whether a phone can hit it

- **Push:** yes, in principle. The core sends its whole unsent outbox
  as one request with no page size (`push.rs`, `send_queued` and
  `deliver`; `pass.rs` step 10). It needs 65,535 distinct records owed
  at once; at the 512-byte padding floor that is a body of about 60 MB.
- **Fetch:** not in practice. The core names only the records a fork
  reset and the records whose delete was refused (`fetch.rs`).
- **Purge by seq:** no. The core never calls `snapshots:purge`; the
  endpoint stays in the API and has the same bound.

No request-level cap on the number of snapshots exists (`@Size` appears
only on the auth and account DTOs), and Tomcat bounds no JSON body.

`ADR-0001` is untouched: the queries read `record_id`, `seq`,
`deleted` and `content_bytes`, never content.

Decided (open to veto in `30-plan.md`):

- All four request-reachable sites are fixed here, `purge` included: one
  pattern, one file, one change.
- No cap on a push's record count and no page size on the wire: once
  the bind limit is gone the server answers any count, and a cap would
  change the wire contract on both sides.
- `DeviceCursorsRepository.forget` keeps its `in (:deviceIds)`: its list
  is one page of the maintenance sweep (`maintenance-batch-size`, 500),
  never a request.

# Goal

A push, a records fetch and a purge by seq answer for any number of
record ids or seqs the request carries, with no bound set by the
driver, and the same answer they give today for a small request.

# Acceptance Criteria

- None of the four queries binds a collection as one parameter per
  element; each binds the ids or seqs as one parameter.
- A push naming 65,535 or more distinct records is answered with a 200.
- A records fetch naming 65,535 or more ids is answered with a 200
  carrying the rows and figures of the records the account holds among
  them.
- A purge naming 65,534 or more seqs is answered with a 200, drops the
  named versions and still keeps each record's newest one.
- The backend's persistence page says why a collection is bound as an
  array, where the next person writing such a query will be shown it.

# Evidence

- Source: `B116`'s review, 2026-09-25.
- At 86f316a7, under `backend/src/main/kotlin/com/keepclone/backend/sync/`:
  `SnapshotsRepository.kt:201-218, 264-286, 324-340, 471-484` and
  `SyncService.kt:206-207, 493-495, 517`
- `core/crates/keepclone-sync/src/push.rs` (`send_queued`, `deliver`),
  `core/crates/keepclone-sync/src/http.rs:159`
- pgjdbc 42.7.11: `PgPreparedStatement` and `PGStream.sendInteger2`
  (bound 65535), read with `javap`.
