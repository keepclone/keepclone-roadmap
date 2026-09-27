# Plan: T090

Read at `ff4cfbc8`. Tests only, plus one toolbox paragraph: no source
under any `src/` changes except one `#[cfg(test)]` line in
`keepclone-storage/src/lib.rs`, no binding, no message file, no ADR.

## Analysis

Eleven helpers under `core/crates/` name a SQLite file under
`std::env::temp_dir()`, clear a stale file, `-wal` and `-shm` before
handing a `String` out, and remove nothing afterwards (a twelfth, in
`actor.rs`, already removes in `Drop`). The process id in every name means the
clearing never meets an earlier run's file.

```yaml
shared support (one per crate or suite):
  keepclone-core/tests/support/mod.rs:50-65        temporary_location()
    users: account_keys, application_account, attachments, device,
           enrolment, golden_path, session (and live_support re-includes it)
  keepclone-sync/tests/support/mod.rs:66-81        temporary_location()
    users: attachments, cadence, editor_write_cost, keystrokes, notes,
           peer, rejoin, server_states; keepclone-core's account_sync
           includes this module by #[path]
  keepclone-core/tests/live_support/mod.rs:327-340 temporary_location(name)
    users: live_support itself (LiveAccount, LiveDevice, copy), live_account
  keepclone-core/tests/support/two_devices.rs:593-620
    peer_location / a_database_file: shell_on_peer (TwoDevices, &self),
    application_sync.rs:1197
private copies:
  keepclone-core/tests/storage.rs:7-19             one name per test, no counter
  keepclone-core/tests/application_index.rs:33-51  and a_shell_on_a_file
                                                   returning (Shell, String)
  keepclone-core/tests/application_record.rs:888-900  a_file
  keepclone-core/tests/keystroke_over_a_session.rs:47-58  measurement + 2 guards
  keepclone-core/tests/live_session.rs:84-106      location(name), dropped
                                                   inside session()
  keepclone-storage/tests/storage.rs:15-34         plus remove(), called at
                                                   the end of four tests; the
                                                   kill test cleans two paths
                                                   by hand
  keepclone-storage/src/lib.rs:275-292             unit test a_file (thread id)
already right, not touched:
  core/bindings/flutter/src/actor.rs:1198-1227     Database with Drop
```

Shapes of ownership the change meets (each is a claim the executor
keeps, see Risks):

