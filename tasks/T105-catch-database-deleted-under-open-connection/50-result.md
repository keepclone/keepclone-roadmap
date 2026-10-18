# Result — T105

## Commit

Committed with the lead's permission on
`test/T105-catch-database-deleted-under-open-connection`, cut from
d1cc4349; the tip is 28dcc0ac. The slot is left detached at the tip.

```text
test(core): fail a test that deletes its database under an open connection

On Linux one connection over a removed database goes on working, so a
test that dropped its database guard too early still passed, and the
guard's one rule was seen by nothing. The guard now reads the process's
open files when it is dropped, waits up to five seconds for a handle
another thread is closing, and fails the test once the files are gone.

The check found one such test: the view-follows fixture declared its
guard before the shell, so the guard dropped first.

Closes T105
```

Under a lead: the lead runs `roady task start` and `roady task review`
and commits the store; this session wrote the log and this file only.

## Summary

The shared test-database guard (`TemporaryDatabase`) now checks its
rule when it is dropped. On Linux, outside an unwind, it reads
`/proc/self/fd` for a handle over the database, its `-wal` or its
`-shm`, reading again every 10 ms for up to 5 s (`CLOSING_BOUND`). A
handle still open then fails the test after the files are removed, with
a message that starts with the guard's path. Off Linux, during an
unwind, or when `/proc/self/fd` or the directory cannot be read, the
guard behaves as before.

The check found one real fault the plan's reading missed:
`application_view_follows.rs`'s `Broken` fixture declared its guard as
its first field, and fields drop in declaration order, so the guard
went before the shell's connection. The field moved to last. The
binding's actor tests pass unchanged.

Where to look: `Drop` and the three functions after it in
`temporary_database.rs`; the three new tests after
`a_stale_file_that_cannot_be_cleared_stops_the_test` in storage's
`tests/storage.rs`.

## Acceptance Criteria

```yaml
- criterion: on Linux, a guard dropped outside an unwind while a
    connection stays open fails the test, naming the path; a test in
    keepclone-storage shows it
  evidence:
    - a_guard_dropped_under_an_open_connection_fails_once_its_files_are_gone
      passes at the tip: the drop panics, the message starts with
      "<path>: a handle over" and holds "was still open", and the three
      files are gone afterwards
    - M1 (no panic): that test FAILED; M4 (panic before removal): it
      FAILED with all three files present
    - M5: a real test changed to drop its guard after reopening FAILED
      at the tip with the guard's message, and passed with the base
      guard
    - a_guard_dropped_while_a_test_unwinds_leaves_the_failure_to_the_test
      passes; M3 (check during an unwind) aborted the storage test
      binary with SIGABRT
  shows: met
- criterion: a connection another thread closes within the bound does
    not fail the test, and the files are still removed
  evidence:
    - a_connection_another_thread_closes_soon_after_the_drop_fails_nothing
      passes: a thread holds Storage for 200 ms after the drop starts;
      no panic, the three files are gone after the join
    - M2 (no wait): that test FAILED, and 5 of the binding's 24 actor
      tests FAILED
  shows: met
- criterion: the whole cargo test stays green, the actor tests included;
    the guard's doc says what it checks, how long it waits and where it
    does not check
  evidence:
    - cargo test --no-fail-fast at 28dcc0ac: exit 0; 110 binaries,
      1970 passed, 0 failed, 63 ignored
    - keepclone_flutter lib: 24 passed, actor.rs unchanged
    - the first run before the V10 fix: 1965 passed, 5 failed, all in
      application_view_follows; the same 5 pass with the base guard
      (M6), so the check is what found them
    - module doc paragraph "On Linux the guard checks the rule when it
      is dropped": what (the three files, every thread's handles), how
      long (CLOSING_BOUND, 5 s), where not (off Linux, during an
      unwind, when /proc/self/fd or the directory cannot be read);
      Drop's `# Panics` section says the same
  shows: met
- criterion: cargo clippy --all-targets -- -D warnings is clean
  evidence: exit 0, no warning or error in its output, at the tip
  shows: met
```

## Changes

```yaml
core/crates/keepclone-storage/tests/support/temporary_database.rs:
  Drop reads /proc/self/fd for a handle over the three files, waits up
  to CLOSING_BOUND for it to close, removes the files, then panics if
  one was still open; never during an unwind; off Linux no check. The
  guard's files are matched by canonical directory plus name, since
  /proc links are resolved paths. Module doc and Drop doc rewritten.
  std alone, no unwrap or expect, no unsafe; public surface unchanged
  plus the constant CLOSING_BOUND
core/crates/keepclone-storage/tests/storage.rs:
  three tests (open connection on the same thread, Linux-only; another
  thread closing; an unwind) and two helpers (files_of, pulled out of
  written; failure_message)
core/crates/keepclone-core/tests/application_view_follows.rs:
  Broken's guard field moved to last, with a comment saying why (V10);
  no assertion changed
```

## Tests

At 28dcc0ac, from `core/` in the agent3 slot:

```yaml
cargo fmt --check: clean
cargo clippy --all-targets -- -D warnings: clean, exit 0
cargo test --no-fail-fast: exit 0; 110 binaries, 1970 passed, 0 failed,
  63 ignored (live-sync tests and measurements, ignored by design)
mutations: M1-M6, recorded in 40-log.md; each turned its test red
```

Not checked: a build off Linux. The non-Linux `open_after_waiting` is
four lines returning `None`; the functions it leaves unused fall under
the file's existing `#![allow(dead_code)]`.

## Documentation

The guard's module doc and `Drop` doc. `doc/toolbox.md` not edited
(V11).

## Follow-up

None.
