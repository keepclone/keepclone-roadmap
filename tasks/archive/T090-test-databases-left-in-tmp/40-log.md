# Log: T090

Branch `test/T090-test-databases-left-in-tmp`, cut from `ff4cfbc8`
(main). Cargo target: the shared warm target of the agent2 checkout,
with every `.rs` under `core/crates` and `core/bindings` touched before
each build so no binary built in another worktree is reused.

## Baseline, before the first edit (at ff4cfbc8)

```yaml
cargo test --no-fail-fast, TMPDIR=<scratch>/T090-base-tmp:
  result: 1391 passed, 0 failed, 53 ignored (76 test binaries)
  left in TMPDIR: 208 *.sqlite* files
    keepclone-core: 124
    keepclone-sync: 38
    keepclone-core-peer: 21
    application-index: 14
    keepclone-storage: 10
    keepclone-record: 1
what_a_view_costs_at_scale, release, TMPDIR=<scratch>/T090-base-scale:
  result: ok, the four arms printed
  left: 4 keystroke-over-a-session-<pid>-{0..3}.sqlite, 1.4 MB twice and
    13.1 MB twice (28 MB)
grep -rln 'std::env::temp_dir()' core/crates: 11 files besides the new
  guard (the grep ran after the guard file was written)
grep -rln '"-wal", "-shm"' core/crates: 13 files besides the guard;
  two the plan did not list, keepclone-sync's notes.rs:625 and
  keystrokes.rs:246, which remove a file by hand at a test's end
```

The live suites were not run (no backend of this checkout's own); they
compile under clippy's `--all-targets`.

## What the plan did not say

- **A pattern's bindings drop last to first.** Several helpers answer a
  tuple or a struct holding both a guard and a connection owner, so the
  order mattered. A throwaway test (not committed) printed
  `["second", "first"]` for `let (_first, _second) = …`. The code
  relies on it in two places only (live_convergence's `Stale`
  destructurings, which list `_files` first, with a comment); elsewhere
  the guard is bound on a line of its own before the owner, or held in
  a struct's last field.
- **Sites the plan's list did not name, of the same kind** (Risk 1, a
  guard dropped while its connection is open): account_sync's
  `ResetScene` built its connections in `new()` and let the path go;
  application_view's `Pair::showing` dropped its `TwoDevices` while
  keeping the peer shells; application_account opened a shell over a
  temporary `Installation`; fourteen `live.enrol(..).await.open…()` in
  live_sync and live_convergence, and live_convergence's `Stale`, opened
  accounts over a temporary `LiveDevice`. Each now keeps the owner, with
  no assertion and no order of calls changed.
- **clippy's `duplicate_mod`** refuses a file included through two
  modules of one binary. Only `application_account` does (`support`
  and `two_devices`); it is allowed at that crate root, with the reason
  the two counters cannot collide (distinct prefixes). The plan's Risk 3
  anticipated the two counters, not the lint.
- **The `"-wal", "-shm"` gate line** would have caught storage's new
  guard tests had they spelled the suffixes; the guard gained `files()`
  so the tests ask it rather than repeat the list.
- **Two hand removals the plan did not list** (sync's notes.rs and
  keystrokes.rs, at the end of a test) went with the rest.
- live_session names no crate but the facade by design; the guard is
  reached by its module path, with no `use` line, so its `use` lines
  stay the proof they are documented as.

## End

Gate green at the tip (numbers in the result). Branch
`test/T090-test-databases-left-in-tmp`, tip `6b89453b`, six commits
over `ff4cfbc8`; the last carries `Closes T090`. Status left
`in-progress`: the lead runs `roady task review`.

## Review round 1 (on 6b89453b)

Fresh reviewer, detached worktree at `6b89453b`, shared target with
every `.rs` touched before each build. Gate re-run at the tip:
`cargo fmt --check` clean; `cargo clippy --all-targets -- -D warnings`
clean; `cargo test --no-fail-fast` with an empty `TMPDIR`: 1394 passed,
0 failed, 53 ignored (87 result lines), `find -name '*.sqlite*'` prints
nothing; `what_a_view_costs_at_scale` (release, empty `TMPDIR`): ok,
no `keystroke-over-a-session-*` left; both grep lines print only the
guard; no change under `core/bindings`, any `Cargo.toml`,
`Cargo.lock`, `mobile/`, `frontend/`, `doc/adr/`; the only `src/`
change is the `#[cfg(test)]` module in storage's `lib.rs` (plus its
unit test). Assertions: every removed `assert*` line comes back
unchanged (modulo `&location` -> `location`); the six added are the
three new guard tests'.

### The claims, re-derived

