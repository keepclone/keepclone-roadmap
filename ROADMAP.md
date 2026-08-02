# Roadmap

This directory contains the canonical project roadmap.

The roadmap is **Git-native**, **AI-friendly** and **human-readable**.

The repository is the single source of truth. Any generated artifacts (CSV, JSON, dashboards, reports, etc.) are derived from this directory and MUST NOT be edited manually nor committed to version control.

## Structure

```text
roadmap/
├── ROADMAP.md
├── schema.yml
├── instructions.md
├── mapping.md
├── migration.md
├── bin/            tools that derive artifacts from this directory
├── epics/          E01 … E16, one directory each
├── gen/            generated artifacts, untracked
├── milestones/     v1 … v5, under their status folder
└── tasks/          one directory per task, under its status folder
```

Status folders exist only once something is in them, because Git cannot
track an empty directory. Today that means `2-ready` and `4-backlog`.

## Purpose of Each File

| File              | Purpose                                                       |
| ----------------- | ------------------------------------------------------------- |
| `schema.yml`      | Defines the data model and validation rules.                  |
| `instructions.md` | Defines the workflow for humans and AI agents.                |
| `mapping.md`      | Defines how the legacy CSV roadmap was migrated here.         |
| `migration.md`    | Records what that migration did: the legacy id map and the decisions taken. |

## Generating a Task Overview

`bin/task-overview.py` writes every task — all of `00-meta.yml` plus the
full `10-description.md` — to `gen/tasks.csv`, sorted by lifecycle status
and then by ICE score. It excludes the execution files (prompt, plan, log,
result), which are task memory rather than roadmap data.

```sh
doc/roadmap/bin/task-overview.py
```

It needs Python 3 and PyYAML, and reports inconsistencies it can see —
status not matching its folder, duplicate ids, missing required files — on
stderr while still writing the CSV.

## Where to Start

`milestones/2-ready/v1-make-it-usable/description.md` is the current
milestone: what it contains, why, and the order its 34 tasks run in.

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

Task status is stored in `00-meta.yml` and mirrored by the directory structure.

## Design Principles

* One task per directory.
* One source of truth.
* Keep metadata structured and documentation in Markdown.
* Long-term knowledge belongs in project documentation (ADRs, architecture docs, developer docs).
* Task-specific execution knowledge belongs in the task directory.
* Preserve repository history instead of overwriting it.
* Prefer small, focused tasks over large, multi-purpose tasks.
