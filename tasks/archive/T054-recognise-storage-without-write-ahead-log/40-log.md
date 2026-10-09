# Log

## Preparation

- The description first put the kind on `CoreStorageErrorKind` only.
  The app never opens the `CoreStorage` handle; only the Dart
  package's own test does. The app's path is `start`, through
  `actor::open`, which throws `CoreUnavailable`. So the kind goes on
  `CoreUnavailableKind` as well.
- What SQLite does when storage cannot hold the log, probed with the
  host's SQLite 3.37 through Python, outside the checkout:
  `PRAGMA journal_mode = WAL` answered `delete` under the `unix-none`
  and `unix-dotfile` VFSes (no shared memory) and for the unnamed
  location. It raised "attempt to write a readonly database" for a
  file in a read-only directory, and "unable to open database file"
  for a new file there. A read-only directory is therefore not a way
  to make this refusal; it is a different failure.

## Execution

Branch `fix/T054-recognise-storage-without-write-ahead-log`, cut from
`9436ff80` in the agent2 slot. The lead set `in-progress` and takes
over `roady task review` and the store's commit.

Plan assumptions, checked at `9436ff80` by grep over `core/`,
`mobile/lib`, `mobile/test` and the package's test:

- `JournalModeRefused` is matched only in the facade's `storage.rs`
  and the storage crate: held.
- The facade's `StorageError` is matched exhaustively only in
  `api.rs`'s `From`: held. `account.rs`, `device.rs` and
  `enrolment.rs` wrap it with `#[from]`; the facade's own test matches
  `Database(_)` with `matches!`, which a new variant does not break.
- No Dart outside the generated package switches on either kind enum:
  held. `mobile/test` constructs `CoreUnavailableKind` values only.
- `Storage::open("")` answers `JournalModeRefused { "delete" }`: held;
  the storage crate's test of it passes on this branch, whose storage
  crate is the base's.

Decisions inside the plan:

- The stand-in is `""` (veto row 5's default); `?vfs=unix-none` was
  not needed.
- `actor::open` maps `Storage::open`'s error through a new
  `CoreUnavailable::storage_refused`; `Session::new` and the runtime
  keep `cannot_open`. A database ahead of this build is refused inside
  `Session::new`'s migration, so it stays `CannotOpen` by that path.
- The binding crate has no SQLite of its own, so the schema-ahead test
  writes `user_version` into the file's header (offset 60) after a
  clean close, rather than adding `rusqlite` as a dev dependency.
- The handle's claim is tested twice: a Rust integration test
  (`tests/storage_handle.rs`, runs in `cargo test`) and one Dart test
  in the package, which is what proves the generated Dart enum.

How the new tests were shown to fail: the facade's mapping was put
back to folding the refusal into `Database`, as on the base. The
facade test, the actor's start test and the handle test failed
(`left: CannotOpen` / `left: Database`, `right: JournalModeRefused`).
Then `storage_refused` was made to answer `JournalModeRefused` for
every cause: the missing-directory test failed (`left:
JournalModeRefused, right: CannotOpen`). Both mutations were undone
before the final runs.

Committed on the branch as `fc74e6a2`, with the lead's permission.

After review: rebased onto `a84dd2ea` (D015) with no conflict; branch
tip `cd05812c`. Every check was rerun on it and is clean; regenerating
changed nothing.

Rebased again onto `fee5867e` (D031) with no conflict; branch tip
`d2f62a40`. Every check was rerun on it and is clean; regenerating
changed nothing.

- 2026-10-10 lead: review round 1 at fc74e6a2, exit accept, 0 blocking findings, 2 nits and 1 observation (in the result's Noticed), no RFC; the reviewer ran every probe itself and wrote nothing in the store. Reviewed in slot agent2 detached at the tip. Then rebased by the executor onto a84dd2ea and again onto fee5867e, both with no conflict and every suite rerun; no new review. Accepted at d2f62a40.
