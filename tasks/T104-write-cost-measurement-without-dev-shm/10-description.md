# Let the write-cost measurement finish on a host without /dev/shm

# Abstract

The editor's write-cost measurement, run by hand rather than in the
ordinary tests, puts some of its databases in /dev/shm, a memory-backed
folder Linux has and macOS does not, so on a Mac it fails instead of
measuring. Nothing runs it off Linux yet; it matters once the iOS app
(F037) brings a Mac in.

# Context

Found in `T090`'s review, 2026-09-27 (its `40-log.md`: "`editor_write_
cost`'s tmpfs arms hard-code `/dev/shm`, which macOS does not have: the
ignored measurement fails there, where the old `/tmp/` rewrite was a
silent no-op. Only matters once a Mac runs it"; repeated in its
`50-result.md`, Findings).

```yaml
read at d7065f1f:
  core/crates/keepclone-sync/tests/editor_write_cost.rs
    :27-31 tmpfs_database -> TemporaryDatabase::in_directory(
           Path::new("/dev/shm"), "keepclone-sync")
    :126, :204-206 the Disk::Tmpfs arms of
           what_one_editor_operation_costs
    :331-338 the "tmpfs" place of
           where_the_file_backed_write_note_time_goes
  what fails without /dev/shm: Storage::open on the missing directory,
    unwrapped in the test support's Device (support/mod.rs), so those
    two tests panic part-way; the other three use no tmpfs
  doc/toolbox.md:207-218 - where test databases go; names /dev/shm as
    the one exception to TMPDIR
  doc/toolbox.md:328-368 - the measurement's row; "on a file, on tmpfs
    and in memory"
```

The arms exist to separate SQLite's own work from the wait for the
disk: a file on tmpfs still goes through the file system and the
write-ahead log, but no write waits for a device. The in-memory arm
beside them (`:memory:`) has no file at all.

No figure recorded in the docs comes from a tmpfs arm: `storage.md`,
"What a keystroke waits for", gives the file figures, and `sync.md`
the byte figures of the typed-character arm, which uses no tmpfs.

**When it matters.** Nothing runs this measurement off Linux today, and
it has no phone row (the phone row in `doc/toolbox.md` runs
`keystroke_over_a_session`, which uses `TMPDIR` only). The iOS shell
(`F037`, v5) is where a Mac first joins.

Decided (default, open to the maintainer's veto; `30-plan.md`): **skip,
do not substitute.** Where `/dev/shm` is not a directory, the tmpfs
arms print one line saying they were skipped and why, and every other
arm runs. Rejected: a RAM disk on macOS (`hdiutil` + `diskutil`), which
is setup the test cannot undo if it is killed; the system temporary
directory, which on a Mac is on the disk and would print disk figures
under a tmpfs label; `:memory:`, which the measurement already runs as
its own arm.

# Goal

The measurement runs to its end on any host the repository is worked
on, and says which arms it could not run.

# Acceptance Criteria

- Where `/dev/shm` is not a directory, the measurement's row in
  `doc/toolbox.md` ends green and prints which arms it skipped and why.
- On Linux with `/dev/shm`, the measurement prints the same arms and
  rows as before, and no skip line.
- `doc/toolbox.md` says what the measurement does without `/dev/shm`,
  in its row and where it names `/dev/shm` as the exception to
  `TMPDIR`.

# Evidence

- `T090`'s `40-log.md` (review) and `50-result.md`, Findings,
  2026-09-27
- `core/crates/keepclone-sync/tests/editor_write_cost.rs:27-31`
  at d7065f1f
