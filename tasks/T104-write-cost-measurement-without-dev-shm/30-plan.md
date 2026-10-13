# Plan: T104

## Open to veto

Prepared under a lead with the maintainer away. Each row is a default
taken without asking; a veto changes the plan before execution.

| # | Question | Default taken | Why | Alternative |
| --- | --- | --- | --- | --- |
| 1 | Without `/dev/shm`: skip the tmpfs arms, or run something in their place? | Skip them, and print one line saying which and why | The arm's figure means "a file, no device wait"; nothing else on a Mac means that without setup | RAM disk (`hdiutil` + `diskutil`): setup a killed run leaves behind, and no Mac to try it on |
| 2 | Fall back to the system temporary directory? | No | On a Mac it is on the disk: the row would print disk figures under the label `tmpfs`, which reads as a real tmpfs figure | Fall back and relabel the row; it then repeats the disk arm |
| 3 | Fall back to `:memory:`? | No | `what_one_editor_operation_costs` already runs a `mem` arm; `where_the_file_backed_write_note_time_goes` is about a file by its name | Run `:memory:` under a `mem` label in the second test: new output on Linux too, against criterion 2 |
| 4 | What decides "no /dev/shm"? | `/dev/shm` is not a directory | The finding's case (macOS has no such path); one check, no write probe | Try to create the file and skip on any error: hides a real permission fault |
| 5 | How is the absent case shown on Linux? | A probe edit, not committed: the tmpfs directory's path changed to one that does not exist, the measurement run, the edit reverted | No new knob for one check; the reviewer repeats it with the same edit | An environment variable naming the tmpfs directory: a knob `doc/toolbox.md` would carry for ever, used only to prove this task |
| 6 | A new test in the plain `cargo test`? | None | The measurement is `#[ignore]`d by design; a skip decision on one path is not worth a default-run test | A small non-ignored test of the decision: changes what `cargo test` runs |
| 7 | A trap entry for "macOS has no /dev/shm"? | No | The toolbox sentence is where a person running the row looks; nothing in product code can trip on it | A `trap:` block on the measurement file |

No SIGNAL: each row has an obvious default.

## Analysis

```yaml
the file: core/crates/keepclone-sync/tests/editor_write_cost.rs
  (crate keepclone-sync; not keepclone-core/tests, whose
   keystroke_over_a_session puts every database under TMPDIR)
the one use of /dev/shm, in the whole repository:
  :27-31  tmpfs_database() -> TemporaryDatabase::in_directory(
            Path::new("/dev/shm"), "keepclone-sync")
its two callers:
  :126    measure(), Disk::Tmpfs -> Some(tmpfs_database())
          called by what_one_editor_operation_costs, :204-206
          ("200B tmpfs", "5KB tmpfs", "100KB tmpfs")
  :331-338 where_the_file_backed_write_note_time_goes,
          for place in ["disk", "tmpfs"]
the three other #[ignore] tests in the file use no tmpfs:
  what_a_tiny_committed_write_costs, what_emptying_the_log_costs,
  what_a_typed_character_adds_to_the_stored_note
what happens without /dev/shm today:
  TemporaryDatabase::at removes stale companions; a missing directory
  gives NotFound, which it ignores, so the guard is made.
  Device::at -> Storage::open(location) fails, and the support code
  panics on it (support/mod.rs, unwrap_or_else(|e| panic!("{e}"))).
  what_one_editor_operation_costs panics after its three disk arms and
  prints no table; where_the_file_backed... prints its disk line and
  panics. The row ends red.
the helper: core/crates/keepclone-storage/tests/support/
  temporary_database.rs, included by #[path] into every crate's tests
  (T090). in_directory is the only thing this file needs from it.
docs that name /dev/shm or tmpfs:
  doc/toolbox.md:207-218  /dev/shm is the one exception to TMPDIR,
                          and where a killed run's files are
  doc/toolbox.md:328-368  the row: "on a file, on tmpfs and in memory"
  core/doc/architecture/*: no tmpfs figure recorded anywhere
```

