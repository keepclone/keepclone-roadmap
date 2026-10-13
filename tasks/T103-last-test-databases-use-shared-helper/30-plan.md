# Plan

## Open to veto

Prepared under a lead on 2026-10-13, with the maintainer away. Each row
is a default taken; the lead or the maintainer may overturn it.

| # | Point | Default taken | Why |
| --- | --- | --- | --- |
| V1 | `AFile` in `notes.rs` | Out of the task: B183 (f350cebc) removed it; one copy is left | Nothing in `notes.rs` makes a file at cac8f57f |
| V2 | Title and abstract in `00-meta.yml` still say "two" | Left for the lead; proposed title "Give the binding's last test-database copy the shared clean-up helper", abstract as in `10-description.md` | The preparer writes only the score fields there |
| V3 | Whether a `src/` unit test may include the guard | Yes | T090 does it in `keepclone-storage/src/lib.rs:17-19`; T097 includes it from the binding's `tests/` |
| V4 | Where the module line goes | `core/bindings/flutter/src/lib.rs`, `#[cfg(test)]` `#[path]`, as storage's `lib.rs` does | `lib.rs` is the crate's module list; inside `mod tests` the path would resolve under `src/actor/tests/`, which does not exist |
| V5 | Shape of the test `Database` | Keep `Database`, holding a `TemporaryDatabase`, with a `path()` method; `bound`, `unopened` and `ahead` stay | Smallest change to the call sites; the criterion says "holds" |
| V6 | Prefix | `keepclone-actor`, unchanged | File names keep their shape |
| V7 | `doc/toolbox.md`'s prefix list (`keepclone-core-…`, …) | Not edited | The list is a sample; its sentence becomes true without it |
| V8 | F152's in-file `Keychain`, `second_device.rs` | Not counted | A secret-store copy, and a test that already uses the guard |

No `duplicate_mod` question arises: the binding's library test binary
includes the guard once, and `tests/second_device.rs` is a separate
crate.

## Analysis

```yaml
copy: core/bindings/flutter/src/actor.rs, mod tests (line 603 on)
  struct Database { path: String }            1662-1667
  Database::bound / unopened / ahead          1669-1707
    unopened: temp_dir()/keepclone-actor-<pid>-<n>.sqlite,
              its own `static NEXT: AtomicU32`; clears nothing
  impl Drop for Database: removes "", -wal, -shm   1709-1715
  callers: `database.path.clone()`, `&database.path`,
           `elsewhere.path` (about 12 sites in the module)
  AtomicU32 is imported (line 609) for NEXT alone
guard: core/crates/keepclone-storage/tests/support/temporary_database.rs
  TemporaryDatabase::new(prefix) -> same name shape under TMPDIR,
  stale files cleared first (panics if one cannot be removed);
  path() -> &str; Drop removes the three files; #![allow(dead_code)]
precedent for a src/ include:
  core/crates/keepclone-storage/src/lib.rs:17-19
    #[cfg(test)]
    #[path = "../tests/support/temporary_database.rs"]
    mod temporary_database;
precedent for the binding reaching it:
  core/bindings/flutter/tests/second_device.rs:17
    #[path = "../../../crates/keepclone-storage/tests/support/temporary_database.rs"]
    (81 columns; rustfmt leaves it)
```

What the copy does that the guard does not: `bound` (migrate and write
a settings id) and `ahead` (write `user_version` 999 into the header).
Both are this module's setup and stay. What the guard does that the
copy does not: clear a stale file, `-wal` or `-shm` under the name
before use.

`#[path]` on a module declared in `lib.rs` resolves against `src/`, so
the binding's `lib.rs` takes the same string `second_device.rs` uses
from `tests/`.

## Implementation Strategy

1. In `core/bindings/flutter/src/lib.rs`, declare the guard as a
   `#[cfg(test)]` `#[path]` module, as `keepclone-storage/src/lib.rs`
   does, with a one-line comment saying why the file is shared.
