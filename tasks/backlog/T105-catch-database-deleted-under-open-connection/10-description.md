# Fail a test that deletes its database while a connection is still open

# Abstract

The shared test-database helper deletes its file when it is dropped, and
its one rule is that no connection over that file may outlive it.
Nothing in the suite sees the rule broken: on Linux a single connection
over a deleted file goes on working, so the test passes. In T090's
review, a scan of the process's open files at that moment found every
such case the reviewer could build, and none in the real tests.

# Context

Found in `T090`'s review, 2026-09-27 (its `40-log.md`: "The
`/proc/self/fd` scan in `Drop` found every Risk-1 site this review
could construct and none at the tip; as a Linux-only check it would
make Risk 1 visible to the suite, which neither `#[must_use]` nor the
`find` can. Recorded as an observation, not a request").

```yaml
the rule: core/crates/keepclone-storage/tests/support/
  temporary_database.rs, module doc - "The guard outlives every
  connection over its path": one connection over a removed WAL file
  goes on working on Linux (the test passes); two fail with
  SQLITE_IOERR_FSTAT; a rollback-journal writer gets
  SQLITE_READONLY_DBMOVED; a reopen by path reads an empty database
what sees it today:
  #[must_use]:  a guard never bound
  find TMPDIR:  a file left behind, not one removed too early
T090's throwaway detector (review, claim 1):
  in Drop, scan /proc/self/fd for a link under the guard's path and
  log it; over the whole suite and every ignored keystroke and
  editor_write_cost measurement: zero hits; positive control (M4,
  the guard dropped at once): 84
```

## Open questions

- **Wanted at all.** A Linux-only check in a helper every crate's tests
  include by `#[path]`; on macOS and Android it does nothing. The
  default is to keep it, since CI and every worktree run Linux; the
  alternative is to close this task with the observation recorded in
  the guard's doc.
- **Panic or log.** A panic in `Drop` during an unwind aborts the
  process; the check would panic only when not already panicking
  (`std::thread::panicking`), or log and leave the failure to a
  separate assertion.
- **Cost.** One directory read per guard dropped, some thousand per
  suite run; not measured.

# Goal

A test that drops its database guard while a connection is still open
over the file fails on Linux, with a message naming the path.

# Acceptance Criteria

- The guard's `Drop` on Linux fails a test (outside an unwind) whose
  guard is dropped with a connection over its path still open; a test
  in `keepclone-storage` shows it red, the way T090's M4 did.
- The whole `cd core && cargo test` stays green, and the guard's doc
  says what it checks and where it does not.
- `cd core && cargo clippy --all-targets -- -D warnings` is clean.

# Evidence

- `T090`'s `40-log.md`, review (claim 1, M4, the observation),
  2026-09-27
- `core/crates/keepclone-storage/tests/support/temporary_database.rs`
  at eb105d44
