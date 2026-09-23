# Result — D017

## Commit

Repository — committed on `doc/D017-a-components-value-for-mobile`
as `46b3ce5` (cut from main at `340f469`):

```text
doc(roadmap): stop calling the board's components the registries' word

The slices page said a registry's component is also what the roadmap's
components field means. The board now has its own list (mobile, web,
android, ios beside backend, frontend and meta) and no value for core,
so the two words part: this page names the four registries and points
at the store's schema.yml for the other.

D017
```

Store — proposed for the lead's batch commit, not committed:

```text
chore(roadmap): give the board a word for work in the phone shell

components offered backend, frontend and meta, so every unit of the
phone shell said frontend and the field told two client trees apart
from nothing. The vocabulary gains mobile, android, ios and web; mobile
and web are the defaults, frontend is for work reaching every shell,
core included. Every task in every tier and every epic that said
frontend now says mobile, with no per-task judgement.

Closes D017
```

## Summary

- The store's `schema.yml` defines seven values under `allowed:` and
  says in the task `components` description what each covers, which
  are the defaults, and that a core task takes `frontend`. The epic
  field points at the task field instead of naming a two-sided world.
- `task-meta.schema.json` enumerates the same seven values.
- A line-scoped rewrite renamed `frontend` to `mobile` inside the
  `components` field of every task (all three tiers) and every epic,
  and nothing else.
- `doc/architecture/slices/README.md` no longer equates a registry's
  component with the board's field.

## Changes

```yaml
store:
  schema.yml:             task and epic components descriptions, the
                          allowed list
  task-meta.schema.json:  the enum and the description
  00-meta.yml files:      341, one components line each
  epic meta.yml files:    16, one components line each
  D017:                   40-log.md, 50-result.md
repository:
  doc/architecture/slices/README.md: the C4-container line
```

Counts (store at `c25bd82`, identical to the preparation's `1132b75`):

```yaml
files carrying frontend at baseline:  357 of 370 (341 tasks, 16 epics)
rewrite, first run:                   357 of 370 files changed
rewrite, second run:                  0 of 370 files changed
changed lines, all one-for-one:
  "  - frontend" -> "  - mobile":                        353 (337 + 16)
  "components: [frontend]" -> "components: [mobile]":     3
  "components: [backend, frontend]" -> "[backend, mobile]": 1
files carrying mobile afterwards:     357
```

Already modified in the store before this task started — the lead
commits only their components hunk, or commits after their owners:

```yaml
T068: 00-meta.yml (status: in-progress), untracked 40-log.md, and
      an untracked 50-result.md that appeared during execution
T073: 00-meta.yml (status: in-progress), untracked 40-log.md, and
      an untracked 50-result.md that appeared during execution
B095: clean at baseline and at the rewrite; its 00-meta.yml now
      differs only in the components line
```

## Tests

The plan's done gate, from the store's root unless marked:

```yaml
1 no components field holds frontend:   no output
2 files carrying mobile:                357 = baseline frontend count
3 diff against the snapshot, tasks and epics: only components lines
4 files added or removed by the rewrite: none (341 + 16 differ)
5 second run:                           0 of 370 files changed
6 JSON enum: [backend, frontend, mobile, android, ios, web, meta]
7 roady roadmap status:                 exit 0
8 roady task check:                     no findings
9 "also what the roadmap" in the slices README (checkout): no output
  cairn arch check (checkout):          exit 0, the same 10 notices as
                                        the baseline
```

Gate line 1 is worth running again just before the store commit: an
executor that writes its whole 00-meta.yml from an older copy would put
`frontend` back.

## Documentation

- Updated: the store's `schema.yml` (the rule's one home) and the
  slices README.
- Left alone, as planned: `instructions.md`, root `CLAUDE.md`,
  `doc/areas.yml`, roady and cairn (neither validates the values).
- `frontend/doc/architecture.md` line 15 ("the client tasks are the ones
  carrying `components: frontend`") is now wrong; `frontend/` is a
  read-only reference, so it stays for F117.

## Follow-up

- Existing core tasks now read `mobile` (the migration's no-judgement
  rule); only new core tasks take `frontend`. Re-labelling the old ones
  would be a separate, judged task if anyone wants the field to answer
  "core" for history.
- D017's status is still `ready`: the lead moves it through review.
