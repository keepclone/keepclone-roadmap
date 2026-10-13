# Give the last two test-database copies the shared clean-up helper

# Abstract

T090 gave the core's test databases one shared helper that clears an
earlier run's leftovers and deletes the file when the test is done. The
Flutter binding's unit tests still keep a copy of their own; it does not
clear what a killed earlier run left under its name, and the next fix to
the helper does not reach it. Copies like these are how the earlier
eleven drifted apart.

# Context

Found in `T090`'s execution, 2026-09-27 (its `50-result.md`,
Follow-up: "`core/bindings/flutter/src/actor.rs`'s `Database` is a
twelfth copy of the same removal; the Boundaries kept the binding out
of reach, so it does not use the guard").

```yaml
the guard (T090):
  core/crates/keepclone-storage/tests/support/temporary_database.rs
    TemporaryDatabase: named <prefix>-<pid>-<n>.sqlite under TMPDIR,
    cleared of an earlier run's files at the same name before use,
    file + -wal + -shm removed in Drop; std only, reached by #[path]
    from every crate's tests, and from storage's own src/lib.rs unit
    test by a #[cfg(test)] #[path] module line
the copy, at cac8f57f:
  core/bindings/flutter/src/actor.rs:1662-1715, inside #[cfg(test)]
    Database::unopened(): keepclone-actor-<pid>-<n>.sqlite under
    temp_dir(), its own counter, nothing cleared
    Database::bound(): unopened, then opened, migrated, a settings id
    written, closed
    Database::ahead(): bound, then user_version 999 written in the
    header
    Drop: the same three removals
```

The copy is correct today; what it lacks is the clearing before use
(a stale `-wal` from a killed run at the same pid and counter read as
the new database's own, which `T090` kept for exactly that reason), and
the next fix to the guard will not reach it.

Decided (2026-10-13, preparation under a lead, open to veto): **the
include is acceptable.** T090 already includes the guard from a crate's
`src/` — `core/crates/keepclone-storage/src/lib.rs` declares it as a
`#[cfg(test)]` `#[path]` module — and T097 includes it from the
binding's own `tests/second_device.rs`. A test-only, std-only file
brings no dependency into the binding, so the binding still sees the
facade and nothing behind it.

## The second copy is gone

The task was widened on 2026-09-27 with `AFile` in
`core/crates/keepclone-core/src/account/notes.rs`'s unit tests, on
F126's tip. B183 (f350cebc, "keep a trashed note seven days
everywhere") removed it with the settings record its one test spoiled;
at cac8f57f no unit test in `notes.rs` makes a file. Nothing is left to
do there.

Not copies of this helper, at cac8f57f:

- `core/bindings/flutter/tests/second_device.rs` uses the guard already
  (T097).
- `core/bindings/flutter/examples/second_device/main.rs` opens the file
  `KEEPCLONE_DATABASE` names; it is a process, not a test.
- The in-file `Keychain` in `keepclone-core`'s
  `tests/keystroke_over_a_session.rs` (F152) and in `live_session.rs`
  are copies of a secret store, not of a database guard; both suites
  take their databases from the guard.

# Goal

One removal guard for every test database the core's workspace makes.

# Acceptance Criteria

- `actor.rs`'s test `Database` holds a `TemporaryDatabase` (prefix
  `keepclone-actor`) instead of its own path, counter and `Drop`, and
  its tests assert what they asserted before.
- A run of the binding's tests leaves no `keepclone-actor-*` file under
  `TMPDIR`.
- The core's lint gate is clean.

# Evidence

- `T090`'s `50-result.md`, Follow-up, 2026-09-27
- `core/bindings/flutter/src/actor.rs:1662-1715` at cac8f57f
- `core/crates/keepclone-storage/tests/support/temporary_database.rs`
  and `core/crates/keepclone-storage/src/lib.rs:17-19` at cac8f57f
- `F126`'s `40-log.md`, review Findings to file and Round 2, 2026-09-27;
  `AFile`'s removal in f350cebc (B183)
