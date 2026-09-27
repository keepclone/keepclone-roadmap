# Let the binding's test database use the removal guard the core's tests share

# Abstract

`T090` gave every core test database one guard that removes its file
when the test is done; the binding's unit test keeps a copy of its own,
the twelfth, which is how the eleven drifted in the first place.

# Context

Found in `T090`'s execution, 2026-09-27 (its `50-result.md`,
Follow-up: "`core/bindings/flutter/src/actor.rs`'s `Database` is a
twelfth copy of the same removal; the Boundaries kept the binding out
of reach, so it does not use the guard").

```yaml
the guard (T090, test/T090-test-databases-left-in-tmp):
  core/crates/keepclone-storage/tests/support/temporary_database.rs
    TemporaryDatabase: named <prefix>-<pid>-<n>.sqlite under TMPDIR,
    cleared of an earlier run's files at the same name before use,
    file + -wal + -shm removed in Drop; std only, reached by #[path]
    from every crate's tests
the copy, at ff4cfbc8:
  core/bindings/flutter/src/actor.rs:1196-1227, inside #[cfg(test)]
    Database::bound(): keepclone-actor-<pid>-<n>.sqlite under
    temp_dir(), opened, migrated, a settings id written, closed
    Drop: the same three removals
```

The copy is correct today; what it lacks is the clearing before use
(a stale `-wal` from a killed run at the same pid and counter read as
the new database's own, which `T090` kept for exactly that reason), and
the next fix to the guard will not reach it.

## Open questions

- **Whether the include is acceptable.** The guard is reached by
  `#[path]` from other crates' `tests/`; here the includer is a unit
  test inside the binding crate's `src/`, a path from `src/` into
  another crate's `tests/support/`. If that reads worse than the copy,
  the task closes with a comment on the copy naming the guard it
  mirrors.

# Goal

One removal guard for every test database the core's workspace makes,
or a recorded reason the binding keeps its own.

# Acceptance Criteria

- `actor.rs`'s test `Database` holds a `TemporaryDatabase` (prefix
  `keepclone-actor`) instead of its own path and `Drop`, and its tests
  assert what they asserted before; or the task records why not and
  the copy says which guard it mirrors.
- After `cd core && cargo test -p keepclone-flutter`, `TMPDIR` holds no
  `keepclone-actor-*` file.
- `cd core && cargo clippy --all-targets -- -D warnings` is clean.

# Evidence

- `T090`'s `50-result.md`, Follow-up, 2026-09-27
- `core/bindings/flutter/src/actor.rs:1196-1227` at ff4cfbc8
- `core/crates/keepclone-storage/tests/support/temporary_database.rs`
  on `test/T090-test-databases-left-in-tmp`
