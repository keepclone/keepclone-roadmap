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

Since T103 (in review on 2026-10-13), the Flutter binding's actor
tests hold the guard too. Their session lives on the actor's own
thread, which nobody joins: it lets go of the file a moment after the
test's last handle to the actor is dropped, often after the guard.

Decided under a lead on 2026-10-13, open to the maintainer's veto
(`30-plan.md`, "Open to veto"):

- **Wanted: yes.** CI and every worktree run Linux. On other systems
  the guard behaves as today, and its doc says so.
- **Fail, not log.** The guard panics, but only when the thread is not
  already unwinding (`std::thread::panicking`): a panic in `Drop`
  during an unwind aborts the whole test binary.
- **Wait before failing.** A handle another thread is closing is not a
  fault: the guard waits a bounded time for the handles over its files
  to close, and fails only if one is still open after that. This keeps
  the actor tests green with no change to the binding's code.
- **Cost.** One read of `/proc/self/fd` per guard dropped when nothing
  is open; the bound is paid only by a test that fails, and by the one
  test that shows the failure.

# Goal

A test that drops its database guard while a connection over the file
is still open fails on Linux, with a message naming the path.

# Acceptance Criteria

- On Linux, a guard dropped outside an unwind while a connection over
  its file stays open fails the test, with a message naming the path;
  a test in `keepclone-storage` shows it.
- A connection that another thread closes within the guard's bound
  does not fail the test, and the files are still removed.
- The whole `cd core && cargo test` stays green, the Flutter binding's
  actor tests included, and the guard's doc says what it checks, how
  long it waits, and where it does not check.
- `cd core && cargo clippy --all-targets -- -D warnings` is clean.

# Evidence

- `T090`'s `40-log.md`, review (claim 1, M4, the observation),
  2026-09-27
- `core/crates/keepclone-storage/tests/support/temporary_database.rs`
  at cec38c62 (unchanged since eb105d44)
- T103's commit 3f84e811: `core/bindings/flutter/src/actor.rs`,
  `mod tests`, where each test's `Database` now holds the guard and
  its actor thread owns the session
