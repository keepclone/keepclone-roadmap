# Result: T090

## Commit

Six commits on `test/T090-test-databases-left-in-tmp`, on `ed6bec4d`
(tip `eb105d44`); only the last carries the footer:

```text
test(storage): give a test database a guard that removes its files
test(sync): remove the engine's test databases when each test is done
test(core): remove the facade's test databases when each test is done
test(core): remove the live suites' databases when each test is done
test(core): remove the keystroke measurement's databases after each arm
doc(core): say where the core's test databases go, and when they leave

Closes T090
```

## Summary

Every helper under `core/crates` that named a SQLite file under the
temporary directory now answers one guard,
`TemporaryDatabase`, defined once in
`core/crates/keepclone-storage/tests/support/temporary_database.rs` and
reached by `#[path]` from every crate's tests (and from storage's
`lib.rs` under `#[cfg(test)]`). The guard names the file
`<prefix>-<pid>-<counter>.sqlite`, clears a stale file, `-wal` and
`-shm` on the way in (panicking on anything but not-found), and
removes all three in `Drop`, ignoring every error there. The eleven
private copies are gone; each suite keeps its own prefix.

Where to look hardest:

- **A guard outlives every connection over its path.** Most sites bind
  `let database = …; let location = database.path();` before anything
  opens the file, so the borrow checker ties the path to the guard.
  The shapes that needed more than that:
  - fields: session/enrolment/account_keys `Device`, application_account
    `Installation`, rejoin's `Away`, live `LiveDevice`, keystroke's
    `Phone` (`Option`, none for the in-memory arms);
  - a guard held *last* in a struct so it drops after the connections
    beside it: account_sync's `ResetScene._database`, application_view's
    `Pair._account` (the `TwoDevices` that holds the peer files),
    live_convergence's `Pair._files` and `Stale._files`;
  - `Stale`'s two destructurings list `_files` first, because a
    pattern's bindings drop last to first (checked with a throwaway
    test, not committed: `let (first, second)` drops `second` first);
  - sessions and accounts opened over a temporary (`golden_path`'s
    `opened_account`, application_account's
    `Installation::first(..).shell(..)`, fourteen
    `live.enrol(..).await.open…()` in live_sync and live_convergence,
    keystroke's `device_at(&temporary_location())`, `peer.rs`'s two
    `peer_of(.., &temporary_location())`) now bind the owner first.
- **A path with two owners**: enrolment's `Device::against` and
  `LiveAccount::enrol_again` share an `Rc<TemporaryDatabase>`; the file
  goes with the last clone.
