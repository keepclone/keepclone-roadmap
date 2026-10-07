# Bring the sync code's guide page back in line with the code

# Abstract

The page a developer opens to find their way into the core's sync code
(`core/doc/slices/sync/`) says the sync tables are created by database
migration steps 0002 and 0003, where steps 0002 to 0008 are all sync's,
and its list of the code's files misses seven of them. A reader who
trusts it does not find that code.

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

## Widened, 2026-09-27: the page's file list

Found in `T048`'s execution (its `50-result.md`, "Follow-up and
findings"): the file list at the head of the same page has drifted
from the crate. At `5bd312a6` `core/doc/slices/sync/sync.md:3-33`
lists 19 files; `core/crates/keepclone-sync/src/` also holds
`blobs.rs`, `transfer.rs`, `rejoin.rs`, `rebuild.rs`, `peer.rs`,
`change_id.rs` and `error.rs`, none named. `T048` adds `limits.rs` to
the list and leaves the rest, so this lands after it and describes
the list `T048` leaves. The same page, the same reader (the slice's
index into its crate), so a widening rather than a task of its own.

## Re-read at 484bc7cb, 2026-10-07

`T048` and `B158` have landed; nothing since fixed the page. The step
sentence is now `sync.md:60-62`, the registry's `meta.yml:26-28`; the
crate has steps 0002 to 0008, and `B182` (in progress) adds 0009. The
same seven files are missing from the list.

Folded in, same page: `sync.md:74-75` says "No binding exposes the
account yet (F099, F100)". The Flutter binding reaches the account
through the facade's `Session` (`core/bindings/flutter/src/actor.rs`);
the browser's binding does not (F099).

Lands after `B182`: it changes what `blobs.rs`, `fetch.rs`, `pass.rs`
and `checked.rs` hold, which the list describes.

# Goal

The sync slice's page and registry say where the sync tables' SQL lives
without a step list that the next migration makes false, and the page's
file list names every file the crate has. The page says truly which
binding reaches the engine.

# Acceptance Criteria

- `core/doc/slices/sync/sync.md` and `meta.yml` name no step numbers,
  and still say the SQL is in `keepclone-storage`'s list under one
  `user_version`.
- `grep -rn "0002 and 0003" core/doc` finds nothing.
- The page's file list names every file under
  `core/crates/keepclone-sync/src/` (`lib.rs` aside), each with what
  it holds, as the code stands after `B182`.
- "What reaches it" names the Flutter binding as reaching the engine
  through the facade, and the browser's binding as not reaching it.
- `cairn arch check` reports no new notice.

# Evidence

- `core/doc/slices/sync/sync.md:55-57`, `core/doc/slices/sync/meta.yml:26-28`,
  `core/crates/keepclone-storage/src/migrations.rs:17-124` (at d4517683)
- `B158`'s `50-result.md`, Documentation and Follow-up
- `T048`'s `50-result.md`, "Follow-up and findings";
  `core/doc/slices/sync/sync.md:3-33` against
  `core/crates/keepclone-sync/src/` at `5bd312a6`, 2026-09-27
- Depends on `T048`: it edits the same list
- Depends on `B182`: it changes the modules the list describes
- `core/bindings/flutter/src/actor.rs:49` (`keepclone_core::Session`);
  `core/bindings/wasm/src/` names no `Session` or `Account`, at
  484bc7cb
