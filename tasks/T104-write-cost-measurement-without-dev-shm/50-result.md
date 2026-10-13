# Result: T104

## Commit

Committed on `test/T104-write-cost-measurement-without-dev-shm` as
`535608fe`, parent `82006e5f` (rebased without conflict from
`975d5e12` on `ee640e40`, the reviewed commit), with the maintainer's
permission passed on by the lead:

```text
test(core): let the write-cost measurement finish without /dev/shm

The editor_write_cost measurement put its tmpfs arms in /dev/shm,
which macOS does not have, so there two of its tests panicked part-way
and the row ended red. Where /dev/shm is not a directory, those arms
are now skipped with one line naming them and why; every other arm
runs. Nothing stands in for the tmpfs: on a Mac the temporary
directory is on the disk, and its figures would read as tmpfs ones.
On Linux the output is as before.

Closes T104
```

Steps the lead took over: `roady task start`, `roady task review` and
the store commit. The log and this result are written, not committed.

## Summary

`editor_write_cost.rs` asks one question, `has_tmpfs()` (is `/dev/shm`
a directory), in the two tests that use the tmpfs. Where it is not,
`what_one_editor_operation_costs` leaves out its three tmpfs arms and
prints one `skipped …` line after the table, naming them;
`where_the_file_backed_write_note_time_goes` prints the same kind of
line in place of its tmpfs line. No arm stands in for the tmpfs (veto
rows 1-3). `doc/toolbox.md` says so in both places the plan named.

Where to look: the partition of the arms in
`what_one_editor_operation_costs`, which keeps their order, and the
two `doc/toolbox.md` paragraphs.

## Acceptance Criteria

Every run is the row's command from `core/`:
`cargo test --release -p keepclone-sync --test editor_write_cost --
--ignored --nocapture --test-threads=1`. The probe is the plan's row 5:
the tmpfs path in the source changed to `/dev/shm-absent-T104`, which
does not exist; not committed, reverted after each run
(`git grep absent-T104` finds nothing at `975d5e12`). Outputs are in
the session's scratchpad, named below.

### 1. Without `/dev/shm`, the row ends green and prints which arms it skipped and why

```yaml
probe on the unchanged tree (ee640e40), T104-base-probe.txt:
  exit: 101, "test result: FAILED. 3 passed; 2 failed"
  what_one_editor_operation_costs: panicked after its three disk arms,
    no table: "unable to open database file:
    /dev/shm-absent-T104/keepclone-sync-2820783-12.sqlite"
    (support/mod.rs:159)
  where_the_file_backed_write_note_time_goes: printed its disk line,
    then panicked the same way
  so: the probe can fail; it is the case the finding describes
probe on the changed tree, T104-changed-probe.txt:
  exit: 0, "test result: ok. 5 passed; 0 failed"
  the table: 200B, 5KB, 100KB disk and 200B, 5KB, 100KB mem, then
    "skipped 200B tmpfs, 5KB tmpfs, 100KB tmpfs:
     /dev/shm-absent-T104 is not a directory on this host"
  the second test: its disk line, then
    "skipped tmpfs: /dev/shm-absent-T104 is not a directory on this host"
  the three tests without tmpfs: ran and printed as before
```

### 2. On Linux with `/dev/shm`, the same arms and rows as before, and no skip line

```yaml
unchanged tree (ee640e40), T104-base-plain.txt:
  exit 0, 5 passed; table rows in order 200B/5KB/100KB disk,
  200B/5KB/100KB tmpfs, 200B/5KB/100KB mem; "disk:" and "tmpfs:"
  lines in the second test; 72 lines after the build
changed tree (975d5e12's content), T104-changed-plain.txt:
  exit 0, 5 passed; the same nine table labels in the same order,
  the same header, the same "disk:" and "tmpfs:" lines, the same five
  test names in the same order; 72 lines after the build, each label
  on the same line number as on the base
  "skipped": no line
```

The figures are the host's and were not compared.

### 3. `doc/toolbox.md` says what the measurement does without `/dev/shm`

```yaml
the paragraph on TMPDIR (now :207-220): "On a host without /dev/shm,
  such as macOS, those arms are skipped and every file it makes is
  under TMPDIR."
the row (headed at :330, paragraph ending :361): "The tmpfs arms run
  only where /dev/shm is a directory. On a host without it, such as
  macOS, each test that has them prints a skipped … line naming them
  and every other arm runs. No other directory stands in for the
  tmpfs ..."
could fail: neither sentence is on the base; git diff ee640e40 --
  doc/toolbox.md shows both as added lines
```

## Changes

| File | What it now does |
| --- | --- |
| `core/crates/keepclone-sync/tests/editor_write_cost.rs` | `TMPFS` names `/dev/shm` once; `has_tmpfs()` decides; `print_tmpfs_skipped` prints the line; the first test holds its arms as data and runs only those the host can; the second skips its tmpfs place |
| `doc/toolbox.md` | both places that name `/dev/shm` say what happens on a host without it |

## Tests

```yaml
at 535608fe, after the rebase onto 82006e5f:
  cd core && cargo fmt --check: clean
  cd core && cargo clippy --all-targets -- -D warnings: clean
    (T104-rebase-clippy.txt)
  cd core && cargo test --no-fail-fast:
    108 test binaries, 1936 passed, 0 failed, 62 ignored
    (T104-rebase-cargo-test.txt). No test added; every test in the
    file stays #[ignore]d
  the measurement row, plain: 5 passed, the same nine labels in the
    same order, no skip line (T104-rebase-plain.txt)
at 975d5e12, before the rebase:
  fmt and clippy clean (T104-clippy.txt); cargo test 107 binaries,
  1922 passed, 0 failed, 62 ignored (T104-cargo-test.txt)
the measurement row: four runs at 975d5e12's content and its base,
  under Acceptance Criteria
on a Mac: not run; none available (the plan's Risks)
```

## Documentation

`doc/toolbox.md`, both places. No recorded figure in
`core/doc/architecture/` changed: none comes from a tmpfs arm. No trap
entry (veto row 7).

## Follow-up

None.
