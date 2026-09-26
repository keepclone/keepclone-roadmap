# T099 plan

## Analysis

```yaml
at 0607bb0f:
  mobile/packages/keepclone_core/test/crypto_vectors_test.dart:
    9-18:    one `///` block: lines 9-16 describe the whole test file
             (the library, KEEPCLONE_CORE_LIB, fails-not-skips); line 17
             describes the copy; line 18 `const _schemaVersion = 5;`.
             The block is attached to the constant, so it documents
             nothing else today
    233-247: 'a meta row survives closing and reopening the file':
             migrate() equals _schemaVersion (5), reopened
             schemaVersion() equals _schemaVersion; red since 0006
  core/bindings/flutter/src/api.rs:
    321 CoreStorage::migrate -> u32     "returns" the version it knows
    325 CoreStorage::schema_version -> u32   the file's user_version
    both already generated: lib/src/rust/api.dart:171 migrate(),
    :176 schemaVersion()
  core/crates/keepclone-storage/src/migrations.rs:
    170 LATEST_VERSION = MIGRATIONS.len() (8); apply() returns the
    constant (211), whatever the file reached
  doc/toolbox.md:636-655: the package row says the test "opens a
    database in a temporary file, migrates and reads a row back" -
    stays true after the change
  core/doc/architecture/bindings.md: the flutter yaml block (40-45)
    names build and test lines only; no prose on the storage case
the model: T091 (84607642) - the browser check reads schemaVersion()
  before and after migrate(): fresh 0, after = migrate()'s answer,
  reloaded worker finds that answer already there
```

## Implementation Strategy

Option (a), the default, vetoable: **read the version back through the
binding's existing `schemaVersion()`**, mirroring T091. The binding
already exports it, so no Rust, no codegen, no api.rs merge point.

What the storage test must prove, each claim against the file, none
against a number of its own:

```yaml
- a fresh file reads schema version 0 before migrate()
- migrate() answers a positive version
- the same handle's file reads that answer after migrate()
- the reopened file reads that same answer, with no migrate() call
- the meta row reads back; a key never set reads null   # unchanged
```

`migrate()`'s answer is the constant whatever the file reached, so the
file reads are what carry the claim; the "positive" check only rules
out an answer of 0 that would make the fresh and migrated reads agree
trivially.

Rejected on the way:

```yaml
b_add_export:  schemaVersion already crosses the bridge (api.rs:325);
               an export would duplicate it and pay the serial merge
               point on api.rs and both generated halves for nothing
c_migrate_only: comparing reopened.schemaVersion() with migrate()'s
               return alone drops the fresh-0 read, so a file already
               at the latest (a leftover, a wrong location) passes
               unseen; T091's hand-made failure is exactly that case
expose_LATEST_VERSION: a new binding export for a number the file
               already states; same cost as b, and it tests the
               constant, not the file
```

## Files to Modify

```yaml
mobile/packages/keepclone_core/test/crypto_vectors_test.dart:
  delete line 17 (the copy's comment) and line 18 (the constant);
  lines 9-16 stay as the file's description, attached to main() or as
  a library doc (`library;` under it), whichever analyze accepts clean
  the storage test's first case only, as the claims above
```

No other file. `doc/toolbox.md` and `bindings.md` stay true as written
and are not edited.

## Task Checklist

1. Build the host library and run the package test at the base; record
   the red run's output (expected: `5` against `8` in the reopen case)
   in `40-log.md`.
2. Remove `_schemaVersion` and line 17; keep lines 9-16 as the file's
   documentation.
3. Rewrite 'a meta row survives closing and reopening the file' to the
   claims in the strategy; the test name may stay.
4. Prove the new case can fail: by hand, migrate the fresh file before
   the first read (T091's move), see the fresh-0 claim go red, revert.
   Record it in the log.
5. Run the done gate at the tip.

## Boundaries

```yaml
- no Rust: core/crates/**, core/bindings/flutter/src/api.rs and the
  generated lib/src/rust/** untouched (api.rs and both halves are a
  serial merge point - bindings.md's trap; nothing here needs it)
- no storage change: migrations.rs, LATEST_VERSION, migrate()'s
  return value stay as they are
- the test file's other cases untouched: the vector groups, 'a call
  after close is refused as Closed', 'the binding names the VFS it
  opens on', setUpAll, _hostLibrary, _temporaryLocation, _remove
- no new schema number anywhere in the package's test/, not even as
  a lower bound
- no emulator: the test runs on the host against the .so
```

## Definition of done

The host library comes from the main checkout's cargo target
(`{keepclone}/keepclone/core/target`), which is warm;
the worktree has no `core/target`. Build it there at a commit whose
`core/` equals this task's base (no Rust changes here, so any such
commit gives the same library - the one present is from 2026-09-24,
stale), and name it with `KEEPCLONE_CORE_LIB`:

```sh
cd core && cargo build -p keepclone-flutter            # main checkout
cd mobile/packages/keepclone_core && KEEPCLONE_CORE_LIB={keepclone}/keepclone/core/target/debug/libkeepclone_flutter.so fvm flutter test   # all green; red at the base
cd mobile/packages/keepclone_core && fvm flutter analyze   # no issues
cd mobile/packages/keepclone_core && fvm dart format .     # 0 changed
grep -rn "_schemaVersion" mobile/packages/keepclone_core/test/   # nothing
grep -rn "equals([1-9])" mobile/packages/keepclone_core/test/    # nothing
git diff --stat core/ mobile/packages/keepclone_core/lib/   # empty
```

No `cargo fmt/clippy/test` and no codegen line: no Rust changes.

## Risks

```yaml
shared_target_moved: another session rebuilds the main checkout's
  target from different core/ sources between build and test; shows
  as an unrelated failure or a version other than 8 in the reopen
  case. Rebuild and rerun; the log names the commit it was built at
orphaned_doc_comment: deleting line 18 leaves 9-16 attached to main()
  or dangling; analyze flags a dangling doc comment
leftover_file: a file at the temporary location from an aborted run
  would read non-zero before migrate(); _temporaryLocation removes it
  first, which is what the fresh-0 claim relies on
```