- a local `let location = …; Storage::open(&location)` — most sites;
- a struct field `location: String` (enrolment, application_account,
  account_keys, session `Device`s; keystroke's `Phone`; live `LiveDevice`);
- a path shared by two owners (`live_support` clones
  `device.location` into a second `LiveDevice`);
- a path handed out as a temporary (`peer.rs:130-131`,
  `golden_path.rs:128`, `keystroke…rs:1094,1127`, `live_session.rs:104`);
- a path whose owner cannot hold it (`TwoDevices::shell_on_peer`
  returns an `Application`);
- file and `:memory:` arms in one list (`what_a_tick_costs_while_typing`,
  `editor_write_cost`'s `Disk`);
- a file in `/dev/shm` made by rewriting `/tmp/` in a support path
  (`editor_write_cost.rs:117-120, 326-331`, ignored measurements).

Panics: no `[profile]` in `core/Cargo.toml` sets `panic = "abort"`, so a
failing test unwinds and runs `Drop`. A killed process (SIGKILL, a
Ctrl-C of `cargo test`, an abort) runs no `Drop`.

The device: `std::env::temp_dir()` reads `TMPDIR` on Linux and Android,
so the phone run (`TMPDIR=/data/local/tmp`) goes through the same guard.
`what_a_view_costs_at_scale` builds four databases (1,000 and 10,000
notes, with and without a picture owed) in `arrange_scale`; a guard per
arm also bounds what the run holds at once to one arm's file, not four.

## Implementation Strategy

**A guard per database, one definition.** A new std-only file,
`core/crates/keepclone-storage/tests/support/temporary_database.rs`,
holds a `#[must_use]` value that names a file under a directory (the
temporary directory by default; `/dev/shm` for the tmpfs arms), clears
a stale file, `-wal` and `-shm` on the way in (kept, for the reason the
helpers give), exposes the path as `&str`, and removes all three in
`Drop`. Every helper above becomes a thin wrapper that passes its own
name prefix, or is replaced by the guard where it was a private copy.

It reaches every crate by `#[path]`, which the tests already do across
crates (`fake_server.rs`, sync's `support/mod.rs` in core's
`account_sync`): storage's tests and its `lib.rs` (`#[cfg(test)]` at the
crate root, so the path resolves from `src/`), sync's support, core's
support, `two_devices.rs`, `live_support` and the private copies.
Storage is the lowest crate that has SQLite files, so nothing includes
upward. The file carries `#![allow(dead_code)]` as the other shared
support modules do, and uses no `unwrap`/`expect` outside what the
workspace lints allow in tests.

Callers keep the guard alive as long as any connection or path use:
fields become the guard, a shared path becomes an `Rc` of it,
`TwoDevices` keeps the guards of the peer files it opened and drops them
with itself, and `a_shell_on_a_file` answers the guard with the shell.

Rejected:

- **A directory per run**, removed at the end: the standard harness has
  no end-of-binary hook, so every run, not only a killed one, would
  depend on a sweep at the next start.
- **`tempfile`**: a new dev-dependency for about fifteen lines the
  repository already has in `actor.rs`; not worth arguing while the
  maintainer is away.
- **A per-crate copy of the guard**: repeats the eleven-copy drift this
  task comes from.
- **A sweep of dead-pid files at start**: covers killed runs, but is
  machinery beyond the acceptance criteria (open to veto, row 5).

## Files to Modify

```yaml
new:
  core/crates/keepclone-storage/tests/support/temporary_database.rs:
    the guard
changed:
  core/crates/keepclone-storage/src/lib.rs: one #[cfg(test)] #[path]
    module at the root; the unit test's a_file uses the guard
  core/crates/keepclone-storage/tests/storage.rs: helper to the guard;
    remove() and the kill test's hand cleanup go
  core/crates/keepclone-sync/tests/support/mod.rs: temporary_location
    answers the guard
  core/crates/keepclone-sync/tests/{attachments,cadence,editor_write_cost,
    keystrokes,notes,peer,rejoin,server_states}.rs: call sites;
    editor_write_cost's tmpfs arms ask for /dev/shm directly
  core/crates/keepclone-core/tests/support/mod.rs: as sync's
  core/crates/keepclone-core/tests/support/two_devices.rs: peer_location,
    a_database_file, TwoDevices keeps the peer guards
  core/crates/keepclone-core/tests/live_support/mod.rs: helper, LiveDevice
  core/crates/keepclone-core/tests/{account_keys,account_sync,
    application_account,application_index,application_record,
    application_sync,attachments,device,enrolment,golden_path,
    keystroke_over_a_session,live_account,live_session,session,
    storage}.rs: call sites; private copies go
  doc/toolbox.md: the `cd core && cargo test` row says where the tests'
    databases go, that each is removed when its test ends, a panicking one
    included, and that a killed run leaves its files there (the prefixes
    name the suite)
```

## Task Checklist

1. Baseline before the first edit: run the gate below once with an empty
   `TMPDIR` and record what it leaves (expected: many `*.sqlite*`).
2. Write the guard, and a test beside storage's tests of the claim
   "a test database, its `-wal` and `-shm` are gone once the test that
   asked for it is done, a panicking one included", and of "a stale file
   under the same name is cleared before the path is handed out".
3. Move storage (lib unit test, integration tests), then sync's support
   and its call sites, then core's support, `two_devices`, the private
   copies, `live_support` and `live_session`, keeping every suite
   compiling between steps.
4. The measurements: `keystroke_over_a_session` and `editor_write_cost`,
   including the `:memory:` arms that mix with file arms.
5. The toolbox paragraph.
6. The gate; the result states the before and after of step 1 and says
   the device steps' `rm … keystroke-over-a-session-*` is no longer
   needed.

## Boundaries

- **No file under `core/bindings/`** — `actor.rs`'s `Database` is already
  right and the binding crate is outside this task; no message or
  generated binding file changes.
- **No `src/` change beyond the one `#[cfg(test)]` module line** in
  `keepclone-storage/src/lib.rs`; `Storage::open`, the migrations and the
  checkpoint are not touched.
- **The pre-open clearing stays**, and it panics on a stale file it
  cannot remove (anything but not-found), as `two_devices.rs`'s peer
  helper does today; the others ignore that error, and a stale log read
  as a new database's own is the failure the clearing exists to stop.
  **`Drop` never panics**: it ignores every removal error, since a panic
  there during an unwinding test aborts the binary.
- **No new dependency** in any `Cargo.toml` or `Cargo.lock`.
- **No test's claim changes**: the same assertions, in the same order;
  what moves is where a path comes from and when its file goes. A test
  that reopens a file (restart, second connection, copy) still reopens
  the same file.
- **The ignored measurements keep their output**: the same arms, labels
  and numbers printed; only their files' lifetime changes.
- **`frontend/` and `mobile/` are not touched**; the device-step page
  under the store's sibling `screenshots/` is a record of a past batch
  and is not edited.
- No ADR changes; none is needed.

## Definition of done

Scratch directory below is any empty directory of the executor's; the
executor needs a cargo target of its own (a shared one can serve another
checkout's build, T076).

```sh
cd core && cargo fmt --check                                  # clean
cd core && cargo clippy --all-targets -- -D warnings          # clean
mkdir -p <scratch>/T090-tmp
cd core && TMPDIR=<scratch>/T090-tmp cargo test               # all green
find <scratch>/T090-tmp -name '*.sqlite*'                     # prints nothing
mkdir -p <scratch>/T090-scale
cd core && TMPDIR=<scratch>/T090-scale cargo test --release \
    -p keepclone-core --test keystroke_over_a_session -- --ignored \
    --exact what_a_view_costs_at_scale --nocapture --test-threads=1
find <scratch>/T090-scale -name 'keystroke-over-a-session-*'  # prints nothing
grep -rln 'std::env::temp_dir()' core/crates
    # prints only keepclone-storage/tests/support/temporary_database.rs
grep -rln '"-wal", "-shm"' core/crates
    # prints only keepclone-storage/tests/support/temporary_database.rs
git diff --stat -- core/bindings core/crates/*/Cargo.toml core/Cargo.lock
    # prints nothing
```

The live tests (`live_*`) compile under clippy's `--all-targets`; they
run against a backend of one's own (`doc/toolbox.md`) and are run only
if one is at hand. The phone run is by hand where a device is at hand
(`TMPDIR=/data/local/tmp`, then `ls /data/local/tmp`).

## Open to veto

| # | Default taken | Alternative | Why the default |
|---|---|---|---|
| 1 | A `Drop` guard per database | a directory per run; `tempfile` | no end-of-run hook in the harness; no new dependency for ~15 lines `actor.rs` already has |
| 2 | One guard file in `keepclone-storage/tests/support/`, included by `#[path]` | one copy per support module | cross-crate `#[path]` is the existing pattern; the eleven copies are how this drifted |
| 3 | Each helper keeps its name prefix (`keepclone-core-`, `keepclone-sync-`, `keystroke-over-a-session-`, …) | one common prefix | a leftover from a killed run still says which suite left it |
| 4 | `editor_write_cost`'s tmpfs arms ask the guard for `/dev/shm` directly instead of rewriting `/tmp/` | keep the rewrite, guard the rewritten path | the rewrite is what left files in `/dev/shm` uncleared; asking for the directory is the same line count |
| 5 | A killed run still leaves its files; no sweep | sweep files whose pid is dead at the first helper call | the criteria are pass or fail; the toolbox line says where to look |
| 6 | The acceptance counts in an empty `TMPDIR`, not `/tmp` before and after | the original count | other checkouts write to `/tmp` during the run; two prefixes do not start `keepclone-` |
| 7 | The device check is by hand, not in the gate; the historic `phone-checks-dcb097b.md` is not edited | edit the page | the cross-built test binary has no toolbox row; the page records what ran |

## Risks

- **A guard dropped while its connection is open.** A guard used as a
  temporary (`&temporary_location().path()`), bound to `_`, or declared
  after the `Storage` over it removes the file under a live connection.
  On Linux the test still passes (an unlinked file stays usable), so the
  suite cannot show it; a reopen by path would then open a fresh empty
  database. The claim to hold: every guard outlives every connection and
  every reopen over its path. `#[must_use]` catches only the discarded
  case.
- **Two owners of one path** (`LiveDevice`'s clone): the file must go
  when the last owner is done, not the first.
- **Two inclusions in one binary.** A binary that includes the guard
  through two modules (e.g. `application_account` via `support` and
  `two_devices`) has two counters; the claim to hold is that no two
  databases handed out in one binary share a name.
- **A reopen after removal** in the restart tests (`application_sync`
  1192-1211, `keystroke`'s reopen arms, `live_support`'s restart): the
  guard must be the one the second open reads.
- **What would show a regression:** the `find` lines of the gate print
  files; a test that passed before now fails on a missing table or a
  missing row after a reopen.