2. In `actor.rs`'s tests, `Database` holds a `TemporaryDatabase` made
   by `TemporaryDatabase::new("keepclone-actor")` in `unopened`, and
   exposes `path()`. Its own counter and its `Drop` go; `AtomicU32`
   leaves the import if nothing else uses it.
3. Call sites read `path()` instead of the field.

Rejected:

- **Module line inside `mod tests`.** In a non-`mod.rs` file the path
  resolves under `src/actor/tests/`, a directory that does not exist.
- **Module line at the top of `actor.rs`.** Works, but `lib.rs` is
  where the crate lists its modules and where the storage crate put
  the same line.
- **Replace `Database` with `TemporaryDatabase` and free functions.**
  More churn at each call site for no gain.
- **Keep the copy with a comment naming the guard.** The include is
  precedented (V3), so the fallback the task allowed is not needed.

## Files to Modify

```yaml
core/bindings/flutter/src/lib.rs:   the #[cfg(test)] #[path] module line
core/bindings/flutter/src/actor.rs: the test Database holds the guard;
                                    its own counter and Drop go
```

No file under `core/crates/*/src`, no message, no `api.rs`, no
generated file, no doc.

## Task Checklist

- [ ] Check the assumptions below against the tree.
- [ ] Add the module line to the binding's `lib.rs`.
- [ ] Make `Database` hold the guard; remove its counter and `Drop`.
- [ ] Point the call sites at `path()`.
- [ ] Run the Definition of done; check `TMPDIR` for `keepclone-actor-*`
      after the binding's tests.
- [ ] Write `40-log.md` and `50-result.md`.

What has to be shown:

- Each actor test asserts what it asserted before, and passes.
- The binding's tests leave no `keepclone-actor-*` file under `TMPDIR`.
- The copy's path field, counter and `Drop` are gone.

## Boundaries

- **No code under `core/crates/*/src`.** Not `notes.rs`, not storage's
  `lib.rs`.
- **The guard file is not edited.**
  `core/crates/keepclone-storage/tests/support/temporary_database.rs`
  is shared by every crate's tests, and T105 owns its next change.
- **No message, `api.rs`, `frb_generated.rs` or Dart change.** The
  binding's surface does not move; nothing is regenerated.
- **No assertion in `actor.rs`'s tests changes**, and no test is added,
  removed or renamed. Only the `Database` helper and the reads of its
  path change.
- **`bound` and `ahead` keep their setup**: migrate, the settings id
  under `ACCOUNT_SETTINGS_ID_KEY`, `user_version` 999 at header offset
  60.
- **`a_file_that_cannot_be_created_is_still_cannot_open` stays as it
  is.** Its path names a directory that does not exist; no file is made
  and it is not a copy.
- **No `Cargo.toml` change.** The guard uses std alone.
- **No doc change** (V7).

## Definition of done

Product checks (`doc/toolbox.md`), from the repository root:

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
```

Assumptions about the tree at cac8f57f, to check before the first edit:

- The binding's test `Database` is at `actor.rs:1662-1715`, and nothing
  outside `actor.rs`'s `mod tests` names it.
- `AtomicU32` in `actor.rs`'s tests is used by `Database::unopened`'s
  counter alone.
- The binding's `src/` declares no `temporary_database` module yet.
- No other file in the workspace removes a test's `.sqlite`, `-wal` or
  `-shm` by hand: a search for `remove_file` and `temp_dir` under
  `core/` (outside `target/`) finds only the guard and `actor.rs`.
- `cargo expand --lib`, which the binding's generator runs, does not set
  `cfg(test)`, so the new module is not in what the generator parses.

## Risks

- **The relative path is wrong.** The build fails at the module line
  with "file not found for module"; the string is the one
  `tests/second_device.rs` uses, and both resolve from a directory one
  level under `core/bindings/flutter/`.
- **A stale file under a `keepclone-actor-*` name cannot be removed.**
  The guard panics at the start of a test, where the copy would have
  read the stale file. That is the guard's intended behaviour (T090).
- **T105 reaches these tests next.** Once the binding uses the guard,
  T105's check for a connection still open at drop applies to the
  actor tests, whose actor threads hold a session over the path. Not
  this task's to settle; T105's preparation should know it.
