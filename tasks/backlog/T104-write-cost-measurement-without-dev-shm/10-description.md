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
read at eb105d44:
  core/crates/keepclone-sync/tests/editor_write_cost.rs
    :26-30 tmpfs_database -> TemporaryDatabase::in_directory(
           Path::new("/dev/shm"), "keepclone-sync")
    :125, :203-205 the Disk::Tmpfs arms of the typing measurement
    :330-337 the "tmpfs" place of the per-write measurement
  doc/toolbox.md:147, :197-222 - the measurement's row; it names the
    tmpfs arms' files as the other place to look when a disk fills
```

The arms exist to separate SQLite's own work from the wait for the
disk. On a Mac the same separation needs a RAM disk the test would
have to make, or the arm is skipped with a line saying so.

**When it matters.** Nothing runs the measurement off Linux today; the
iOS shell (`F037`, v5) is where a Mac first joins, and the phone run
(`TMPDIR=/data/local/tmp`) is Android, which has `/dev/shm` only on
some builds (not checked).

## Open questions

- **Skip or substitute.** The default: where `/dev/shm` is not a
  directory, the tmpfs arms print that they were skipped and the disk
  arms run. The alternative, a RAM disk on macOS (`hdiutil` +
  `diskutil`), is setup the test cannot undo if it is killed.

# Goal

The measurement runs to its end on any host the repository is worked
on, and says which arms it could not run.

# Acceptance Criteria

- `cd core && cargo test --release -p keepclone-sync --test
  editor_write_cost -- --ignored --nocapture --test-threads=1` ends
  green where `/dev/shm` does not exist (shown by pointing the arm at
  a missing directory on Linux), printing the skipped arms.
- On Linux the output is as before.
- `doc/toolbox.md`'s row says what the measurement does without
  `/dev/shm`.

# Evidence

- `T090`'s `40-log.md` (review) and `50-result.md`, Findings,
  2026-09-27
- `core/crates/keepclone-sync/tests/editor_write_cost.rs:26-30`
  at eb105d44
