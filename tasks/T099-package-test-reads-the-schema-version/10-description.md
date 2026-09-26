# Let the binding package's storage test read the schema version, not a copy of it

# Abstract

The binding package's host test keeps its own copy of the storage
crate's latest schema version, `_schemaVersion = 5`. Migrations 0006 to
0008 moved `LATEST_VERSION` to 8 and left the copy behind, so the test
"a meta row survives closing and reopening the file" fails at main.
The package's test row in `doc/toolbox.md` is a shipped gate, so the
gate is red. `T091` removed the same drift from the browser check.

# Context

Found by the lead on 2026-09-26. A red gate at main is version 1's
(v2.0), and cheap.

```yaml
at 0607bb0f:
  mobile/packages/keepclone_core/test/crypto_vectors_test.dart:17-18
    /// keepclone-storage's `LATEST_VERSION`: a migration step moves both.
    const _schemaVersion = 5;
  :233-247 group('storage') 'a meta row survives closing and reopening
    the file': migrate() equals _schemaVersion; reopened.schemaVersion()
    equals _schemaVersion
  core/crates/keepclone-storage/src/migrations.rs:10-170
    MIGRATIONS 0001..0008; LATEST_VERSION = MIGRATIONS.len() = 8
  core/bindings/flutter/src/api.rs:325 CoreStorage::schema_version
    (the file's user_version), generated as schemaVersion() in
    mobile/packages/keepclone_core/lib/src/rust/api.dart:176
  doc/toolbox.md:631-655 '### cd mobile/packages/keepclone_core &&
    fvm flutter test': "opens a database in a temporary file, migrates
    and reads a row back"
the model:
  T091 (done): check.mjs held SCHEMA_VERSION, which fell behind twice;
    it now reads the file's schemaVersion() before and after migrate()
    and requires a fresh store to reach migrate()'s answer and a
    reopened one to find it there. No schema number left to drift
```

The copy's comment ("a migration step moves both") is the rule that
was not followed twice; the fix is to have nothing to move. The
binding already exports `schemaVersion()`, so the fix is the test
alone; `migrate()`'s answer is the constant whatever the file
reached, which is why the file is read, not the answer compared.

# Goal

The package's storage test holds no schema number: a fresh file reads
0, reaches what `migrate()` answers, and a reopened file reads that
same answer, so no migration step can leave the test behind.

# Acceptance Criteria

- `_schemaVersion` and its comment are gone; no schema number is left
  in `mobile/packages/keepclone_core/test/`. The file's description
  (the comment lines above the constant) stays.
- The storage test checks, through the binding's existing
  `schemaVersion()`: a fresh file reads 0; `migrate()` answers a
  positive number; the same file reads that answer after it; the
  reopened file reads that answer without migrating; the meta row
  reads back.
- The new case is shown able to fail: a file migrated before the
  first read turns it red (by hand, reverted).
- The run before the change is shown red with its output, and after
  it green: `cd core && cargo build -p keepclone-flutter`, then
  `cd mobile/packages/keepclone_core && fvm flutter test`, analyze and
  format clean.
- No Rust and no generated Dart changes; `doc/toolbox.md`'s package
  row still describes the test truly, unedited.

# Evidence

- `mobile/packages/keepclone_core/test/crypto_vectors_test.dart:17-18,
  233-247`
- `core/crates/keepclone-storage/src/migrations.rs:10-170`
- `doc/toolbox.md:631-655`
- `T091`'s `50-result.md` (the browser check's same drift, and its fix)
