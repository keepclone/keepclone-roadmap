# Plan — D019

## The rule text

In the store's `schema.yml`, task `components`: add `core` to
`allowed:` (eight values), and in the description replace the
sentence "The core, the core/ tree, has no value of its own: a core
task reaches every shell, so it takes `frontend`" with:

```yaml
            `core` is the Rust core, the core/ tree: the document
            model, the sync engine, the wire, the application API, and
            the core's own docs and tests.
            `mobile` is the Flutter shell, the mobile/ tree. `web` is
            the web shell (F099 and its units). These two are the
            defaults for shell work. A task with a core half and a
            shell half carries both, `core` and the shell's value.
            ...
            `frontend` is the shells' UI layer across every shell,
            Dart and web alike. It should be rare: use it only when a
            task is really more general than one shell.
```

`task-meta.schema.json`: the enum gains `core`, after `backend`. The
epic description already points at the task field and does not change.

## The classification rule

For each task carrying `mobile`, in every tier:

```yaml
core:          the work is in core/ — Rust, the wire, the sync engine,
               the document model, the application API, the core's docs
               and tests. A regenerated Dart binding
               (mobile/packages/keepclone_core) and fakes or fixtures
               that follow a changed message are not a shell half.
core + mobile: the task also changes what a screen does — mobile/lib,
               its tests — or its goal names a shell behaviour beside
               the core's answer.
mobile:        shell work, and every case in doubt.
web:           F099, F092, F095, B036, by the maintainer's decision.
```

Evidence, in this order: the title and abstract; the Goal and the
paths the description, plan and result name; for a finished task, the
files the commit that closed it touched in the repository (read with
`git log --grep` in the checkout, read-only). A task finished before
the core existed (F096) was worked in the Dart client in `frontend/`,
a shell, and stays `mobile` even where it was about sync or the wire.

## The script

`D017b-rewrite_components.py` in the scratch directory, run from the
store's root. It carries the three id sets, and, like `D017`'s, edits
only the `components:` line and the list items directly under it, in
block or inline form:

- a task in a set that carries `mobile` has that item replaced, in
  place, by `core`, by `core` and `mobile`, or by `web`
- an epic's `core`, `mobile` and `web` are set to what the union of
  its tasks' components holds of those three, after the tasks'
  rewrite; its other values are left alone
- a file already in that state is not written, so a second run
  changes nothing

## Boundaries

- Only the `components` field changes in a meta file; not `updated:`.
- No roady command that writes, other than the `roady task new` that
  made this task. The milestone line and the `v2` order entry for
  D019 are line edits by hand.
- Another agent's task directory changes only in its components line;
  its other files, modified or not, are left exactly as they are.
- No commit, stage or push; the lead commits the batch.

## Done gate

Run from the store's root. `<snapshot>` is the copy of `tasks/` and
`epics/` taken right after `roady task new`, before any edit.

```sh
# 1. no components field holds a value outside the eight
python3 -c '...'   # every tasks/**/00-meta.yml and epics/*/meta.yml
#    -> no finding
# 2. only components lines differ from the snapshot
diff -r <snapshot>/tasks tasks; diff -r <snapshot>/epics epics
#    -> only "  - core|mobile|web" items and inline components lines,
#    except D019's own files and files another agent changed since
#    the snapshot, each named in the result
# 3. the script is idempotent
python3 <scratch>/D017b-rewrite_components.py   # -> 0 of N files changed
# 4. the four web tasks
grep -A3 '^components' $(for i in F099 F092 F095 B036; do roady task path $i; done | sed 's|$|/00-meta.yml|')
#    -> web, and no mobile
# 5. the board
roady roadmap status > /dev/null    # exit 0
roady task check                    # clean
```