- **Two counters in one binary**: only `application_account` includes
  the guard twice (through `support` and `two_devices`); clippy's
  `duplicate_mod` refused that, and it is allowed at that crate root
  with the reason: the prefixes `keepclone-core` and
  `keepclone-core-peer` keep the two counters' names apart. Every other
  binary includes the guard once (live_support reuses `support`'s;
  application_index, application_record and keystroke reuse
  `two_devices`').
- **A restart reopening through the same guard**: application_sync's
  restart, cadence, server_states, notes, sync attachments, peer,
  rejoin's `laptop()`/`rejoined()`, storage's reopen tests and
  keystroke's scale arms all reopen `database.path()` of one guard
  bound before the first open.
- `TwoDevices::shell_on_peer` pushes each peer file into a
  `RefCell<Vec<TemporaryDatabase>>` on `TwoDevices`; a caller that keeps
  such a shell past its `TwoDevices` would lose the file under it —
  application_view's `Pair` was the one, and now keeps it.

## Changes

```yaml
core/crates/keepclone-storage/tests/support/temporary_database.rs:
  new; the guard: new(prefix), in_directory(dir, prefix), at(path),
  path(); #![allow(dead_code)], std only
core/crates/keepclone-storage/src/lib.rs:
  one #[cfg(test)] #[path] module line; the unit test uses the guard
core/crates/keepclone-storage/tests/storage.rs:
  helper and remove() replaced; the kill test's copy is a second guard;
  four new tests of the guard
core/crates/keepclone-sync/tests/support/mod.rs:
  temporary_database() and a re-export of the guard
core/crates/keepclone-sync/tests/{attachments,cadence,editor_write_cost,
  keystrokes,notes,peer,rejoin,server_states}.rs:
  call sites; hand removals at test ends gone; editor_write_cost's tmpfs
  arms ask for /dev/shm through in_directory instead of rewriting /tmp/
core/crates/keepclone-core/tests/support/{mod,two_devices}.rs:
  temporary_database(); a_database_file() answers the guard; TwoDevices
  keeps the peer files
core/crates/keepclone-core/tests/{account_keys,account_sync,
  application_account,application_index,application_record,
  application_sync,application_view,attachments,device,enrolment,
  golden_path,session,storage}.rs: call sites, private copies gone
core/crates/keepclone-core/tests/live_support/mod.rs, live_{account,
  convergence,session,sync}.rs: LiveDevice holds an Rc of the guard;
  owners bound before the account opened over them
core/crates/keepclone-core/tests/keystroke_over_a_session.rs:
  Phone holds Option<TemporaryDatabase>; every arm binds its file
doc/toolbox.md: the `cd core && cargo test` row says where the tests'
  databases go, that each goes when its test ends, a failing one
  included, and that a killed run leaves them (the prefix names the
  suite)
```

## Tests

```yaml
cd core && cargo fmt --check: clean
cd core && cargo clippy --all-targets -- -D warnings: clean (live suites
  included, which compile but were not run: no backend of our own)
cargo test --no-fail-fast, TMPDIR empty:
  before (ff4cfbc8): 1391 passed, 0 failed, 53 ignored; left 208
    *.sqlite* (keepclone-core 124, keepclone-sync 38,
    keepclone-core-peer 21, application-index 14, keepclone-storage 10,
    keepclone-record 1)
  after (eb105d44, on ed6bec4d): 1395 passed, 0 failed, 53 ignored
    (87 test binaries); find -name '*.sqlite*' prints nothing; TMPDIR
    empty
what_a_view_costs_at_scale, release, TMPDIR empty:
  before: 4 keystroke-over-a-session-* files, 28 MB
  after: ok, the four arms printed as before; find prints nothing
where_the_file_backed_write_note_time_goes (editor_write_cost, release,
  by hand): disk and tmpfs arms print as before; no new file in
  /dev/shm
grep -rln 'std::env::temp_dir()' core/crates: only the guard
grep -rln '"-wal", "-shm"' core/crates: only the guard
git diff --stat ed6bec4d -- core/bindings core/crates/*/Cargo.toml
  core/Cargo.lock: prints nothing
```

The four new tests are in storage's `tests/storage.rs`:

1. The files are gone once the guard is dropped.
2. The files are gone after a test panics (`catch_unwind`).
3. A stale file, `-wal` and `-shm` under the name are cleared before
   the path is handed out.
4. A stale file that cannot be cleared (a directory at `-wal`) makes
   `at` panic.

The removal tests spell the three file names themselves rather than
asking the guard for them. Two mutations the review found no test for
now go red:

- Dropping `"-wal"` from the guard's suffixes (M2): 4 tests red.
- Letting the clearing swallow errors (M3): the panic test goes red.

None of the tests depends on random ids. The device run was
not made: no device at hand.

## Documentation

`doc/toolbox.md`'s `cargo test` row, as above. No architecture page
described the helpers; nothing else changed. No ADR.

**The device steps' by-hand `rm` of `keystroke-over-a-session-*` in
`/data/local/tmp` is no longer needed**: `what_a_view_costs_at_scale`
removes each arm's file as the arm ends (host check below; no device
was at hand for this execution). The next device batch can drop that
step; the dcb097b batch's check page was not part of the change.

## Follow-up

Findings, outside T090 and not folded in:

- `editor_write_cost`'s tmpfs arms hard-code `/dev/shm`, which macOS
  does not have: the ignored measurement fails there. It only matters
  once a Mac runs it (found in review).
- `core/bindings/flutter/src/actor.rs`'s `Database` is a twelfth copy
  of the same removal; the Boundaries kept the binding out of reach, so
  it does not use the guard.
- The next device batch can drop the by-hand `rm` of
  `keystroke-over-a-session-*` from the phone steps.
