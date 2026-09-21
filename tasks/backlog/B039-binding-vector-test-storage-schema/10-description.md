# Green the binding package's vector test against the current storage schema

# Abstract

A documented toolbox command is red on main: the binding package's
vector test pins the storage schema at 2, and storage has been at 5
since the later migrations landed.

# Context

`mobile/packages/keepclone_core/test/crypto_vectors_test.dart` holds
`const _schemaVersion = 2` and asserts it twice — once against
`storage.migrate()` and once against a reopened file's
`schemaVersion()`. `core/crates/keepclone-storage/src/migrations.rs`
derives `LATEST_VERSION` from `MIGRATIONS.len()`, and that array now
holds five steps.

`cd mobile/packages/keepclone_core && fvm flutter test` has its own row
in `doc/toolbox.md`, so it is a command the project says to run — and
it is red on `main`: 15 pass, 1 fails. A documented check that is known
to fail stops being a check, because the next real failure is
indistinguishable from this one.

The expectation is pinned by hand, which is why it went stale: every
migration added to the core silently breaks a Dart constant nobody
edits in the same pass.

## Open question

Whether the test should read the expected version from the core — so
the next migration cannot break it — or stay pinned deliberately as a
vector test, with the reason written beside it. A vector test that
follows whatever the code says proves less; a constant nobody maintains
proves nothing. Both are defensible and the task-taker picks one.

# Goal

`cd mobile/packages/keepclone_core && fvm flutter test` is green, and
the schema expectation either cannot go stale on the next migration or
says in writing why it is pinned.

# Acceptance Criteria

- `cd mobile/packages/keepclone_core && fvm flutter test` passes: 16 of
  16.
- The schema expectation is either derived from the core's own
  `LATEST_VERSION` through the binding, or pinned with a comment naming
  the reason and what has to be done when a migration is added.
- `cd mobile/packages/keepclone_core && fvm flutter analyze` is clean,
  and no other assertion in the file is relaxed to get there.

# Evidence

- `mobile/packages/keepclone_core/test/crypto_vectors_test.dart:18` —
  `const _schemaVersion = 2`; used at lines 237 and 242
- `core/crates/keepclone-storage/src/migrations.rs` — `MIGRATIONS` has
  five entries, and `LATEST_VERSION` is its length
- `doc/toolbox.md` — the row for
  `cd mobile/packages/keepclone_core && fvm flutter test`
- `F106`'s `50-result.md` — the task that brought the binding package's
  test suite into `mobile/`
