# D029 — result

## Commit

Committed on `doc/D029-sync-guide-page-matches-the-code` as `d666ebff`
(base `327f6ab2`), with the maintainer's permission passed on by the
v2.1 lead:

```text
doc(sync): make the sync code's guide page name every file it has

The page listed 20 of the crate's 27 modules, put the sync tables'
SQL in two migration steps where every step since has been sync's
too, and said no binding reaches the account, which the Flutter one
does through the facade's Session. It now names no step numbers, so
the next migration cannot make it false.

Closes D029
```

Steps the lead's brief took over: the branch and the commit (the lead
committed nothing; this session did, on its permission), `roady task
start` and `roady task review` (not run; the lead sets the status), and
committing this file and the log in the store (left uncommitted).

## Summary

The sync slice's page (`core/doc/slices/sync/sync.md`) now lists every
module of `keepclone-sync/src/`, says the sync tables' SQL is in
`keepclone-storage`'s list of steps without naming step numbers, names
the three modules that say what the columns mean, and says the Flutter
binding reaches the engine through the facade's `Session` while the
browser's does not. The registry's storage edge (`meta.yml`) drops its
step numbers the same way. V1 to V3 taken as the lead read them.

## Acceptance Criteria

| Criterion | Evidence | Shows |
|---|---|---|
| `sync.md` and `meta.yml` name no step numbers, still say the SQL is in `keepclone-storage`'s list under one `user_version` | `grep -n "000[0-9]"` over both files: no output. `sync.md:74-78` keeps "in `keepclone-storage`'s list of steps … so one `user_version` orders every table"; `meta.yml:26-28` "the sync tables `keepclone-storage`'s migrations create" | On the base, both files name "0002 and 0003" (next row) |
| `grep -rn "0002 and 0003" core/doc` finds nothing | Branch: no output. Base (`git grep … 5f247661 -- core/doc`): `meta.yml:27` and `sync.md:61` | The check fails on the base and passes here |
| The file list names every file under `keepclone-sync/src/` (`lib.rs` aside), each with what it holds, after `B182` | `grep -on "^src/[a-z_/]*\.rs" sync.md`: 27 entries; `find core/crates/keepclone-sync/src -type f`: 28 files, the extra one `lib.rs`. Each new entry checked against its module's doc; `fetch.rs` and `pass.rs` extended with `B182`'s refused delete and the delete step; `fork.rs` with its second case, a note deleted for good elsewhere (`fork.rs:11-15`, `deleted_elsewhere`) | Base page has 20 entries; `blobs.rs`, `transfer.rs`, `rejoin.rs`, `rebuild.rs`, `peer.rs`, `change_id.rs`, `error.rs` were missing |
| "What reaches it" names the Flutter binding through the facade, the browser's as not reaching it | `sync.md:90-92`; `core/bindings/flutter/src/actor.rs:49` uses `keepclone_core::Session`, and `session.rs` holds `NativeHttp`; `grep -rn "Session\|Account" core/bindings/wasm/src`: no output | Base said "No binding exposes the account yet (F099, F100)" |
| `cairn arch check` reports no new notice | `cairn arch check`: "no findings" | — |

## Changes

```yaml
core/doc/slices/sync/sync.md:
  - the file list: seven entries added beside their neighbours; fetch.rs
    and pass.rs entries name the refused delete and the delete step;
    fork.rs names the note deleted for good elsewhere
  - the tables paragraph: no step numbers; store.rs, blobs.rs and
    note_index.rs as the modules that say what the columns mean
  - "What reaches it": the Flutter binding through Session, the
    browser's not at all (F099)
core/doc/slices/sync/meta.yml:
  - the storage edge's why: no step numbers; nothing else in the file
```

## Tests

```yaml
cairn arch check: no findings
cairn adr check: no findings
cairn context (both files): ADR-0038 binds, no traps, D029 the only task
grep -rn "0002 and 0003" core/doc: no output
pre-commit hook: no findings (three checks)
cargo: not run; no Rust file changed (plan)
```

## Documentation

Updated: the two files above. Left alone, as the plan's Boundaries
say: `core/doc/architecture/sync.md` and `storage.md` (`B182`'s; their
step numbers are where steps are listed), every source file and code
comment.

## Follow-up

Noticed:
- `core/crates/keepclone-sync/src/pass.rs:60-64` narrates history in a
  code comment ("used to go out only when the note closed. A pass now
  brings …"). Outside this task's boundary (no code comments).
