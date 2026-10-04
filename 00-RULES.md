# Rules for maintaining this roadmap

How the roadmap directory itself is kept. Read this before changing its
structure, its schema or its tooling — not before working a task.

```yaml
working_a_task:      the task-execute skill     # roady skills path <name>
preparing_a_task:    the task-prepare skill
reviewing_a_task:    the task-review skill
arguing_a_design:    the design-sparring skill  # cairn skills path <name>
the_workflow:        instructions.md            # beside this file
the_data_model:      schema.yml                 # beside this file
this_file:           how the above are allowed to change
```

---

## Reference a task by its id, never by its path

```yaml
right: "F054, or `F054` — masonry notes list"
wrong: "tasks/archive/F054-masonry-notes-list/"
why:   "a task moves between tiers twice in its life; an id never changes"
resolve: "roady task path F054"
check:   "roady task check, and .githooks/pre-commit, which runs it"
```

Path references are already text rather than navigation — the ones that
exist are repository-absolute and are not clickable in an editor — so the
rule costs nothing and makes the directory free to reorganise.

ADRs and architecture documents already do this: 40 files name tasks by
bare id.

The `wrong:` line above is the one path reference this repository allows,
and this file is exempt by name in roady's own `task/paths.py` — a rule
has to be able to show what it forbids. Every other document writes
`<store>/tasks/<id>-<slug>/` when it has to show the shape, which is
what keeps that exemption at one entry.

---

## The task directory has three tiers

```text
tasks/<id>-<slug>/     the working set — ready, in-progress, review, blocked
tasks/backlog/         not started; milestone assignment still moves
tasks/archive/         done, deprecated, cancelled; flat
```

```yaml
top_level_is_the_working_set: "what an editor and an agent should see first"
backlog_has_no_milestone_in_the_path: "the assignment changes; the path must not"
archive_is_flat: >-
  the milestone is frozen once a task is done, but the folder stays
  collapsed. Which milestone contained what is a `roadmap status` query,
  not a directory shape — and a flat archive has no edge case for a task
  that was never placed.
```

A task moves twice in its life: into the working set when it is prepared,
into the archive when it is accepted. Both rides on a commit that touches
the task anyway.

**A move and the status change that causes it are one commit.** Splitting
them leaves a tree in which the status and the location disagree.

The tier is a function of the status, so neither move is decided by hand:

```yaml
move:   "roady task organize [<ID> ...]"
check:  "roady task check, and .githooks/pre-commit, which runs it"
```

`organize` moves each task named on its command line, or every task that
is out of place when none is named, and moving a task already in its tier
does nothing. It has no precondition on the working tree: it follows an
uncommitted status edit, which is how the two land in one commit.

`organize` commits nothing. It stages each move and prints a `left` line
for it naming the task's next transition, which commits the task's
directory in every tier — both sides of the move in that one commit. A
task in a final status has no next transition, and its line says so and
prints the pathspec commit that would.

The archive is where a finished task's text stops being edited, which is
what makes it the guard's boundary. Living task files are scanned like
any other file; a path reference inside the archive is the record of what
was true when it was written.

---

## Status lives in `00-meta.yml`, and a tool writes it

One source of truth. Not derived from commit footers — `git log` is an
event store and status is state, and rebases rewrite events. The
`Closes <ID>` footer is a cross-check, never a source.

`roady task start <ID>` sets `in-progress` — from ready, review, blocked
or in-progress already — and commits that task's directory alone in the
store. It reads the tier as well as the status: a backlog task, or a
directory in `backlog/` whatever its status says, is refused, naming
`roady task ready <ID>`; a final status, or a directory in `archive/`,
is refused as finished. Every task it takes is in the working set
already, so it never moves a directory, and a refusal writes nothing.

`ready` and `review` commit the same way, and move a directory found
out of its tier even when the status is already the one asked for:
`roady task ready <ID>` is the repair for a task left in `backlog/`.

`roady task accept <ID>` performs the whole transition — status to `done`,
move to the archive, both committed in the store — and lands the task's
branch on `main`. It refuses unless:

```yaml
- status is review
- the tip commit is not reachable from main
- the working tree holds nothing uncommitted, an untracked file
  included
- HEAD is a branch, and not behind main
- the worktree's home branch exists, is checked out nowhere else, and
  fast-forwards onto the task's branch
```

