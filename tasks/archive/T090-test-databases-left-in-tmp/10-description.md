# Remove the SQLite files the core's tests make, when each test is done

# Abstract

Every integration test in the core that opens a database asks a
`temporary_location` for a fresh file under the system temporary
directory, named by the process id and a counter, and nothing removes
it afterwards. The helpers clear a stale file of the same name before
handing the path out, but the process id makes every run's names new,
so that clearing never meets anything: each `cargo test` leaves its
databases, and their `-wal` and `-shm`, behind for good. On a host that
runs the gate many times a day across several worktrees this filled the
root filesystem. Give each test database a lifetime that ends with the
test.

# Context

## What happened, 2026-09-26

About 55,000 `keepclone-core-*.sqlite` files (4.2 GB) had accumulated
under `/tmp`; the root filesystem reached 100% twice, a test link died
with a bus error, and `T027`'s executor stopped. After the
`keepclone-core-*` files were cleared by hand, `/tmp` still held about
9,600 `keepclone-sync-*`, 1,800 `keepclone-storage-*` and 1,100
`keepclone-live-*` files, and the filesystem was at 94%.

## Where the files come from (read at e185e52)

```yaml
core/crates/keepclone-core/tests/support/mod.rs:51-64:
  pub fn temporary_location() -> "keepclone-core-<pid>-<n>.sqlite";
  the doc says "removed when a test opens it again", which a new pid
  never does. Used by about a dozen test files (attachments, session,
  account_keys, enrolment, application_account, device, ...)
core/crates/keepclone-sync/tests/support/mod.rs:71-81:
  the same, "keepclone-sync-<pid>-<n>.sqlite"
core/crates/keepclone-core/tests/live_support/mod.rs:305-318:
  the same, "keepclone-live-<pid>-<name>-<n>.sqlite"
private copies of the same helper:
  keepclone-core/tests/keystroke_over_a_session.rs:46-56
  keepclone-core/tests/live_session.rs:87-97 (location)
  keepclone-core/tests/storage.rs:7-19 (no counter: one name per test)
  keepclone-storage/tests/storage.rs:15-25 (has a remove(), called by
    some tests, not all)
  keepclone-storage/src/lib.rs:267-278 (a_file, a unit test's)
  keepclone-core/tests/application_record.rs:888-899 (a_file, added
    by F151's tests; at 0607bb0f): "keepclone-record-<pid>-<n>.sqlite",
    clears the file, -wal and -shm before handing the path out, never
    after
found at ff4cfbc8 besides the above:
  keepclone-core/tests/support/two_devices.rs:595-620 (peer_location,
    a_database_file): "keepclone-core-peer-<pid>-<n>.sqlite", for
    shell_on_peer and one application_sync test
  keepclone-core/tests/application_index.rs:35-46:
    "application-index-<pid>-<n>.sqlite"
  keepclone-storage/src/lib.rs:280-292 (the unit test's a_file):
    "keepclone-journal-<pid>-<thread>.sqlite"
  keepclone-sync/tests/editor_write_cost.rs:117-120, 326-331 (ignored
    measurements): a support path with "/tmp/" rewritten to "/dev/shm/",
    left in /dev/shm and never cleared before either
already right:
  core/bindings/flutter/src/actor.rs:1198-1227 Database (a unit test's):
    removes its file and both companions in Drop - the shape this task
    spreads
```

The pre-open clearing is still worth keeping: it is what stops a stale
write-ahead log from being read as a new database's own.

## On a device too (2026-09-27)

`keystroke_over_a_session.rs`'s helper (at dcb097b, lines 47-60:
"keystroke-over-a-session-<pid>-<n>.sqlite" under `temp_dir()`) is
also T094's measurement, cross-built for arm64 and run over `adb` with
`TMPDIR=/data/local/tmp`. The device batch at dcb097b saw each run
leave its files there on the emulator, and its phone steps ran a
by-hand `rm` of `keystroke-over-a-session-*` for it. Its
`what_a_view_costs_at_scale` builds databases of 1,000 and 10,000
notes, so what one run leaves on a phone is not small. The same guard
covers it; the criterion below makes the device run part of what is checked.

## Shapes (for preparation)

- **A guard per database**, as `actor.rs`'s `Database`: the helper
  returns a value that holds the path and removes the file, `-wal` and
  `-shm` in `Drop`. Removed even when the test panics (unwinding runs
  `Drop`); a test that hands the path to code that reopens it keeps
  the guard alive for as long. Every call site changes from a `String`
  to the guard (or borrows its path).
- **A directory per run**, removed at the end: fewer call-site changes,
  but a test binary has no reliable end hook in the standard harness,
  so a crashed or killed run still leaves its directory; it would need
  a sweep of old run directories at the start.
- **`tempfile`** gives the guard for free, but it is in no
  `Cargo.toml` and not in `Cargo.lock`: a new dev-dependency, to be
  argued first, for about ten lines the repository already has.

`doc/toolbox.md`'s `cd core && cargo test` row (207-235) says nothing
about where the tests' databases live; a line there tells the next
person where to look when a disk fills.

## Why soon, though v2.1

Nothing reaches a person, so it is not version 1's. But it is cheap —
one helper per support module and a mechanical change at the call
sites — and until it lands every executor's gate adds to a disk that
has already stopped work twice.

# Goal

A `cargo test` in `core/` leaves no database file behind it, pass or
fail.

# Acceptance Criteria

- Every test helper under `core/` that makes a database file under the
  temporary directory removes it, with its `-wal` and `-shm`, when the
  test that asked for it is done, a panicking test included.
- The pre-open clearing of a stale file stays.
- A full `cd core && cargo test` run with `TMPDIR` set to an empty
  directory leaves no `*.sqlite*` file in it. (Not a count of `/tmp`
  before and after: other checkouts run the same suite there at the
  same time, and two of the names do not start with `keepclone-`.)
- A run of `what_a_view_costs_at_scale` with `TMPDIR` set to an empty
  directory leaves no `keystroke-over-a-session-*` file in it (on the
  host; on a device where one is at hand), and the result says the
  device steps' by-hand `rm` of that glob is no longer needed, so the
  next device batch drops it.
- `doc/toolbox.md`'s `cargo test` row says where the tests' databases
  go and that they are removed.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- The disk-full incident of 2026-09-26 (the lead's report; `T027`'s
  execution stopped on it).
- `/tmp` at 2026-09-26 after the core's files were cleared: 9,615
  `keepclone-sync-*`, 1,798 `keepclone-storage-*`, 1,115
  `keepclone-live-*`; `/` at 94%.
- The helpers at the lines above, at e185e52.
- The device batch at dcb097b (a debug build of main, 2026-09-27): on
  emulator-5554 each run left its `keystroke-over-a-session-*.sqlite`
  files in `TMPDIR`; on the Galaxy S23, five runs left
  twenty, removed by hand with `adb shell rm -r /data/local/tmp/t094
  /data/local/tmp/keystroke-over-a-session-*`.
