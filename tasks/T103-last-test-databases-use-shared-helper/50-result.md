# Result — T103

## Commit

Committed on `test/T103-last-test-databases-use-shared-helper` with the
lead's permission. Cut from main 558094d1 as 3f84e811, then rebased onto
main cec38c62 with no conflict; the tip is a3fd0a86:

```text
test(core): clear an earlier run's files before the actor tests use them

The binding's actor tests kept their own copy of the test-database
clean-up: an own counter and Drop, and nothing cleared before use. A
-wal a killed run left under the same name would be read as the new
database's own, and the next fix to the shared guard would not reach
the copy. The tests' Database now holds that guard.

Closes T103
```

Under a lead: the lead runs `roady task start` and `roady task review`
and commits the store; this session wrote the log and this file only.

## Summary

The Flutter binding's actor tests now take their database files from
the shared guard (`TemporaryDatabase`,
`core/crates/keepclone-storage/tests/support/temporary_database.rs`),
included once from the binding's `lib.rs` as a `#[cfg(test)]` `#[path]`
module, as storage's own `lib.rs` does. The test `Database` keeps its
setup (`bound`, `unopened`, `ahead`) and holds the guard; its own path
field, counter and `Drop` are gone. Look at `actor.rs`'s `Database`
(around line 1663) and the five-line module in `lib.rs`.

## Acceptance Criteria

```yaml
- criterion: actor.rs's test Database holds a TemporaryDatabase (prefix
    keepclone-actor) instead of its own path, counter and Drop, and its
    tests assert what they asserted before
  evidence:
    - git diff 558094d1 -- core/bindings/flutter/src/actor.rs:
        `path: String` -> `file: TemporaryDatabase`; `static NEXT:
        AtomicU32` and `impl Drop for Database` removed; `AtomicU32`
        left the import; `unopened` calls
        `TemporaryDatabase::new("keepclone-actor")`
    - grep '\.path\b|AtomicU32|NEXT|remove_file|impl Drop for Database'
        in actor.rs after the change: only `path()` calls remain
    - every other diff line is a read of the path: `database.path
        .clone()` -> `database.path().to_owned()`, `&x.path` ->
        `x.path()`. No `assert` changed what it compares; the one
        assert touched (`a_start_over_a_live_actor_keeps_its_session_
        and_opens_nothing`) reads the same path through `path()`
    - binding unit tests: 24 passed on the base (558094d1) and 24
        passed after, the same 24 names (both listings compared)
  shows: met. The diff would show the field, counter and Drop if
    they were still there.
- criterion: a run of the binding's tests leaves no keepclone-actor-*
    file under TMPDIR
  evidence:
    - TMPDIR is unset here, so the directory is /tmp
    - before the full `cargo test`: `ls -la /tmp | grep -c
        keepclone-actor` -> 0; after it -> 0
    - the same was 0 before and after the base run of the binding's
        tests
  shows: met. This held on the base too, because the copy's Drop
    removed its files; the check catches a regression (a Database
    whose files nothing removes), not the new behaviour. The new
    behaviour, a stale file cleared before use, belongs to the guard
    and is tested in keepclone-storage's tests/storage.rs
    (a_stale_file_under_the_name_is_cleared_before_the_path_is_handed_out)
- criterion: the core's lint gate is clean
  evidence: cargo clippy --all-targets -- -D warnings, exit 0, no
    warning; no duplicate_mod lint (the binding's library test binary
    includes the guard once; tests/second_device.rs is its own crate)
  shows: met
```

## Changes

```yaml
core/bindings/flutter/src/lib.rs: a #[cfg(test)] #[path] module
  `temporary_database` pointing at storage's shared guard, with a
  comment saying why the file is shared
core/bindings/flutter/src/actor.rs: the test Database holds a
  TemporaryDatabase and exposes path(); its counter, Drop and the
  AtomicU32 import are gone; call sites read path()
```

## Tests

All from `core/` in the build slot, at the tip a3fd0a86 (on cec38c62).
The same three gave the same answers at 3f84e811 before the rebase:

```yaml
cargo fmt --check: clean
cargo clippy --all-targets -- -D warnings: clean, exit 0
cargo test --no-fail-fast: exit 0; 107 test binaries, 1922 passed,
  0 failed, 62 ignored (the ignored are the live-sync tests and
  measurements, ignored by design)
binding unit tests (keepclone_flutter lib): 24 passed, same as base
keepclone-actor-* files under /tmp: 0 before the run, 0 after
```

Not run: the binding's generator (`flutter_rust_bridge_codegen
generate`). The new module is `#[cfg(test)]`, like `actor.rs`'s own
`mod tests`, and is plain std Rust; nothing the generator reads changed
and nothing was regenerated.

## Documentation

None changed (the plan's V7). `doc/toolbox.md`'s list of prefixes is a
sample and stays true.

## Follow-up

None new. The plan's risk stands for T105: once the actor tests hold
the guard, T105's check for a connection still open at drop applies to
them, and their actor threads hold a session over the path.
