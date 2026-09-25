# Log

## The milestone id is read from `meta.yml`, not from the directory

roady's loader (`roadmap/loading.py`, `_load_milestones`) takes the id
from the record's `id:` field; the directory name is kept only as the
milestone's `name` and path. A task names its milestone by that id in
its own `milestone:` line, done and archived tasks included (the check
has no exception for a terminal status). So the re-id was the record's
`id:` line plus 287 task lines, and nothing else; the directory was
renamed with it to keep the schema's `<id>-<slug>` pattern. `v2.0`,
`v2.1` and `v3` sort correctly under roady's `natural_key`.

## `tasks: []` is refused by `task place`

The new milestone was first written with `tasks: []`; `roady task
place` refuses that shape ("an entry per line is the shape this
edits"). A bare `tasks:` is accepted and filled line by line.

## `roady roadmap next` offers B115, not B144, and no order changes that

roady ranks by milestone, then **status**, then position in the
milestone's list (`roadmap/ranking.py`, `Candidate.sort_key`; the
status rank is `WORKABLE_STATUSES`, ready first). B115 is `ready` and
B144 `backlog`, so B115 wins whatever the list says. No ordering field
reaches past status; what changes the answer is B144 becoming `ready`
when its preparation lands, after which both are ready and B144's
earlier place in v2.0 ranks it first. Not hacked.

## Commits in the store

```yaml
10d7dc7: chore(roadmap): re-id milestone v2 as v2.0, version 1 of the app
95302a9: chore(roadmap): open v2.1 for what can follow version 1
b2981c9: chore(roadmap): cut v2.0 to what version 1 cannot ship without
```
