# Name the migrations that make the sync tables truly in the sync slice

# Abstract

The sync slice's page and its registry say the sync tables are steps
0002 and 0003 of `keepclone-storage`'s migration list. That has been
false since step 0004: every step from 0002 to 0007 at d4517683 is
`keepclone-sync`'s, and `B158` adds 0008.

# Context

Found in `B158`'s execution (its `50-result.md`: "Left alone:
`core/doc/slices/sync/sync.md` still says the sync tables are 'steps
0002 and 0003' (stale before this task, and not in its plan)").

```yaml
core/doc/slices/sync/sync.md:55-57:
  "Their SQL is steps 0002 and 0003 of `keepclone-storage`'s list, so
   one `user_version` orders every table the core has"
core/doc/slices/sync/meta.yml:26-28 (the storage edge's why):
  "the sync tables migrations 0002 and 0003 create"
core/crates/keepclone-storage/src/migrations.rs (d4517683):
  17 0002 sync_records; 66 0003; 83 0004 (a record's cut); 90 0005
  (blobs); 110 0006 (sync_waiting); 124 0007 (the note index) — each
  comment names keepclone-sync
B158 (fix/B158-forget-on-rejoin-what-the-account-deleted),
  migrations.rs:161 "0008: a note a rejoin owes a verdict on"
```

A list of step numbers goes stale with every migration. The sentence's
claim — the SQL lives in the storage crate so one `user_version` orders
every table — needs no numbers.

Not folded into `D026` (ADR-0028's wording) or `D027` (the root docs'
stale lines): other files, other readers.

# Goal

The sync slice's page and registry say where the sync tables' SQL lives
without a step list that the next migration makes false.

# Acceptance Criteria

- `core/doc/slices/sync/sync.md` and `meta.yml` name no step numbers
  (or every step, if the executor argues for a list), and still say the
  SQL is in `keepclone-storage`'s list under one `user_version`.
- `grep -rn "0002 and 0003" core/doc` finds nothing.
- `cairn arch check` reports no new notice.

# Evidence

- `core/doc/slices/sync/sync.md:55-57`, `core/doc/slices/sync/meta.yml:26-28`,
  `core/crates/keepclone-storage/src/migrations.rs:17-124` (at d4517683)
- `B158`'s `50-result.md`, Documentation and Follow-up
