# D029 — plan

Prepared 2026-10-07 against `main` at 484bc7cb, under a lead; the
maintainer was away. Still needed: nothing since `T048` and `B158`
fixed the page. **Execute only after `B182` is on `main`.**

## Open to veto

| # | Default taken | Why | The alternative |
|---|---|---|---|
| V1 | Name no step numbers; say the SQL is in `keepclone-storage`'s list of steps and which modules say what the columns mean. | `B182` adds 0009 now; any list goes stale with the next step. The claim (one `user_version` orders every table) needs no number. `core/doc/architecture/storage.md` is where steps are listed. | List 0002 to 0009: complete today, wrong at the next migration. |
| V2 | Fold in `sync.md:74-75` ("No binding exposes the account yet"). | Same page, same reader; false since the Flutter binding opens a `Session`. | File it apart: a task for one sentence. |
| V3 | Add the seven files and correct an existing entry only where it is false after `B182`; no restyling. | The AC asks for completeness, not a rewrite. | Rewrite every entry from its module doc: more churn, same reader value. |

## Analysis

```yaml
core/doc/slices/sync/sync.md (484bc7cb):
  3-35:   the file list; missing blobs.rs, change_id.rs, error.rs,
          peer.rs, rebuild.rs, rejoin.rs, transfer.rs
  60-62:  "Their SQL is steps 0002 and 0003 of keepclone-storage's
          list, so one user_version orders every table the core has;
          what every column means is src/store.rs."
  72-76:  "No binding exposes the account yet (F099, F100)."
core/doc/slices/sync/meta.yml:26-28: the storage edge's why, "the sync
  tables migrations 0002 and 0003 create"
core/crates/keepclone-storage/src/migrations.rs: 0002-0008 each name
  keepclone-sync; B182 adds 0009
column meanings: store.rs, blobs.rs and note_index.rs each say in
  their module doc that what their columns mean is there
```

What `B182` changes that the list describes (its `30-plan.md`, Files
to Modify): `blobs.rs` (picture deletes that wait on a record's
delete), `fetch.rs` (a deleted note fetched back), `pass.rs` (the
delete step's three answers), `checked.rs` (the tombstone through one
function). It adds no source file.

## Implementation Strategy

Draft text; the executor checks each against the code after `B182`.

`sync.md:60-62`:

> **The tables are this crate's, the migration is not.** Their SQL is
> in `keepclone-storage`'s list of steps, each naming the crate it
> serves, so one `user_version` orders every table the core has; what
> every column means is the module that reads it (`src/store.rs`,
> `src/blobs.rs`, `src/note_index.rs`).

`meta.yml`, the storage edge's `why`:

> `Storage::transaction`, inside which the engine reads and writes the
> sync tables `keepclone-storage`'s migrations create, and the
> `rusqlite` the storage crate re-exports.

`sync.md:74-75`, in place of "No binding exposes the account yet (F099,
F100).":

> The Flutter binding reaches it only through the facade's `Session`;
> the browser's binding does not reach it (F099).

The file list, entries to add in the list's order and style (one line
or two, from each module's `//!` doc):

```text
src/blobs.rs     a note's pictures as this device holds them: rows,
                 bytes, the deletes owed the server
src/transfer.rs  the pictures' transfer beside the record flush: the
                 free, the uploads, the downloads
src/rejoin.rs    a device coming back to an account it still holds
src/rebuild.rs   an account record rebuilt on a cut (ADR-0040)
src/peer.rs      the CRDT peer id, one per account per device
src/change_id.rs a random v4 id: a change id or a new record's id
src/error.rs     SyncError: what stops the engine, not what it expects
```

## Files to Modify

```yaml
core/doc/slices/sync/sync.md: the file list, the tables paragraph,
  "What reaches it"
core/doc/slices/sync/meta.yml: the storage edge's why (prose only)
```

## Task Checklist

1. Confirm `B182` is on `main`; rebase onto it.
2. Check the assumptions below.
3. Add the seven entries; re-read each existing entry against its
   module and correct only what is false (V3), `B182`'s four modules
   first.
4. Replace the tables paragraph and the registry's `why`.
5. Replace the binding sentence.
6. Grep the diff for history words ("no longer", "used to", "now",
   "was") and for step numbers.
7. Run the Definition of done.

## Boundaries

- Only `core/doc/slices/sync/sync.md` and `meta.yml`. In `meta.yml`
  only the storage edge's `why`: no `owns`, `may_depend_on`, `via` or
  `approved_exceptions` change.
- Not `core/doc/architecture/sync.md` nor `storage.md`: `B182` adds
  step 0009 there and owns those sentences; their step numbers are
  right where they are.
- No source file, no migration, no comment in code.
- `B182` changes none of this page's sentences; `D029` changes none of
  `B182`'s files. `D030` (ADR-0013) and `D035` (a test comment) touch
  no file in common with this task.

## Definition of done

```sh
cairn arch check
cairn adr check
cairn context core/doc/slices/sync/sync.md
cairn context core/doc/slices/sync/meta.yml
grep -rn "0002 and 0003" core/doc
```

No cargo check: no Rust file changes.

Assumptions about the tree (after `B182`):

- `core/crates/keepclone-sync/src/` holds the 27 `.rs` files it holds at
  484bc7cb plus `http/native.rs`, and no new one.
- `store.rs`, `blobs.rs` and `note_index.rs` are the modules whose
  docs say what their tables' columns mean.
- `core/bindings/wasm/src/` names no `Session` or `Account`.

## Risks

- `B182` lands with a new module or moves a table's meaning: the list
  or the column sentence would be short. Step 2 shows it.
