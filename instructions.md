# Roadmap Workflow Instructions

Version: **3.0**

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

A task lives in one directory, `<id>-<slug>/`, in one of the three tiers under `tasks/` that `00-RULES.md` defines.

The status stored in `00-meta.yml` is the only record of it. The tier is derived from that status, never the other way round: `roady task organize` moves the directory and commits nothing, naming what will — the task's next transition, or for a finished task a pathspec commit — so the move and the status edit land in one commit; and `roady task check` reports a task whose location and status disagree.

To see the board by status, use `roady roadmap status`.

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
* assign milestone, and its place in that milestone's order
* assign epic

---

## ready

The task has been prepared and can immediately be executed.

Required:

* `30-plan.md`

Typical work:

* improve the implementation plan
* sharpen its boundaries, its product checks and its assumptions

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

* a reviewer who did not write the change judges the evidence against
  the acceptance criteria (the `task-review` skill)
* send it back to the executor for more evidence or an explanation
* accept the task (the maintainer)

---

## blocked

Execution cannot continue.

The reason MUST be documented in `40-log.md`.

The task SHOULD return to `in-progress` once the blocker has been resolved,
through `roady task start <ID>`.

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
* open questions, until answered — under `# Open questions`, after
  Context; an answered one moves into Context as `Decided: …`

Should NOT contain:

* execution details
* temporary notes
* implementation history

---

## 30-plan.md

Purpose:

Everything the executing agent acts on.

A good plan contains:

* analysis
* implementation strategy
* affected files
* ordered checklist
* **boundaries** — what must not be touched, and why
* **definition of done** — the product checks the paths imply, and the
  preparer's assumptions about the current tree; never a check with its
  expected output
* identified risks

Boundaries are the plan's load-bearing half. They come out of the
preparation session with the user and are recorded nowhere else; without
them the executor rediscovers the scope, and usually redraws it.

The plan does not say how the task will be proven. The executor checks
the assumptions against its own tree before the first edit, and gives
the evidence after the change.

Plans MAY evolve during execution. A plan that no longer describes the work
is worse than no plan.

---

## 40-log.md

Purpose:

What happened during this execution, for whoever picks this area up next.

Append-only: never rewrite or remove an earlier entry.

An entry earns its place by recording something a reader could not
reconstruct from the diff:

* a dead end, and why it was abandoned
* a correction from the user
* why the plan changed
* a blocker

Not the log:

* narration of steps that worked
* timestamps and step counts
* anything restating the plan

Three kinds of knowledge leave the log entirely, because a task directory
is not where anyone looks for them:

* **a fact about how the system or a framework behaves** goes into the
  documentation of its subject — the theming doc for a theming trap — as a
  heading stating the claim, a `trap:` block carrying the code paths it is
  about, then the prose (`doc/architecture/traps/schema.yml`). The test is
  whether someone who does not know it would write wrong code. Every trap
  has a subject page: there is no global file to fall back on, and a trap
  binds the code it is about rather than the page holding it.
* **a decision whose reach outlives the task** becomes an ADR. A decision
  buried in a task description is a decision nobody will find.
* **friction — where the workflow, the tooling or the instructions got in
  the way** goes to the project's friction inbox, outside the checkout,
  one file per activity that hit it. Record it; never propose a fix from
  inside the task. It is judged later, across several tasks, by
  `workflow-retro`. The worked repository's `CLAUDE.md` says when to
  write one and cairn's own `doc/friction/00-RULES.md` is the shape.

---

## 50-result.md

Purpose:

The final state of the work, for the reviewer.

This is not an execution log and not a history. If review sends the task
back, update this file in place — never append an amendment. What the
reviewer needs is what is true now, plus what was learned and decided.

Recommended sections:

* Commit — the message; the agent commits it only with the
  maintainer's permission, and otherwise proposes it
* Summary
* Acceptance Criteria — per criterion, the evidence and what it showed
* Changes
* Tests — the product checks that ran
* Documentation
* Follow-up

---

## Artifacts

The store is a project-management record, not a file store. A task
keeps its artifacts minimal: a few images that carry a decision may be
committed. Anything else a task produces — videos, spike code, build
outputs, measurement runs — is ignored by a `.gitignore` in the task's
own directory, or kept somewhere better suited. The task records what
each artifact showed and how to make it again; once its review is
recorded, the artifact itself is not needed. `screenshots/` beside the
checkouts is for material shown outside the work, such as a settled
layout.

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
* check the plan's assumptions against the tree; a broken one is a line
  in `40-log.md`, not an escalation

During implementation:

* keep `00-meta.yml` current
* append to `40-log.md`
* update `30-plan.md` if necessary
* keep documentation synchronized with code

After implementation:

* give evidence for each acceptance criterion in `50-result.md`: any
  command, test or reading, with what it showed. Each piece MUST be able
  to fail
* run the product checks the diff touched

If architecture changes:

* update ADRs

If public behavior changes:

* update user documentation

If developer behavior changes:

* update developer documentation

---

# Scoring a Task

`00-meta.yml` carries five scores. They answer different questions and
must not be collapsed into each other.

| Field | Question | Scale |
| --- | --- | --- |
| `impact` | How much do we gain if this is done well? | 1-10 |
| `confidence` | How sure are we that doing it delivers that impact? | 1-10 |
| `ease` | How little work is it? | 1-10 |
| `evidence_confidence` | How sure are we the problem is real? | 1-10 |
| `consistency` | How far has this area drifted from the docs? | 1-10 |

`ICE` is `impact × confidence × ease`. Recompute it whenever a factor
changes.

`confidence` and `evidence_confidence` are easy to confuse. A finding can
be certain and still not be worth acting on; a speculative idea can be
certain to pay off if the speculation holds. Score them separately.