The recorded figures do not change meaning. `storage.md` ("What a
keystroke waits for") records file figures and `sync.md` the byte
figures of the typed-character arm; neither comes from a tmpfs arm, and
on Linux every arm runs as before.

## Implementation Strategy

One decision, in one place in the measurement file: whether the tmpfs
directory is there. Both callers ask it. Where it is not:

- `what_one_editor_operation_costs` leaves out its three tmpfs readings
  and prints one line saying the tmpfs arms were skipped, naming the
  directory and that it is not a directory on this host.
- `where_the_file_backed_write_note_time_goes` runs its disk place and,
  in place of the tmpfs line, prints the same kind of skip line.

Where `/dev/shm` is a directory, nothing printed changes: no skip line,
the same labels in the same order.

The directory stays `/dev/shm`, written once (row 5: no environment
variable). The shape of the code — an `Option` from the tmpfs factory,
a filtered list of arms, a constant for the path — is the executor's,
inside the Boundaries.

Rejected on the way: the rows 1-3 of the veto table, and changing
`TemporaryDatabase::in_directory` to fall back on its own (the helper
is shared by every crate's tests, and a silent fallback there would put
a tmpfs label on a disk file).

## Files to Modify

| File | Why |
| --- | --- |
| `core/crates/keepclone-sync/tests/editor_write_cost.rs` | the skip decision, its two callers, the skip lines; the doc comment on the tmpfs factory says what happens without the directory |
| `doc/toolbox.md` | the row at `:328` says what the measurement does without `/dev/shm`; the paragraph at `:207-218` says the tmpfs files are there only where the host has `/dev/shm` |

## Task Checklist

1. Check the assumptions under Definition of done against the tree.
2. Run the probe of row 5 on the unchanged tree: the row ends red.
   That is the evidence that the probe can fail.
3. Make the change in `editor_write_cost.rs`.
4. Run the probe again on the changed tree, then revert the probe edit.
   Claim: with the tmpfs directory absent, the measurement runs to its
   end, green, and prints which arms it skipped and why.
5. Run the row once with `/dev/shm` present. Claim: the same arms and
   row labels as a run of the unchanged tree, and no skip line. The
   numbers are the host's and are not compared.
6. Edit `doc/toolbox.md` (both places).
7. Run the toolchain lines below.

Each claim is carried by the measurement itself, run through its
`doc/toolbox.md` row (`editor_write_cost`, `--ignored`). Which tests
the probe runs — the whole row, or the two that use tmpfs by name — is
the executor's choice; the plain run of step 5 is the whole row.

## Boundaries

- **Only `editor_write_cost.rs` and `doc/toolbox.md` change.** No
  product code, no message, no binding, no shell.
- **`core/crates/keepclone-storage/tests/support/temporary_database.rs`
  does not change.** Every crate's tests include it by `#[path]`;
  `T103` (ready) and `T105` (backlog) are the tasks about it.
- **`core/crates/keepclone-sync/tests/support/mod.rs` does not
  change.** `Device::at` panicking on a failed open is right for every
  other caller.
- **What `cargo test` runs does not change.** Every test in the file
  stays `#[ignore]`d; no new test is added there or anywhere.
- **The output on Linux with `/dev/shm` does not change**: the same
  arms, labels, columns and order.
- **No substitute arm.** No temporary-directory or `:memory:` fallback
  printed under a tmpfs label, no RAM disk (veto rows 1-3).
- **No environment variable or other knob** for the tmpfs directory
  (veto row 5). The probe edit is not committed.
- **The three tests without tmpfs are not touched**, and no recorded
  figure in `core/doc/architecture/` is edited.

## Definition of done

Product checks, from `doc/toolbox.md`, each run from `core/`:

```sh
cd core && cargo fmt --check
```

```sh
cd core && cargo clippy --all-targets -- -D warnings
```

```sh
cd core && cargo test
```

```sh
cd core && cargo test --release -p keepclone-sync \
    --test editor_write_cost -- --ignored --nocapture --test-threads=1
```

The last line once as the row stands, and again for the probe of row 5.

No Mac is available. The case without `/dev/shm` is shown on Linux by
the probe: the path in the source changed to one that does not exist,
which is what the code sees on macOS. That the rest of the measurement
runs on a Mac is not shown (Risks).

Assumptions about the tree, to check before the first edit:

- `/dev/shm` appears in one source file,
  `core/crates/keepclone-sync/tests/editor_write_cost.rs`, once,
  inside `tmpfs_database`.
- `tmpfs_database` has exactly two callers: `measure` (`Disk::Tmpfs`)
  and `where_the_file_backed_write_note_time_goes`.
- In `doc/toolbox.md`, `/dev/shm` and the tmpfs arms are named only in
  the paragraph at `:207-218` and the row at `:328`.
- No page under `core/doc/architecture/` records a tmpfs figure.
- The host this runs on has `/dev/shm` as a directory.

## Risks

- **A Mac fails somewhere else.** Only the `/dev/shm` path is shown;
  something else in the measurement could still fail on macOS. That
  surfaces when a Mac first runs the row (`F037`), as a new finding.
- **A `/dev/shm` that is a directory but not writable** still panics.
  That is a real fault on that host and stays loud (veto row 4).
- **The skip line changes the Linux output** if it is printed
  unconditionally. Step 5 shows it is not.
- **The full row takes three to six minutes**, and the host is shared.
  The claims here are about which lines print and that the run ends
  green, not about the figures, so the load does not change them.
- **`B224` (backlog) names this file** as its source of figures; it
  reads the typed-character arm, which this task does not touch.