| # | Claim | On paper | By run |
|---|---|---|---|
| 1 | no guard dropped while a connection over it is open | struct fields drop in declaration order (`ResetScene._database`, `Pair._account`, `Pair/Stale._files` last); `let (phone, device)` drops `device` first; every local guard is bound before its first opener | a throwaway detector in `Drop` (scan `/proc/self/fd` for a link under the guard's path, log it) over the whole suite **and** every ignored `keystroke_over_a_session` and `editor_write_cost` measurement (release): zero hits; positive control below (M4) logged 84 |
| 1a | `Stale`'s destructurings list `_files` first | struct-pattern bindings drop in reverse pattern order | throwaway test: `let S { _files, account }` drops `account` then `_files`; the other order the reverse. Holds |
| 2 | two owners of one path | `enrolment::Device::against`, `LiveAccount::enrol_again` clone an `Rc`; `enrolment.rs:663` uses a temporary `against` while `device` still holds its clone | holds (live suites not run: no backend) |
| 3 | two counters in one binary never hand out one name | `application_account` includes the guard via `support` (`keepclone-core-<pid>-<n>`) and `two_devices` (`keepclone-core-peer-<pid>-<n>`); a pid is digits, so the names are disjoint. Vacuous today: nothing in that binary calls `a_database_file` or `shell_on_peer`, so the second counter never ticks | holds |
| 4 | every reopen goes through the guard bound before the first open | application_sync restart, cadence, server_states, notes, sync attachments, peer, rejoin `Away` (field), storage reopen tests, keystroke scale arms | M5 below: dropping the guard between the two opens goes red |
| - | `TwoDevices::shell_on_peer` keeps peer files in a `RefCell<Vec<_>>` | only caller is application_view's `Pair`, which keeps the `TwoDevices` last | M4: dropping the file at once stays green (single connection per file) |

### Mutations

| # | Mutation | Caught by |
|---|---|---|
| M1 | `Drop` removes nothing | storage's two guard tests red; the gate `find` (50 files from storage+sync alone) |
| M2 | `SUFFIXES` loses `"-wal"` (so `files()` does too) | **nothing**: full suite green, `find` empty. The guard tests ask `files()` for what to expect, and SQLite deletes `-wal`/`-shm` itself on the last clean close |
| M2b | `Drop` alone skips `-wal` | storage's two guard tests red |
| M3 | the pre-open clearing swallows every error but `Other` | **nothing** in the branch; a throwaway test (a directory at `<name>-wal`, `catch_unwind(TemporaryDatabase::at(..))`) passes at the tip and goes red under M3 |
| M4 | `ResetScene` lets its guard go at the end of `new()`; `shell_on_peer` drops the file instead of pushing it | `account_sync`: 4 red, `SQLITE_IOERR_FSTAT` (1802, "disk I/O error") from `unreadable_note.rs:42/61` — two connections over an unlinked WAL file. `application_view`: 68 green — one connection per file, invisible |
| M5 | application_sync's restart drops the guard between the two opens | `a_picture_deleted_on_the_account_stays_out_after_a_restart` red (assertion at 1162) |
| M6 | a rollback-journal connection writes after its guard dropped (storage's newer-core test) | red, `SQLITE_READONLY_DBMOVED` (1032) |

So the plan's Risk 1 ("on Linux the test still passes, so the suite
cannot show it") holds only for a single WAL connection per file: two
connections fail on the unlinked `-shm` (M4) and a rollback-journal
write is refused (M6). The code is right; the claim as written in the
guard's doc is not.

### Defects

1. `core/crates/keepclone-storage/tests/storage.rs:96-103,118-156`
   (`written`/`present` over `database.files()`): the tests of "the
   database, its `-wal` and `-shm` are removed" take the list of files
   from the guard under test, so a guard that forgets a suffix passes
   them (M2), and no other check in the gate can fail on it. The
   acceptance criterion's "with its `-wal` and `-shm`" has no test
   that can go red.
2. `core/crates/keepclone-storage/tests/support/temporary_database.rs:58-73`
   (`at`, `# Panics`): the Boundary "it panics on a stale file it
   cannot remove (anything but not-found)" is documented and untested;
   M3 survives the branch's suite.
3. `temporary_database.rs:10-14` (module doc): "On Linux a file removed
   under an open connection stays usable, so a test that drops the
   guard too early still passes" is confidently wrong for two
   connections over one file (M4, `SQLITE_IOERR_FSTAT`) and for a
   rollback-journal writer (M6, `SQLITE_READONLY_DBMOVED`).

### Doc nits

- `doc/toolbox.md:140-149`: says a test's database is under `TMPDIR`;
  `editor_write_cost`'s tmpfs arms put theirs in `/dev/shm` whatever
  `TMPDIR` says, and a killed run of that measurement leaves them
  there, which is the other place to look when a disk fills.
- `temporary_database.rs:75` "for `Storage::open` and its kind" reads
  oddly ("and the like"?).
- No history narration in any added line; every added comment gives a
  reason.

### Verdict

**accept after fixes**, smallest first:

1. Reword the module doc's Linux paragraph (defect 3): one connection
   over a WAL file keeps working unseen; two fail on disk I/O, a
   rollback writer is refused, and a reopen by path reads an empty
   file.
2. Add the test of `at`'s panic (defect 2): a directory under the
   `-wal` name, `catch_unwind` around `TemporaryDatabase::at`, the
   directory removed after (the throwaway above, ~10 lines).
3. Make the two removal tests name the three files themselves
   (`format!("{path}")`, `"{path}-wal"`, `"{path}-shm"`, which the
   gate's grep does not match) rather than ask `files()` (defect 1);
   `files()` can then go if nothing else uses it.
4. Optional: the toolbox paragraph names `/dev/shm` for the tmpfs arms.

### Findings to file

- `editor_write_cost`'s tmpfs arms hard-code `/dev/shm`, which macOS
  does not have: the ignored measurement fails there, where the old
  `/tmp/` rewrite was a silent no-op. Only matters once a Mac runs it.
- The `/proc/self/fd` scan in `Drop` found every Risk-1 site this
  review could construct and none at the tip; as a Linux-only check it
  would make Risk 1 visible to the suite, which neither `#[must_use]`
  nor the `find` can. Recorded as an observation, not a request.
- `/dev/shm` holds no `keepclone-*` files now (the result's 22 from
  2026-09-21 are gone).

## Round 2 (on eb105d44)

The branch was replayed onto `ed6bec4d` (the new main tip) by
cherry-picking its six commits in order. The storage fixes are folded
into `test(storage)` and the toolbox fix into the last commit, which
alone carries `Closes T090`. `git rebase -i --autosquash` was not used:
this git is 2.34, where autosquash needs `-i`, and interactive rebase
is not available here. The new tip's tree matches the old tip plus the
two fixes.

The fixes, in the review's order:

1. The guard's module doc now says what is and is not seen: one
   connection over a WAL file keeps working after the file is
   removed; two connections fail with `SQLITE_IOERR_FSTAT`; a
   rollback-journal write gets `SQLITE_READONLY_DBMOVED`; a reopen by
   path reads an empty database. `path()`'s doc is reworded.
2. New test `a_stale_file_that_cannot_be_cleared_stops_the_test`: it
   puts a directory at `<name>-wal`, wraps `TemporaryDatabase::at` in
   `catch_unwind`, and removes the directory before asserting.
3. `written()` in storage's tests now spells the three names itself
   (`path`, `{path}-wal`, `{path}-shm`). `files()` is removed from the
   guard: nothing else used it.
4. The toolbox paragraph now says `editor_write_cost`'s tmpfs arms
   write to `/dev/shm` whatever `TMPDIR` says, and that a killed run
   leaves files there too.

Gate at `eb105d44`, with every `.rs` touched first:

- `cargo fmt --check`: clean.
- clippy: clean.
- `cargo test --no-fail-fast` with an empty `TMPDIR`: 1395 passed,
  0 failed, 53 ignored (87 result lines). `find` prints nothing.
- `what_a_view_costs_at_scale` in release: ok; `find` prints nothing.
- Both greps print only the guard.
- The diff-stat over bindings, `Cargo.toml` and `Cargo.lock` since
  `ed6bec4d` prints nothing.

The two surviving mutations were re-run on
`cargo test -p keepclone-storage --test storage`, then reverted:

| Mutation | Tests that now go red |
|---|---|
| M2: `SUFFIXES` without `"-wal"` | 4 red: both removal tests, the stale-clearing test and the new panic test |
| M3: clearing panics only on `ErrorKind::Other` | 1 red: `a_stale_file_that_cannot_be_cleared_stops_the_test` |

The reviewer's first finding is not acted on: `editor_write_cost`
hard-codes `/dev/shm`, which macOS does not have. It is left for the
result's Follow-up.

## Review round 2 (on eb105d44)

Same reviewer, worktree detached at `eb105d44`, every `.rs` touched
before each build, agent2 target. Read `git diff 6b89453b..eb105d44 --
core doc`: storage's `tests/storage.rs`, the guard, `doc/toolbox.md`
only.

```yaml
cargo fmt --check: clean
cargo clippy --all-targets -- -D warnings: clean
cargo test --no-fail-fast, TMPDIR empty: 1395 passed, 0 failed,
  53 ignored (87 result lines); find -name '*.sqlite*': nothing
grep temp_dir() / '"-wal", "-shm"': only the guard
diff-stat ed6bec4d..eb105d44 over bindings, Cargo.toml, Cargo.lock,
  mobile, frontend, doc/adr: nothing
M2 (SUFFIXES without "-wal"), storage --test storage: 4 red (both
  removal tests, the stale-clearing test, the new panic test)
M3 (clearing panics only on ErrorKind::Other): 1 red,
  a_stale_file_that_cannot_be_cleared_stops_the_test
```

Both mutations reverted; worktree clean.

The reworded module doc matches what round 1 observed: one WAL
connection unseen (application_view under M4), two connections
`SQLITE_IOERR_FSTAT` (account_sync under M4, extended code 1802),
a rollback-journal write `SQLITE_READONLY_DBMOVED` (M6, 1032), a reopen
by path an empty database (M5). `path()`'s doc reads cleanly. The
toolbox paragraph names `/dev/shm` for the tmpfs arms and says a killed
run leaves files in either place, which is true. `written()` spells the
three names; `files()` is gone with no remaining caller. No history
narration in the added lines.

Leaving the macOS `/dev/shm` point to the result's Follow-up is fine:
it is outside T090 and only matters once a Mac runs the measurement.

**Verdict: accept.**
