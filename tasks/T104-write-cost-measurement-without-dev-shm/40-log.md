# Log: T104

## Execution

Under a lead, maintainer away. The lead took over: the status changes
(`roady task start`, `roady task review`), the store commit, and the
commit in the worked repository, which this session made on the task
branch with the maintainer's permission passed on by the lead.

Branch cut from `ee640e40` (main's tip when the lead launched this),
not from `d7065f1f`, where the plan was written. Between the two,
B184, B185, T103 and D041 landed; none touches `editor_write_cost.rs`.

### The plan's assumptions, checked at ee640e40

```yaml
"/dev/shm appears in one source file, once, inside tmpfs_database":
  held. grep over *.rs *.md *.toml *.yml *.dart *.kt *.py *.sh finds
  /dev/shm in editor_write_cost.rs:30 (tmpfs_database) and in
  doc/toolbox.md only
"tmpfs_database has exactly two callers":
  held. editor_write_cost.rs:126 (measure, Disk::Tmpfs) and :338
  (where_the_file_backed_write_note_time_goes)
"doc/toolbox.md names /dev/shm and the tmpfs arms only at :207-218
 and :328":
  held, at the same lines despite D038, D039 and D028: grep finds
  /dev/shm and tmpfs at :214, :215 (the paragraph :207-218) and :334
  (the row headed at :328)
"no page under core/doc/architecture/ records a tmpfs figure":
  held. grep for tmpfs and /dev/shm under core/doc finds nothing
"the host has /dev/shm as a directory":
  held. stat /dev/shm: directory, drwxrwxrwt
```

### Order of the runs

The plan's order (probe on the base, then the change) held, but the
first run was meant as the plain baseline. A wait for its build to
finish grepped the output for `error`, which `Compiling thiserror`
matches, so the probe edit was made before the test file compiled.
That run is the probe on the unchanged tree (red, as the plan expects)
and is kept as such; the plain baseline was run after reverting the
edit. One later run started before an edit was refused (a stale Read)
was stopped before it compiled anything new and its output dropped.

### Choices inside the plan

- The skip decision is `has_tmpfs()`, one `is_dir` on the `TMPFS`
  constant (veto row 4). Both callers ask it; `tmpfs_database` keeps
  returning a `TemporaryDatabase` and is only asked where the check
  holds.
- `what_one_editor_operation_costs` now holds its nine arms as data
  and partitions them, so the skip line names exactly the labels left
  out, in the table's own words. On a host with `/dev/shm` the order
  and labels are unchanged and the skipped list is empty, so nothing
  is printed.
- The skip line comes after the table in the first test and in place
  of the tmpfs line in the second.
- 2026-10-13 review round 1 at 975d5e12: exit accept, 0 findings, no RFC; the reviewer ran the measurement row plain, with the probe on the tip (green, skip lines) and with the probe on the base (red), and the gates (1922 passed). Rebase onto 82006e5f follows, with the gates run again.
- Rebased onto 82006e5f (B186 landed), no conflict; new tip 535608fe. Gates run again: fmt and clippy clean; `cargo test --no-fail-fast` 108 binaries, 1936 passed, 0 failed, 62 ignored; the measurement row plain, 5 passed, the same nine labels, no skip line.
