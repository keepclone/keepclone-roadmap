# Plan

## Open to veto

Prepared under a lead on 2026-10-13, with the maintainer away, at main
cec38c62 and T103's commit 3f84e811. Each row is a default taken; the
lead or the maintainer may overturn it.

| # | Point | Default taken | Why |
| --- | --- | --- | --- |
| V1 | Wanted at all | Yes | CI and every worktree run Linux; the alternative (close the task, record the observation in the guard's doc) leaves the fault unseen |
| V2 | How an open connection is seen | Read `/proc/self/fd`; a link that resolves to the guard's file, its `-wal` or its `-shm` is an open handle | std alone; sees every thread's handles; T090's throwaway detector found 84 of 84 in M4 and none at the tip |
| V3 | Where it runs | `#[cfg(target_os = "linux")]`; elsewhere `Drop` is as today | `/proc/self/fd` is Linux's; Android is its own `target_os` and runs none of these tests |
| V4 | Fail or log | Panic, only when `!std::thread::panicking()` | A log fails nothing; a panic during an unwind aborts the test binary |
| V5 | A handle another thread is closing | Wait for it: poll the scan until no handle is left, up to a bound, and fail only after that | The actor tests' threads let go of their session a moment after the guard drops (Analysis); waiting needs no product change, and a handle kept on the test's own thread never closes, so it still fails |
| V6 | The bound | 5 s, the actor tests' own bound for "a thread answers" (`A_WHILE`) | Long enough that a loaded machine never reaches it in a passing test; the cost is paid only by a failing test and by the probe test |
| V7 | Removal and panic order | Remove the three files first, then panic | A red test still leaves nothing under `TMPDIR` (T090's point) |
| V8 | Path comparison | The guard's directory, canonicalized, joined with the file name | `/proc` links are resolved paths; a `TMPDIR` reached through a symlink would otherwise match nothing, silently |
| V9 | `depends_on` | `[T103]`; the lead sets it in `00-meta.yml` | The actor tests are the one known case of a session on another thread; until T103 lands they are not under the guard, and "the whole suite stays green" would not cover them |
| V10 | A test the check turns red that is not an actor test | Fixed in this task by binding the guard before what opens the file, as T090 did, no assertion changed; one that needs product code is reported to the lead instead | Same kind of fix T090 made at 15 sites; none is known today |
| V11 | `doc/toolbox.md` | Not edited | Its paragraph says where files go, which does not change; T104 (ready) edits the same paragraph |

No SIGNAL: each point has a default grounded in the code or in T090's
measurements.

## Analysis

```yaml
guard: core/crates/keepclone-storage/tests/support/temporary_database.rs
  TemporaryDatabase { path: String }   absolute under temp_dir(), or
                                       a directory the caller passes
  Drop: removes "", -wal, -shm; never panics (its doc says why)
  std alone, #![allow(dead_code)]
included by #[path] into:
  keepclone-storage   src/lib.rs (#[cfg(test)]), tests/storage.rs
  keepclone-sync      tests/support/mod.rs
  keepclone-core      tests/storage.rs, tests/live_session.rs,
                      tests/support/mod.rs, tests/support/two_devices.rs
  binding             tests/second_device.rs; src/lib.rs after T103
lints: the file is compiled into storage's and the binding's library
  test builds, where the workspace denies unwrap_used and expect_used
  (core/Cargo.toml:49-50) and forbids unsafe_code
```

**What T090 measured.** A scan of `/proc/self/fd` in `Drop` found no
open handle at drop over the whole suite at eb105d44, and 84 under
mutation M4. A file opened by SQLite shows as a link to its resolved
path; after removal the link reads `<path> (deleted)`, so the scan has
to run before the files are removed.

**What T103 adds** (3f84e811, `core/bindings/flutter/src/actor.rs`,
`mod tests`). `Actor::spawn` starts a thread that opens `Storage`,
builds the `Session` and serves until every sender is dropped; nothing
keeps its `JoinHandle`. Each test declares `database` first, so the
`Actor` (or the slot holding it) drops before the guard, but the
thread then ends on its own time and drops the session after. Tests
that leave a live or dying session behind at the guard's drop:

```yaml
live session, ended by the last sender's drop:
  a_command_puts_its_events_on_the_sink_before_it_answers
  a_second_start_re_subscribes_and_re_installs_the_store
  a_sink_whose_isolate_went_away_does_not_stop_the_next_start
  a_store_that_cannot_be_reached_is_unavailable_and_not_internal
  an_adapter_that_threw_is_a_refusal_and_not_a_panic
  one_start_over_a_dead_actor_starts_a_core_that_serves_its_sink
  a_start_over_a_live_actor_keeps_its_session_and_opens_nothing
session dropped while the thread unwinds a panic:
  a_panic_on_the_actor_thread_answers_rather_than_hanging
  a_fresh_start_the_database_refuses_answers_that_and_leaves_no_actor
    (and the previous test through a_slot_holding_a_dead_actor, whose
     wait on is_alive() ends when the inbox drops, which can be before
     the session does)
no session left at drop:
  the refused starts (ahead, without the log, no directory): the
  thread drops Storage before it answers; this_builds_schema closes
  its Storage; the process slot ACTOR is never filled by a test
```

With a check that fails at once, these go red or flaky. With V5's wait
they pass, and the guard removes the files after the session closes,
so the rule in its doc then holds.

**Other suites.** No other test that holds the guard hands a
connection to another thread: the threads in `plain_http.rs` and
`note_index.rs` (scoped) hold no `Storage`, and the tokio tasks in
sync's tests serve sockets. Every other guard is bound before its
opener (T090).

**Rejected ways to see an open connection:**

- **A `-wal` or `-shm` still there.** SQLite removes both on the last
  clean close of a WAL file, but a rollback-journal connection has
  neither, and a test may write them by hand (`storage.rs`'s
  `written`).
- **SQLite's own API.** It answers per connection; the guard holds
  none and includes no SQLite crate.
- **A lock probe.** POSIX locks belong to the process, so the guard's
  own process never sees its own connection's lock.

**Rejected ways to keep the actor tests green:**

- **Panic at once, and join the actor thread in the tests.** The test
  cannot reach the thread: `Actor` keeps no `JoinHandle`, and giving
  it one is a product change for a test's sake.
- **A wait in the actor tests' own `Database`.** Repeats the scan in a
  second place; the next test with a thread would need it again.

## Implementation Strategy

1. In the guard's `Drop`, on Linux and when the thread is not
   unwinding: scan for an open handle over the three files; while one
   is there and the bound has not passed, sleep briefly and scan
   again. During an unwind there is no scan and no wait: the test has
   already failed.
2. Remove the three files as today.
3. If a handle was still open at the bound, panic with a message that names the path, says a
   connection over it was still open, and says to hold the guard at
   least as long as what opens the file.
4. Rewrite the module doc's rule paragraph and the `Drop` doc: what is
   checked, the bound, that it waits for other threads, that it does
   not check off Linux or during an unwind.
5. Add the tests in `keepclone-storage/tests/storage.rs`.

The scan uses std only (`read_dir`, `read_link`); an entry that
vanishes or cannot be read between the two calls is skipped, since
other tests open and close files in the same process at the same time.

## Files to Modify

```yaml
core/crates/keepclone-storage/tests/support/temporary_database.rs:
  the scan, the wait, the panic; the module doc and Drop doc
core/crates/keepclone-storage/tests/storage.rs:
  the tests below, Linux-only
any test file the check turns red (V10): the guard's binding moved
  before its opener, nothing else
```

## Task Checklist

- [ ] Check the assumptions below against the tree, with T103 landed.
- [ ] Add the scan, the wait and the panic to the guard's `Drop`.
- [ ] Rewrite the guard's docs (step 4).
- [ ] Add the tests; run each against a mutation that should turn it
      red (the executor picks the mutations).
- [ ] Run the Definition of done; fix any V10 site.
- [ ] Write `40-log.md` and `50-result.md`.

What has to be shown; the first four by tests in
`keepclone-storage/tests/storage.rs`, on Linux only, the last by the
binding's suite:

- A guard dropped while a connection over its file stays open on the
  same thread fails, with a message naming the path.
- That failure still removes the database, its `-wal` and its `-shm`.
- A connection another thread closes within the bound does not fail
  the drop, and the files are gone after it.
- A guard dropped during an unwind with a connection still open does
  not abort the process (the test binary keeps running).
- Every actor test in the binding passes, unchanged, with the check
  in place.

## Boundaries

- **No product code.** Nothing under `core/crates/*/src` or
  `core/bindings/flutter/src` outside a `#[cfg(test)]` module changes;
  `Actor` gains no `JoinHandle` or wait.
- **No message, `api.rs`, `frb_generated.rs`, binding, Dart or
  `mobile/` change.** Nothing is regenerated.
- **No assertion in an existing test changes**, and no existing test
  is removed or renamed. A V10 fix moves a binding and nothing else.
- **`core/bindings/flutter/src/actor.rs` is not edited**, `mod tests`
  included: the wait is in the guard so these tests need nothing.
- **The guard keeps std alone**: no new dependency in any
  `Cargo.toml`, no `unwrap` or `expect` in it (it compiles into two
  library test builds under the workspace lints), no `unsafe`.
- **The guard's public surface stays**: `new`, `in_directory`, `at`,
  `path`, and the panic in `at` on a stale file it cannot remove.
- **Off Linux the guard behaves as today.**
- **`doc/toolbox.md` is not edited** (V11).

## Definition of done

Product checks (`doc/toolbox.md`), from the repository root, each on
its own:

```bash
cd core && cargo fmt --check
```

```bash
cd core && cargo clippy --all-targets -- -D warnings
```

```bash
cd core && cargo test
```

Assumptions about the tree, to check before the first edit:

- T103 has landed: `core/bindings/flutter/src/lib.rs` declares the
  guard under `#[cfg(test)]`, and `actor.rs`'s test `Database` holds a
  `TemporaryDatabase`.
- The guard file is as at cec38c62 (last changed by e2abd23e).
- The guard is included by `#[path]` from the eight places listed in
  Analysis and no other.
- No test outside the actor tests holds a `Storage` or a `Session` on
  a thread other than the one that drops its guard.
- No actor test fills the process slot `ACTOR` with a live actor.

## Risks

- **A test goes red that reading did not find.** The first run of the
  suite with the check shows it; the fix is V10's, or a line to the
  lead if it needs product code.
- **A loaded machine reaches the bound in a passing actor test.** It
  would show as an occasional red actor test with the guard's message.
  The bound is the one those tests already give a thread to answer.
- **The scan misses a handle.** A `/proc` link carries the resolved
  path; a guard whose path is reached through a symlink or is relative
  would match nothing and pass silently (V8).
- **A plain file handle counts as a connection.** A test holding a
  `std::fs::File` over the path at drop fails the same way. That is the
  same fault and is fine; the message should not claim it is SQLite.
- **The suite gets slower.** One directory read per guard dropped, and
  the probe test's wait once per run.
