# Roadmap

This directory contains the canonical project roadmap.

The roadmap is **Git-native**, **AI-friendly** and **human-readable**.

The repository is the single source of truth. Any generated artifacts (CSV, JSON, dashboards, reports, etc.) are derived from this directory and MUST NOT be edited manually nor committed to version control.

## Structure

```text
roadmap/
├── ROADMAP.md
├── schema.yml
├── task-meta.schema.json
├── instructions.md
├── epics/          E01 … E17, one directory each
├── gen/            generated artifacts, untracked
├── milestones/     v1 … v5, one directory each
└── tasks/          one directory per task, in three tiers
    ├── <id>-<slug>/    the working set: ready, in-progress, review, blocked
    ├── backlog/        not started
    └── archive/        done, deprecated, cancelled
```

Status is metadata; the tier is derived from it. `00-meta.yml` records
where a task stands, `../cairn/roady/bin/roady task organize` moves the directory to
match, and `../cairn/roady/bin/roady task check` — which the pre-commit hook runs —
refuses a commit where the two disagree. The tiers and why they are not
one folder per status are in [`00-RULES.md`](00-RULES.md).

`../cairn/roady/bin/roady roadmap status` is how you see the board by status (add `-d`
for details incl. dependencies), and `../cairn/roady/bin/roady task path <ID>` is how
you find one task without knowing its tier.

## Purpose of Each File

| File                    | Purpose                                                 |
| ----------------------- | ------------------------------------------------------- |
| `schema.yml`            | Defines the data model and validation rules.            |
| `task-meta.schema.json` | The task half of `schema.yml`, in a form editors check. |
| `instructions.md`       | Defines the workflow for humans and AI agents.          |

`task-meta.schema.json` follows `schema.yml` rather than competing with
it: the prose stays the source of truth, and a field added there has to be
added here too or editors will report it as disallowed. `.vscode/settings.json`
maps it onto `tasks/**/00-meta.yml`, so the mapping reaches every tier.

## Tools

`../cairn/roady/bin/roady roadmap` reads this directory and answers questions about it.
It needs Python 3 and PyYAML, and never writes a roadmap file.

```sh
../cairn/roady/bin/roady roadmap next          # what should I work on?
../cairn/roady/bin/roady roadmap next --json
../cairn/roady/bin/roady roadmap status        # where does every task stand?
../cairn/roady/bin/roady roadmap status -d     # ... with details incl. dependencies
../cairn/roady/bin/roady roadmap status -d --sort milestone   # ... in the milestone's order
../cairn/roady/bin/roady roadmap overview      # generates a csv with all details
```

`next` proposes the highest ranked task that no unfinished dependency is
blocking, with the reason it won and the skill to run on it. It ranks by
milestone order, then task status, then the milestone's `tasks:` order,
then ICE.

`status` prints one line per task — milestone id, task id, status,
holder, title — so `| grep ready` and `| grep '^v1 '` answer the
questions the status folders used to answer by their names. The holder
is the worktree and branch working on the task, derived from the local
branches, so the board says who is on what before the work is merged.

`overview` writes every task — all of `00-meta.yml` plus the full
`10-description.md` — to `gen/tasks.csv`.

[`bin/doc/roadmap.md`](../cairn/roady/doc/reference/roadmap.md) documents details, and
[`bin/README.md`](../cairn/roady/README.md) the tool the group sits in.

## Workflow

Tasks move through the following lifecycle:

```text
backlog
    ↓
ready
    ↓
in-progress
    ↓
review
    ↓
done
```

Additional states:

* blocked
* deprecated
* cancelled

Task status is stored in `00-meta.yml`, and nowhere else.

## Design Principles

* One task per directory.
* One source of truth.
* Keep metadata structured and documentation in Markdown.
* Long-term knowledge belongs in project documentation (ADRs, architecture docs, developer docs).
* Task-specific execution knowledge belongs in the task directory.
* Preserve repository history instead of overwriting it.
* Prefer small, focused tasks over large, multi-purpose tasks.
