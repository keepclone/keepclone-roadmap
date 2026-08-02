# Roadmap Workflow Instructions

Version: **1.0**

This document defines how roadmap items are created, prepared, executed, reviewed and completed.

The repository is the **single source of truth**.

Data structures are defined in `schema.yml`.

---

# Principles

## Repository First

Everything required to understand, execute and review a task MUST exist inside the repository.

Generated artifacts (CSV, JSON, dashboards, reports, etc.) are derived from the repository and MUST NOT be edited manually.

---

## Source of Truth

The canonical source of truth is:

1. `00-meta.yml`
2. repository contents
3. project documentation

A task lives in one directory, `tasks/<id>-<slug>/`, whatever its status.

The status stored in `00-meta.yml` is the only record of it. Changing a status is a one-line edit, never a directory move.

To see the board by status, use `bin/roadmap.py status`.

---

## Long-term vs Execution Knowledge

Long-term project knowledge belongs into project documentation.

Examples:

* ADRs
* architecture documentation
* developer documentation
* user documentation

Task-specific execution knowledge belongs into the task itself.

Examples:

* execution logs
* implementation plan
* execution prompt
* execution result

---

# Task Lifecycle

Every task progresses through the following states.

```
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

Additional terminal or temporary states:

* blocked
* deprecated
* cancelled

---

# Status Definitions

## backlog

The task exists but is not yet prepared for execution.

Required:

* `00-meta.yml`
* `10-description.md`

Typical work:

* refine description
* split task
* merge duplicate tasks
* assign milestone
* assign epic

---

## ready

The task has been prepared and can immediately be executed.

Required:

* `20-prompt.md`
* `30-plan.md`

Typical work:

* improve prompt
* improve implementation plan

---

## in-progress

Implementation has started.

Required:

* `40-log.md`

Typical work:

* modify source code
* update tests
* update documentation
* append execution log
* update implementation plan when necessary

---

## review

Implementation has finished and awaits review.

Required:

* `50-result.md`

Typical work:

* review implementation
* request changes
* approve task

---

## blocked

Execution cannot continue.

The reason MUST be documented in `40-log.md`.

The task SHOULD return to `in-progress` once the blocker has been resolved.

---

## deprecated

The task has become obsolete.

Examples:

* replaced by another task
* architectural change
* feature removed

---

## cancelled

The task will intentionally never be implemented.

The reason SHOULD be documented.

---

## done

The implementation has been reviewed and accepted.

No further work is expected.

---

# Task Files

## 00-meta.yml

Purpose:

Structured metadata.

Responsibilities:

* task identity
* dependencies
* planning metadata
* prioritization
* status

This file MUST always remain up to date.

---

## 10-description.md

Purpose:

Explain **why** the task exists.

Should contain:

* context
* problem
* goals
* acceptance criteria
* evidence

Should NOT contain:

* execution details
* temporary notes
* implementation history

---

## 20-prompt.md

Purpose:

Execution instructions for an AI agent.

This document may evolve before execution.

It is NOT intended as permanent project documentation.

---

## 30-plan.md

Purpose:

Execution strategy.

A good plan contains:

* analysis
* implementation strategy
* affected files
* ordered checklist
* identified risks

Plans MAY evolve during execution.

---

## 40-log.md

Purpose:

Persistent execution memory.

This document is append-only.

Never rewrite previous entries.

Never remove previous entries.

Every log entry SHOULD contain:

* timestamp
* actor
* performed action
* reasoning
* next planned step

Suitable content:

* discoveries
* failed attempts
* implementation progress
* blockers
* important decisions

---

## 50-result.md

Purpose:

Summarize the completed work.

This document is **not** an execution log.

The first section SHOULD be a Conventional Commit proposal.

Recommended sections:

* Commit
* Summary
* Changes
* Tests
* Documentation Updates
* Follow-up

---

# Planning Rules

Before creating a plan:

* read `00-meta.yml`
* read `10-description.md`
* inspect relevant source code
* inspect related documentation
* inspect dependencies

The plan SHOULD minimize:

* implementation risk
* architectural impact
* unnecessary scope

---

# Execution Rules

Before implementation:

* understand the task
* understand affected components
* understand dependencies

During implementation:

* keep `00-meta.yml` current
* append to `40-log.md`
* update `30-plan.md` if necessary
* keep documentation synchronized with code

If architecture changes:

* update ADRs

If public behavior changes:

* update user documentation

If developer behavior changes:

* update developer documentation

---

# Updating Metadata

Immediately update `00-meta.yml` whenever:

* status changes
* milestone changes
* epic changes
* dependencies change
* impact changes
* confidence changes
* ease changes
* components change

The following fields MUST NEVER change:

* `id`

The following field SHOULD only exist for migrated items:

* `legacy_id`

---

# Dependency Rules

Before execution:

Verify that all dependencies are completed or otherwise satisfied.

If execution becomes impossible:

* change status to `blocked`
* document the reason in `40-log.md`

---

# Review Rules

A reviewer SHOULD verify:

* requirements satisfied
* acceptance criteria fulfilled
* implementation quality
* tests
* documentation
* architectural consistency
* result summary

If changes are required:

* move task back to `in-progress`

Only accepted work MAY transition to `done`.

---

# Human Responsibilities

Humans are responsible for:

* prioritization
* roadmap planning
* architecture decisions
* reviewing completed work
* splitting or merging tasks
* improving descriptions
* improving prompts

---

# Agent Responsibilities

Agents are responsible for:

* following this workflow
* maintaining `00-meta.yml`
* maintaining `40-log.md`
* keeping `30-plan.md` accurate
* producing `50-result.md`
* updating relevant project documentation

Agents SHOULD avoid modifying unrelated tasks.

---

# Status Transitions

Allowed transitions:

```
backlog
    → ready
    → cancelled
    → deprecated

ready
    → in-progress
    → backlog
    → blocked

in-progress
    → review
    → blocked
    → cancelled

blocked
    → in-progress
    → cancelled
    → deprecated

review
    → done
    → in-progress

done
    (terminal)

cancelled
    (terminal)

deprecated
    (terminal)
```

---

# Guiding Principle

Descriptions explain **why**.

Plans explain **how**.

Logs explain **what happened**.

Results explain **what changed**.

Metadata describes **the current state**.
