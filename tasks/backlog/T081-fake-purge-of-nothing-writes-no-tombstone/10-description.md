# Let the fake server purge nothing where nothing was stored, as the backend does

# Abstract

The fake server the core's sync tests run against answers a purge by
removing the record's rows and writing a tombstone, whether or not any
row was there. The backend returns early with `purged_count: 0` and
writes no tombstone when there was nothing to remove. Today the
difference is invisible; once `B116` makes a tombstone refuse a later
push, the fake refuses a push the real server stores.

# Context

Found in `B116`'s preparation, 2026-09-24, and filed there as a risk
("filed, not fixed here").

```yaml
at 0cddf6b:
  core/crates/keepclone-sync/tests/support/fake_server.rs:1048-1063
    fn purge: retain rows != record_id; last_seq += 1; push a
    tombstone row unconditionally; answer purged_count
  backend/src/main/kotlin/com/keepclone/backend/sync/SyncService.kt:
    402-413 purgeRecord:
      val removed = snapshots.deleteRecordVersions(...)
      if (removed == 0) return PurgeResponse(purgedCount = 0)   # 406
      snapshots.replaceTombstone(...)
B116 (ready), 30-plan.md:
  section 5 "The fake server" - the fake gains the tombstone refusal
  Risks: "The fake and the backend disagree on a purge of a record
  never stored (the fake writes a tombstone, the backend does not), so
  with the refusal the fake refuses a push the backend would store. No
  core flow pushes a record after purging one it never stored"
```

The fake is shared by `keepclone-sync`'s and `keepclone-core`'s tests,
and `B116`'s plan requires its tests to prove "the fake answers as the
backend does" - this is the one case where it will not.

# Goal

The fake server's purge answers as the backend's: no tombstone, and no
sequence number spent, where no version was stored.

# Acceptance Criteria

- A purge of a record the fake holds no row for writes no tombstone,
  takes no sequence number, and answers `purged_count: 0`.
- A test pins it: a push after a purge of nothing is stored, as the
  backend stores it.
- Every existing sync and core test still passes; one that relied on
  the tombstone is a finding named in the result.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- Source: `B116`'s preparation, 2026-09-24 (its `30-plan.md`, Risks).
- `core/crates/keepclone-sync/tests/support/fake_server.rs:1048-1063`
  (at 0cddf6b)
- `backend/src/main/kotlin/com/keepclone/backend/sync/SyncService.kt:402-413`
