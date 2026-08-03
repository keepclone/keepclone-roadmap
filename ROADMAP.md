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
├── bin/            read-only tools over this directory, see bin/README.md
├── epics/          E01 … E16, one directory each
├── gen/            generated artifacts, untracked
├── milestones/     v1 … v5, one directory each
└── tasks/          one directory per task
```

Status is metadata, not location: a task keeps its directory from
creation to `done`, and `00-meta.yml` records where it stands.
`bin/roadmap.py status` is how you see the board by status.

## Purpose of Each File

| File                    | Purpose                                                 |
| ----------------------- | ------------------------------------------------------- |
| `schema.yml`            | Defines the data model and validation rules.            |
| `task-meta.schema.json` | The task half of `schema.yml`, in a form editors check. |
| `instructions.md`       | Defines the workflow for humans and AI agents.          |

`task-meta.schema.json` follows `schema.yml` rather than competing with
it: the prose stays the source of truth, and a field added there has to be
added here too or editors will report it as disallowed. `.vscode/settings.json`
maps it onto `tasks/*/00-meta.yml`.

## Tools

`bin/roadmap.py` reads this directory and answers questions about it. It
needs Python 3 and PyYAML, and never writes a roadmap file.

```sh
doc/roadmap/bin/roadmap.py next          # what should I work on?
doc/roadmap/bin/roadmap.py next --json
doc/roadmap/bin/roadmap.py status        # where does every task stand?
doc/roadmap/bin/roadmap.py overview      # what is on the board?
```

`next` proposes the highest ranked task that no unfinished dependency is
blocking, with the reason it won and the skill to run on it. It ranks by
milestone order, then task status, then the milestone's `tasks:` order,
then ICE.

`status` prints one line per task — milestone id, task id, status, title
— so `| grep ready` and `| grep '^v1 '` answer the questions the status
folders used to answer by their names.

`overview` writes every task — all of `00-meta.yml` plus the full
`10-description.md` — to `gen/tasks.csv`, sorted by lifecycle status and
then by ICE score. It excludes the execution files (prompt, plan, log,
result), which are task memory rather than roadmap data.

All three report the inconsistencies they can see — an unknown status,
duplicate ids, missing required files — while still answering.
`bin/README.md` documents the ranking, the skipped-task reasons and the
CSV columns in full.

## Where to Start

`milestones/v1-make-it-usable/description.md` is the current milestone:
what it contains, why, and the order its 34 tasks run in.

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
