# T099 result

## Commit

Committed on `test/T099-package-storage-test-reads-the-schema-version`
as 38c6db51, on 0607bb0f:

```text
test(mobile): let the package's storage test read the schema version

The binding package's host test kept its own copy of the storage
crate's latest schema version, 5, and migrations 0006 to 0008 left it
behind: the storage case failed at main (5 against 8), so the package's
test row in the toolbox was a red gate.

The case now reads the file through the binding's schemaVersion(): a
fresh file reads 0, migrate() answers a positive version, the file
reads that answer after it and the reopened file reads it without
migrating. No schema number is left to fall behind, as T091 did for
the browser check.

Closes T099
```

## Summary

The package's storage test holds no schema number. "a meta row survives
closing and reopening the file" now claims, against the file through
the binding's existing `schemaVersion()`: a fresh file reads 0;
`migrate()` answers a positive version; the same file reads that answer
after it; the reopened file reads it without migrating; the meta row
reads back and a key never set reads null.

## Changes

```yaml
mobile/packages/keepclone_core/test/crypto_vectors_test.dart:
  - _schemaVersion and its comment removed; the file's description
    comment now documents main()
  - the storage case's first test reads schemaVersion() before and
    after migrate() and on the reopened file
```

`git diff --stat 0607bb0f` shows that one file; `core/` and
`mobile/packages/keepclone_core/lib/` are untouched.

## Tests

Host library: `cd core && cargo build -p keepclone-flutter` with
`CARGO_TARGET_DIR={keepclone}/agent2/core/target`, built
from this worktree's `core/` (identical to the base's), named with
`KEEPCLONE_CORE_LIB`.

```yaml
base_0607bb0f:
  fvm flutter test: "+18 -1: Some tests failed." -
    storage case, line 237, Expected equals <5>, Actual <8>
hand_made_failure:
  change: migrate() before the first schemaVersion() read (reverted)
  result: "+18 -1" - line 235, Expected equals <0>, Actual <8>
tip_38c6db51:
  fvm flutter test: "+19: All tests passed!"
  fvm flutter analyze: "No issues found!"
  fvm dart format .: "Formatted 11 files (0 changed)"
  grep -rn _schemaVersion test/: nothing
  grep -rn "equals([1-9])" test/: nothing
  git diff --stat core/ lib/: empty
```

No device step: the test runs on the host.

## Documentation

`doc/toolbox.md`'s package row ("opens a database in a temporary file,
migrates and reads a row back") and `core/doc/architecture/bindings.md`
stay true and are unedited.

## Findings to file

None.

## Follow-up

None.