`consistency` describes the area, not the task: 1 means the
implementation there has likely drifted from the documented
architecture, 10 means it matches. It is a diagnosis, not a priority.

---

## ai_confidence

`ai_confidence` is the authoring agent's confidence that the task **as
written** will be accepted at review without its Goal or Acceptance
Criteria changing. It scores the definition, not the work.

It exists to answer one question at a glance: which tasks has somebody
actually thought through, and which ones were drafted and never
examined?

The levels are a provenance ladder, not degrees of belief. Each one
names evidence that either exists in the task directory or does not.

| | Level | What produces it |
| --- | --- | --- |
| 5 | Settled | Every open question was put to the user and answered. Each answer was checked against `doc/adr/` and the architecture docs; where it contradicts one, the task names the ADR and says the change is intended. Acceptance criteria are testable. No design branch is left to the executor. |
| 4 | Grounded | Grounded in the code and the docs, with no decision pending. What remains unknown is implementation detail that cannot change the outcome. A question closed by a default listed as open to veto lands here until the maintainer has read the list. |
| 3 | Plausible | A real finding or request, but at least one open question could still move the scope or the shape of the result. Nothing contradicts the docs, and nothing confirms it either. |
| 2 | Assumed | Drafted from a single source — a TODO, one sentence, an inventory row — without checking it against the code or the documentation. Intent is inferred. |
| 1 | Speculative | Agent-proposed and never confirmed, or a design discussion abandoned with branches still open. |

### Caps

These are not guidance. A task that meets one cannot score above it:

* an unanswered question in `10-description.md` — **3**
* contradicts an ADR without naming it — **2**

### Rules

* **Raise it only in the edit that adds the evidence.** Re-reading a
  task is not grounds for raising its score.
* **A scope change resets it.** Any edit to Goal or Acceptance Criteria
  caps it at 3 until the task is grounded again — which the same session
  satisfies if it put the open questions to the user and got them
  answered. The cap is on unexamined drift, not on the session that did
  the examining.
* **Below 5, `ai_confidence_reason` is mandatory** — one line naming
  what is missing and what would raise the score.
* **Agents set it; humans do not edit it.** `confidence` is the human's
  number, this one is the agent's. A human who disagrees says so in the
  task and lets the agent re-score. That disagreement is itself signal.
* **It never enters `ICE` and never ranks.** Its use is the inverse
  query: a `ready` task with a low `ai_confidence` is a preparation
  defect, not a low priority.

### Absence

A task with no `ai_confidence` predates the field. Nearly the whole
board is in that state, and it is the honest reading: those tasks came
out of one bulk inventory-and-review pass and have not been examined
individually. Do not backfill the field — a score invented in bulk is
exactly the noise it exists to detect. Set it when a task is next
created, prepared or updated.

---

# Updating Metadata

Immediately update `00-meta.yml` whenever:

* status changes
* milestone changes — through `roady task place <ID> --milestone v2
  --after F026`, which writes the field and the milestone's `tasks:`
  order together, and commits them; editing one by hand leaves the
  other behind
* epic changes
* dependencies change
* impact changes
* confidence changes
* ease changes
* evidence_confidence changes
* components change

Recompute `ICE` whenever `impact`, `confidence` or `ease` changes.

Re-score `ai_confidence` whenever the task definition changes.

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

A task in `review` is judged by a reviewer who did not write the change,
through the `task-review` skill. It reads the criteria, the plan, the
log, the result and the change with a fresh context.

A reviewer SHOULD verify:

* each acceptance criterion is shown by evidence that could have failed
* its own checks: tests fail when what they guard breaks, probes against
  a real tool or environment, the rules on the paths changed
* the documentation the change touched, and any it made false
* implementation quality and architectural consistency

The reviewer changes no file and no status. It ends in one of three
exits, reported to whoever started it:

* **accept** — every criterion shown; the maintainer accepts the task
* **back to the executor** — for more evidence or an explanation, each
  finding with the command and the output that showed it. The executor
  moves the task back to `in-progress`, through `roady task start <ID>`,
  answers each finding in `40-log.md` under `Review round N`, and
  updates `50-result.md` in place
* **signal** — a question that needs someone who answers for the
  product: users affected, hard to undo, wide scope, a written rule
  broken, the direction of the product. Reported to the lead, or to the
  maintainer where no lead runs

Only accepted work MAY transition to `done`, and `roady task accept
<ID>` performs that transition — status and archive, committed in the
store — and lands the branch, fast-forwarding `main` onto it. Work
`main` already holds is recorded with `--sha <repo>@<hash>` instead,
and nothing is merged.

---

# Human Responsibilities

Humans are responsible for:

* prioritization
* roadmap planning
* architecture decisions
* answering what a review or a lead brings to them
* splitting or merging tasks
* improving descriptions
* accepting a task and merging it

---

# Agent Responsibilities

Agents are responsible for:

* following this workflow
* maintaining `00-meta.yml`
* maintaining `40-log.md`
* keeping `30-plan.md` accurate
* producing `50-result.md`
* reviewing another agent's work, through `task-review`
* updating relevant project documentation

Agents SHOULD avoid modifying unrelated tasks.

---

# Status Transitions

Allowed transitions:

```
backlog
    → ready
    → in-progress          (a small task executed without a separate
                            prepare pass, still through ready: `roady
                            task start` refuses backlog)
    → cancelled
    → deprecated

ready
    → in-progress
    → backlog
    → blocked
    → cancelled
    → deprecated

in-progress
    → review
    → backlog              (the approach changed and needs re-planning)
    → blocked
    → cancelled

blocked
    → in-progress
    → backlog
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
