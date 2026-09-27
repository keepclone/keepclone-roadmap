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
