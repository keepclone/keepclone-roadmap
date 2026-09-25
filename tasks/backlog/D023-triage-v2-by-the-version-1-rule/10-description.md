# Triage the v2 board by the version-1 rule

# Abstract

The v2 milestone lists every open task the transition and the reviews
filed, about a hundred and twenty, and about ninety of them are placed
after F117 with nothing saying whether they must land before version 1. So `roady roadmap status` does not read as the path
to version 1: a cosmetic finding and a data-loss bug look alike on it.
Nobody has yet sorted what a person using version 1 daily would meet
from what can come after it.

# Context

The maintainer decided on 2026-09-26: **core first; version 1 may
slip.** The order before F117 is:

```yaml
1: B144   (phase 0: bound how long a pass holds the core)
   D022   (the ADR-0038 revision, before any phase 1 code)
2: B143
3: T027   (T040 folded in)
4: F150, F151   (the sync redesign's phases 1 and 2)
5: B115, then the shell items B138, B121, B145
6: F117
phase_3: F099's first unit
```

What is not in that list is still in v2, in the order earlier sessions
left it. This pass decides, task by task, which of those belong before
version 1 and which do not.

That includes the open tasks placed **ahead** of B144 in v2's order,
which the maintainer's list does not name: on 2026-09-26 they are F126,
B042, B085, T048, F144, T071, D013, D012, B084, T072, B110, F148, B111,
B113 and B114 (F100 is the transition's umbrella). While they stand
there, `roady roadmap next` offers F126 before B144, against "core
first". Each is judged by the same rule; what passes is placed in the
maintainer's order, what fails moves with the rest.

**The rule**, for every backlog task placed after F117 in v2:

> Would a person using version 1 daily lose data, see a freeze, or hit
> it weekly?

```yaml
yes: it stays in v2, placed before F117, ordered by the maintainer's
     rule of 2026-09-26 (core first)
no:  it moves out of v2, to a v1.x milestone
```

**Where "no" goes.** The store's milestone schema gives a milestone id
as "`v` plus a number" whose numeric order is the release order
(`schema.yml`, milestone `id`). A `v1.x` id does not fit that, and the
existing v3 to v5 are content milestones (import, search and UX,
designed but not needed), not follow-up releases. So the pass first
settles, with the maintainer: create a milestone for "after version 1"
if the schema allows one (and what its id is), or else keep those tasks
in v2 placed after F117, with the milestone's order comment naming that
stretch as the post-version-1 part. Either way the board says it.

It is the first thing for the next lead, before the ordered work above:
it changes what the lead reads as next.

# Goal

`roady roadmap status` reads as the release path: what stands before
version 1 is exactly what fails the rule, in the maintainer's order,
and everything else is visibly after it.

# Acceptance Criteria

- Every backlog task in v2 after F117, and every one ahead of B144 that
  the maintainer's list does not name, is judged against the rule; the
  judgement is one line per task in the result (id, yes/no, why).
- Afterwards `roady roadmap next`, with D023 done, offers B144.
- The ones that pass the rule are placed before F117 with
  `roady task place`, core first, after the maintainer's order above.
- The rest move to the post-version-1 place the maintainer chose (a new
  milestone the schema accepts, or the named stretch after F117), with
  `roady task place` and no hand edit of an order list.
- No task's status, scope or scores change in this pass; a task whose
  scope looks wrong is noted in the result, not edited.
- `roady task check` is clean.

# Evidence

- The maintainer's decisions of 2026-09-26 (core first; version 1 may
  slip; the order before F117)
- The design note `doc/design-notes/2026-09-26-sync-off-the-command-path.md`
  ("Settled with the maintainer, 2026-09-26", order)
- `roady roadmap status` on 2026-09-26: v2 holds 116 backlog tasks
  before this filing, about ninety of them placed after F117
- The store's `schema.yml` (milestone `id`: "`v` plus a number")