A tree with changes in it is one where "the tip commit is the work"
cannot be checked. Every precondition is answered before the first
write, so a refusal leaves both repositories exactly as it found them,
and exits 2 — an answer, not a failure.

Work `main` already holds is the exception. Where `HEAD` has nothing
ahead of `main`, `roady task accept <ID> --sha <repo>@<hash>` records
it: at least one entry names this repository, each that does names its
commit by its hash — seven or more hex characters the commit's hash
begins with, never a branch, a tag or `HEAD~n` — and `main` contains
each such commit. Nothing is merged, switched or deleted, so that path
refuses only a status other than review and an entry it cannot verify,
never an unclean tree.

A branch where no commit carries `Closes <ID>` **warns and proceeds**, and
so do commits named by `--sha` where none carries it. A cross-check that
blocked would be a second source of truth, which is the thing being
avoided.

Landing only ever moves a pointer forward: `main` fast-forwards onto the
branch, the worktree returns to its home branch, and the merged branch
is deleted. A branch that cannot fast-forward is refused, never rebased.
The store's commit is roady's own rather than an amend, because the
commit that did the work is in another repository.

---

## Ids are allocated across every branch and worktree

Three worktrees share one `.git`. An id chosen by looking at the current
working tree collides with one chosen next door, so a tool allocates it
and never a person:

```yaml
create: "roady task new --type F --slug <slug> --title \"<title>\""
rehearse: "the same line with --dry-run: it prints the id and writes nothing"
check: "roady task check, and .githooks/pre-commit, which runs it"
```

`new` reads every working tree's task directory, every local branch no
worktree holds, and every remote-tracking ref, and says how many of each
it looked at. The filesystem scan is the source that matters: a task
created in another worktree and not yet committed is in no ref at all, and
that is the window a collision opens in. A branch that is checked out
somewhere is read from that working tree rather than from its commit, so
renaming a directory clears a finding instead of waiting on the commit the
finding blocks.

The id is one past the highest of its kind, never a number a gap left
free: an id is permanent identity, and re-using one makes it mean two
tasks in the history.

The fields arrive **empty**, in schema order, and filling them in is the
agent's work — see the `task-create` skill. `new` fills `id`, `title`,
`status` and `created` and invents nothing else.

A duplicate that gets in anyway is loud in both places it can be seen.
Both tasks appear on `roady roadmap status`, marked with `⚠`, rather than
the second being dropped; and `roady task check` reports it, so the hook
blocks a commit while it stands. Fixing it is a rename.

---

## A task's branch carries its id

`<type>/<TaskID>-<slug>`, the branch name `task-execute` cuts. The id in
the name is what lets `roady roadmap status` say which worktree holds
which task, derived from the local branches with nothing recorded
anywhere. A branch that names no task is invisible to the board, and the
work it carries looks unclaimed from every other worktree.

---

## Milestone and order change together

A task's milestone lives in `00-meta.yml`; its position lives in that
milestone's `tasks:` list, and that order outranks every score. Editing one
by hand leaves the other behind, and the ordering question — *where in the
sequence?* — is the one most easily skipped.

```yaml
place:  "roady task place <ID> --milestone v2 --after F026"
where:  "--after <ID>, --before <ID>, --first, --last"
unplace: "roady task place <ID> --milestone none"
check:  "roady task check, and .githooks/pre-commit, which runs it"
```

**A milestone without a position is refused**, exit 2, naming the four
flags. A default of "append" would make the skipped half invisible, and
`--last` is one word away. `--milestone` is optional: a position flag
alone reorders the task inside the milestone it already names, because
re-typing the milestone invites a typo that moves a task silently.
`--milestone none` clears the field and takes the id out of the list; a
position alongside it is refused, and a milestone the roadmap does not
have is refused rather than created.

Every write is a line edit, so field order, `>-` block scalars and the
section comments recording why an order is what it is all survive
untouched.

`place` commits both, in one commit in the store, `chore(roadmap): place
<ID>`: the list the task leaves, the list it joins, and its
`00-meta.yml` when the milestone changes — only the files whose text it
changed. A placement that changes no file commits nothing, and says so.

The check reports **both directions** — a task naming a milestone that
does not list it, and a milestone listing a task that names another, or
none, or no task at all — one line each. There is no exception for a
terminal status: `milestone: v1` on a deprecated task claims a plan that
does not contain it, and git history keeps the record of where it sat.

