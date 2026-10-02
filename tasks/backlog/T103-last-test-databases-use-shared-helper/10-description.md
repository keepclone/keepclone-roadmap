# Give the last two test-database copies the shared clean-up helper

# Abstract

T090 gave the core's test databases one shared helper that clears an
earlier run's leftovers and deletes the file when the test is done. Two
sets of unit tests still keep a copy of their own, in the Flutter
binding and in the trash-sweep tests; the binding's does not clear what
a killed earlier run left under its name, and the next fix to the helper
reaches neither. Copies like these are how the earlier eleven drifted
apart.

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

## Widened, 2026-09-27

From `F126`'s review (its `40-log.md`, Findings to file, second) and
round 2 ("`AFile` stays as it is: a `src/` unit test cannot reach
T090's guard cleanly; T103 covers the binding's copy").

```yaml
the thirteenth copy (F126's tip 2786915c, not on main until F126 is
accepted):
  core/crates/keepclone-core/src/account/notes.rs:1236-1262, inside
    the unit tests
    AFile(String): keepclone-sweep-<pid>-<name>.sqlite under
    temp_dir(), cleared of the same three files on the way in, removed
    in Drop - the guard's behaviour, without its counter
  used by the test that spoils the settings record through a second
    connection (a settings record that will not read sweeps nothing)
```

It has the binding's shape exactly: a unit test inside a crate's
`src/`, so the question above is one question for both, and whatever
answers it answers both. `keepclone-core` already reaches the guard
from its `tests/` by `#[path]`; the include from `src/` is the part
not tried.

# Goal

One removal guard for every test database the core's workspace makes,
or a recorded reason a unit test inside `src/` keeps its own.

# Acceptance Criteria

- `notes.rs`'s `AFile` is a `TemporaryDatabase` (prefix
  `keepclone-sweep`), or it carries the same recorded reason and names
  the guard it mirrors, as the binding's copy does; after
  `cd core && cargo test -p keepclone-core --lib`, `TMPDIR` holds no
  `keepclone-sweep-*` file.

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
- `F126`'s `40-log.md`, review Findings to file and Round 2, 2026-09-27;
  `core/crates/keepclone-core/src/account/notes.rs:1236-1262` at
  2786915c
