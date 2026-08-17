# Execution Log

## 2026-08-03 — agent — picked the task up mid-flight

The retirement half was already done outside the task, by hand: all four
orphan docs are absent from the working tree, and the last of them,
`frontend/doc/next-iteration.md`, was retired earlier today after a sweep
confirmed each of its open items had a task and created `F041` for the one
that did not. `10-description.md`, `20-prompt.md` and `30-plan.md` were
rewritten to say so before this run started.

Ran the greps the prompt asks for before touching anything. The remaining
scope is larger than the plan assumed.

**Found:** `CLAUDE.md`'s "Start here" omits `doc/roadmap/`,
`doc/encryption.md` and `doc/recovery.md`, as recorded. `README.md` already
points at the roadmap — that link was added in the same by-hand pass that
retired `next-iteration.md`.

**Not anticipated by the plan:** 17 task files still cite the other three
retired docs as evidence, and three tasks *instruct their executor to go
read one*:

- `F006/20-prompt.md` and `30-plan.md` — "doc/roadmap.md line 14 gives the
  German string; use it directly". The string is `Leere Notiz verworfen`.
- `T010/20-prompt.md` and `30-plan.md` — "see doc/continue.md for the
  `docker compose down -v` caveat".
- `D004` — description, prompt and plan all lean on "continue.md's test
  command runs the whole client suite".

Those three are broken rather than merely stale: an executor following them
cannot get what they are sent for. This is the same defect the task exists
to fix, in files the plan did not think to look at, so it is in scope under
the existing acceptance criterion rather than an expansion of it. Plan
updated with the extra steps rather than executing past it silently.

**Decision — annotate, do not delete.** For `next-iteration.md` this
morning the citations were dropped, because every task carrying one also
carried a live source for the same fact. That does not hold here.
`doc/roadmap.md` was the user's own handwritten backlog, and a citation to
it is the only record that an item came from the user directly rather than
from an agent inventory. Deleting 15 of those would destroy provenance that
`git show 721ef0b^:doc/roadmap.md` can still produce. So each becomes
`(retired; git 721ef0b^)` — verifiable, and visibly not a live path.

**Next:** recover the three facts from git into the tasks that need them,
annotate the evidence citations, add the three missing "Start here" entries,
and document the retired-source convention once in `ROADMAP.md` so the
annotation reads as a convention rather than as damage.

## 2026-08-03 — agent — implemented

Did all five steps. `roadmap.py status` and `overview` stay clean at 79
tasks; no schema field changed, so nothing could have broken there, but the
run confirms the files still parse.

`doc/planning/` citations in `D001`'s `40-log.md` and `50-result.md` were
deliberately left alone. The log is append-only by `instructions.md`, and
both are records of what was true when written — the same reason ADRs keep
superseded reasoning. They describe the retired docs in the past tense
already.

## 2026-08-03 — agent — reversed the annotate decision on the user's call

The user rejected keeping the citations. Their rule: a pointer to a doc that
no longer exists is noise, and the roadmap already carries everything needed
— so references survive only in tasks whose status is final, where the
record is closed and rewriting it would be dishonest.

That reverses the "annotate, do not delete" decision two entries above, and
goes further than it: the sweep now covers `inventory.md` as well, which the
previous entry had deferred as its own change. 45 non-final tasks lost a
citation; the three final ones (`D001`, `D003`, `D006`) keep theirs.

Four tasks were left with an empty Evidence section, all of them items that
existed only because the user had asked for them in the handwritten backlog:
`D009`, `F006`, `F023`, `F024`. Each was given evidence grounded in live
code instead — the absent l10n setup, the flat GridView, the editor's
dispose path, the absent image assets — checked against the tree, not
assumed.

The `ROADMAP.md` section documenting the annotation convention was removed
with it; there is no convention left to document.

**Note for the reviewer.** Two rules of `instructions.md` collide on this
file. The user's rule says a non-final task carries no reference to a
retired doc, and `D005` is at `review`. The file-semantics rule says
`40-log.md` is append-only and previous entries are never rewritten. This
entry takes append-only as the stronger of the two, because it is a
structural constraint on the file type rather than a policy about citations,
so the earlier entries keep their paths. Say so at review if the policy
should win instead.