---

## A question for the maintainer is an RFC

`rfcs/` holds one directory per RFC, `<id>-<slug>/` with `00-meta.yml`
and `10-body.md`, read against the `rfc:` section of `schema.yml`; the
words its signals and perspectives use are in `rfcs/vocabulary.yml`.
An RFC is a question that can stay open; an ADR is a lasting rule, and
one possible result of an RFC.

```yaml
create: "roady rfc new --slug <slug> --title \"<title>\""
move:   "roady rfc state <ID> <state>, along schema.yml's rfc flow"
check:  "roady rfc check"
list:   "roady rfc waiting, the proposed RFCs a human has not answered"
read:   "roady rfc show <ID>"
review: "roady rfc review <ID> --perspective <p> --verdict <v> --comment <c>"
count:  "roady rfc outcomes, how often an agent's review changed the outcome"
human:  "roady rfc verdict <ID> --perspective <p> --verdict <v> --comment <c>
         --recorded-by <who>, and --option <key> with accept"
signed: "roady rfc signed, every verdict ever recorded in a human's name"
```

**An agent's verdict is written by `rfc review` and by nothing else.**
The lead names the perspectives by adding pending agent rows; the
reviewing agent fills them and adds none. `rfc review` never writes a
human's row, nor a row that already has a verdict.

**A verdict in a human's name is written by `rfc verdict`, with
`recorded_by` saying who wrote it.** `kind: human` is a trace, not a
lock, and `rfc signed` lists every such verdict. A human's accept names
the option it accepts, and an accepted RFC chooses that option. Every
verdict ever recorded stays: a re-answer keeps the earlier one.

**`state` is written by `rfc state` and by nothing else.** It refuses a
move the flow does not list, and one after which the RFC would break a
rule — `accepted` without an answer, or without every required
reviewer's accept. A task waits for an RFC through the RFC's `blocks`,
never through a field on the task, and the board's commands do not
read `rfcs/`. `task check` and the hook do not run `rfc check`.

---

## What the roadmap tooling may not do

```yaml
never:
  - "encode status in a directory name"
  - "write a roadmap file from a generated artefact"
  - "modify a task other than the one it was given"
  - >-
    invent a value that needs judgement. `task new` writes the four
    fields it knows and leaves the rest empty: a default score cannot
    be told apart from a judged one.
  - >-
    stage or commit outside its own paths. `organize` stages a rename,
    because both sides staged is what makes it a rename; `new`,
    `ready`, `start`, `review` and `accept` commit their one task's
    directory in the store, in every tier, and `place` the milestone
    lists it changed and the task's `00-meta.yml` when the milestone
    changes, and `rfc new`, `rfc state`, `rfc review` and `rfc
    verdict` their one RFC's directory —
    each limited by pathspec, so what another worktree has staged
    stays staged.
  - >-
    commit or push on the maintainer's behalf. A store commit is made
    as roady, the identity in `roady.yml`; in the worked repository
    `task accept` only moves pointers forward and deletes the merged
    branch, and nothing leaves the machine.
```

Every writer says what it left. One that commits prints, under its
commit line, what the commit carried and what git still shows under the
paths it wrote and the task's directory; `organize` prints a `left` line
per move. Each left file is named with what commits it — the task's next
transition, `rfc state <ID> <its state>` for a file in an RFC's
directory, or, where no roady command does, the pathspec commit that
would.

`cairn` is read-only over the roadmap entirely, and `roady` except for
the commands named here, each of which states its preconditions and refuses rather than
guesses.

---

## Changing this workflow

Friction is recorded by whoever hit it, in the project's friction inbox,
as observation. It is judged later, across several tasks, by
`workflow-retro` — which keeps its own memory of what has already been
dismissed. Most friction is local; the point is to find what recurs.

The inbox is outside every checkout, one per project; `cairn friction
store` says where it is and
cairn's own `doc/friction/00-RULES.md` says what goes in it. No
task file holds friction: a result is handover, read once, and a
dismissal has to outlive it.

See cairn's `P003-repeated-violation-becomes-a-guard` for when an
instruction should stop being an instruction, and roady's
`P002-four-kinds-of-content` for deciding where a piece of knowledge
belongs.
