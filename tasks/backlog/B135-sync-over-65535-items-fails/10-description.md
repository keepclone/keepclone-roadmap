# Stop a sync of more than 65,535 items failing on the server

# Abstract

Before storing a device's changes, the server asks the database which of
them are already deleted for good, passing one value per changed item (a
note, a label); the database driver takes at most 65,535 values in one
query, so a sync naming more items than that fails instead of being
answered. Nothing sends that many today, but a device sends everything
it owes at once, so the first sync of a very large account (a Keep
import, or a device with many local notes) is where it would hit. Two
older server queries, fetching notes and reading storage figures, have
the same limit.

# Context

Found in `B116`'s review, 2026-09-25. Low: nothing today pushes that
many records at once, but the client pushes everything owed as one
batch, so the first push of a large account — a Keep import (`F020`,
v3) or a device enrolled with many local notes — is where it lands.

## The queries, at f39b230

```yaml
backend/src/main/kotlin/com/keepclone/backend/sync/SnapshotsRepository.kt:
  324-340 tombstonedRecordIds: `record_id in (:recordIds)`, param
    recordIds.toList() (B116)
  201-215 currentByRecordIds: the same, behind POST /sync/records:fetch
    (SyncService.kt:458)
  265-285 per-record storage figures: the same
backend/src/main/kotlin/com/keepclone/backend/sync/SyncService.kt:
  194-195 refusedRecords: groups = request.snapshots.groupBy(recordId);
    tombstonedRecordIds(accountId, groups.keys)
core/crates/keepclone-sync/src/pass.rs:17 "10 push  one batch"
```

Spring's `JdbcClient` expands a collection parameter into one `?` per
element. No request-level cap on the number of snapshots in a push
was found (`@Size` appears only on the auth and account DTOs); the
body size is bounded only by Tomcat's settings.

`ADR-0001` is untouched: the queries read `record_id` and `deleted`,
never content.

## Open questions

- Fix all three sites here, or only `B116`'s and leave the older two
  to their own task? They are one pattern and one change.
- Whether a push should also carry a cap on its record count, answered
  with a refusal the client can split on — a larger change, and not
  needed once the bind limit is gone.

# Goal

A push, a records fetch and a storage read answer for any number of
record ids the request carries, with no bound set by the driver.

# Acceptance Criteria

- The three queries bind the ids as one array parameter
  (`record_id = any(:recordIds)`), or the ones left out are named in
  the result with the reason.
- An integration test pushes more distinct records than 65,535 (or
  calls the repository with that many ids) and gets an answer, and
  fails with the `in (...)` form.
- `cd backend && ./gradlew test` is clean.

# Evidence

- Source: `B116`'s review, 2026-09-25.
- `backend/src/main/kotlin/com/keepclone/backend/sync/SnapshotsRepository.kt:201-215, 265-285, 324-340`
  (at f39b230)
- `backend/src/main/kotlin/com/keepclone/backend/sync/SyncService.kt:194-195, 458`
- `core/crates/keepclone-sync/src/pass.rs:17`
