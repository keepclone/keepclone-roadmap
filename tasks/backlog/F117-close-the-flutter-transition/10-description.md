# Close the transition: make mobile/ the client and freeze frontend/ as a reference

# Abstract

Two client trees cannot both be the client: `mobile/` becomes it, and
`frontend/` stays as a frozen reference — not built, not tested, not
bound by a record, read by nothing live — so that removing it later,
when the maintainer chooses, is one `git rm` and nothing else.

# Context

Unit 11 of `F100`, and the last one. Nothing new is built here: every
screen is already in `mobile/` (`F111`, `F112`, `F113`, `F114`, `F115`,
`F116`) over the core's application API (`F107`, `F108`, `F109`) through
the bridge (`F110`) in the tree `F106` stood up. This task makes the
records true and takes `frontend/` out of everything that runs.

`frontend/` was kept read-only through the whole transition as the
specification of Keep's phone behaviour. This task was written to delete
it. **The maintainer decided otherwise on 2026-09-22:** "The frontend/
should not be deleted but remain as reference. I will eventually remove
it in the future, but will still need it for my reference for the
foreseeable future." So the tree stays, and the check this task is
really making changes shape rather than weight: everything a future
reader needs has to already be in `mobile/doc/`, in the core's pages or
in an ADR, **and nothing outside `frontend/` may still build, test,
bind or read it** — otherwise the later removal is a second transition
rather than a `git rm`.

## What freezes, and what has to be somewhere else first

```yaml
frozen, not deleted:
  frontend/                    the whole tree stays as it is, readable,
                               edited by nobody; its own CLAUDE.md,
                               README.md and doc/ stay as the reference
                               they are
out of what runs:
  docker-compose.yml           the `web` service, which builds the
                               Flutter web app from frontend/
  doc/toolbox.md               every row whose command starts
                               `cd frontend`, the crypto-vector
                               regeneration among them
  the registry                 doc/architecture/slices/schema.yml loses
                               its `frontend:` block; backend, core and
                               mobile remain, and cairn arch check - the
                               pre-commit hook's gate - passes
  .cairn/cairn.yml             toolchain.pins keeps frontend only if
                               something still runs there
  live reads of the tree       core/bindings/wasm/check/check.mjs parses
                               frontend/nginx.conf at run time;
                               .vscode/ points the Dart SDK and every
                               launch config at frontend/;
                               doc/architecture/traps/schema.yml aims
                               traps at frontend/ paths
carried over first:
  frontend/nginx.conf carries the two cross-origin isolation headers
  U010 parsed out of it for the OPFS VFS. F099 needs them. They are
  written down where F099 will find them - doc/architecture/deployment.md
  - and check.mjs reads them from outside frontend/
  frontend/tool/golden_path_check.py is ported to mobile/tool/ and reads
  the core's SQLite file instead of drift's; the frozen copy stays
records to correct:
  ADR-0038  a revision that removes claims, not one that rewords them
            (see "How ADR-0038 treats frontend/" below): the three
            sentences that say the Dart underside is deleted -
            built_note "and the deletion of the Dart underside", r7
            "so its underside is deleted when the shell is re-plumbed",
            and The phones "the Dart domain, data, sync and crypto are
            deleted when the shell is re-plumbed" - go as transition
            status, with no "frozen" wording in their place; binds
            lose frontend/lib/**, frontend/doc/architecture.md and
            frontend/Dockerfile, so the record binds mobile/ paths
            only; built_note says the Flutter shell is built on
            Android and names F099 and F037 as what remains
  the 2026-09-20 and 2026-09-16 design notes say frontend/ is deleted;
            they are dated thinking and not edited - an "outdated in
            part" mark in the index in doc/design-notes/00-RULES.md at
            most
  ADR-0006, ADR-0022, ADR-0031  already superseded; check what their
            binds name
  every other record whose binds name frontend/ (D013 does ADR-0032
            and ADR-0039)
  doc/areas.yml  still defines `client` as the Flutter client
  CLAUDE.md at the repository root, and README.md - the tree diagram,
            the command list, the doc index
  frontend/CLAUDE.md  one paragraph at its head saying the tree is a
            frozen reference; nothing else in the tree is edited
  mobile/CLAUDE.md    already says read-only reference; it gains "not
            built, not tested"
  doc/architecture/deployment.md  :9090 serves nothing until F099 has an
            image, and that has to be said rather than left to be
            discovered
the guard:
  the fvm guard's directory (see F106's open question) now has one
  answer, mobile/, and frontend/ can be dropped from it
```

## How ADR-0038 treats frontend/

**The maintainer ruled on 2026-09-23:** "the ADR should not describe how
and when things are or were done, but rather what the decided target
architecture is and why (and also the rejected alternatives). [...]
maybe we should already remove it fully and keep the info that
frontend/ is just a freezed historic reference implementation for the
transition phase in README.md (and it might also be mentioned in the
roadmap tasks). [...] Iterations of ADRs should not be induced by status
updates of tasks and also should not record the history just for the
sake of history, but the actual reasoning for the decisions and actual
changes to the reasoning and decision making itself and new insights
influencing these should be recorded."

This replaces the earlier default of this task, that `ADR-0038` and the
design notes get a revision saying "frozen instead of deleted". What
follows from it:

```yaml
ADR-0038:
  keeps:   the target architecture, its reasoning and the rejected
           alternatives
  removes: the three "deleted" sentences listed above - transition
           status, not reasoning - and its frontend/ binds
  kind:    a revision that removes claims; r7 keeps its argument (what
           the Dart client knows about Keep is in the core's pages and
           tests) and loses only the status clause after it
  revisions_entry: none - the ruling says an iteration is not induced by
           a task's status, and removing status is not a change to the
           reasoning; no `## Revisions` line, no `revised` date
  authority: doc/adr/00-RULES.md sends a record with preference claims
           (r1, r6) to the maintainer; he has ruled, so the executor
           makes this edit without asking again
design notes: dated thinking, not edited; an "outdated in part" mark in
  their index at most
where "frozen" lives: README.md and the root CLAUDE.md's tree line say
  frontend/ is a frozen historic reference implementation for the
  transition; the roadmap (this task, F100) may say it too; no record
  in doc/adr/ does
```

## Defaults, open to the maintainer's veto

The lead's defaults of 2026-09-22. Each is taken unless the maintainer
says otherwise before this task is prepared. The records' binds were one
of them; the 2026-09-23 ruling settled it (mobile/ paths only) and it is
no longer a default.

| Question | Default | What a veto would mean |
|---|---|---|
| The compose stack | the `web` service leaves `docker-compose.yml`; `:9090` is empty until `F099`, and `deployment.md` says so | keeping it builds the frozen tree on every `docker compose up`, on a stack every worktree shares |
| The toolbox and the pre-commit gates | every `cd frontend` row leaves `doc/toolbox.md`; the hook's `cairn arch check` covers what the registry names, so dropping the registry is what takes `frontend/` out of the gate | keeping a row keeps a Flutter 3.32 toolchain working for a tree nobody changes |
| The crypto vectors | the committed vectors under `core/crates/keepclone-crypto/vectors/` stay and stop being regenerated from Dart; the core's tests read them as they do today | keeping the regeneration keeps `frontend/`'s test suite runnable, and with it the pin |
| `toolchain.pins` | `frontend` leaves it, since nothing runs there once the rows above go; the guard then refuses `fvm` in `frontend/`, which is what frozen means | keeping it is only needed if a `frontend/` command stays in the toolbox |
| The wording | `README.md`, the root `CLAUDE.md`'s tree line and `frontend/CLAUDE.md` say "frozen historic reference for the transition, not built, not tested, removed when the maintainer chooses" | — |
| `F100`'s wording | its goal and criteria say "`frontend/` is a frozen reference" where they said deleted (done 2026-09-22) | — |

## Open questions

- Whether anything under `frontend/doc/architecture/` has no successor
  yet. The honest way to find out is to list the pages and name where
  each one's content now lives; a page with no successor is a gap this
  task fills, because the tree it lives in is going eventually.

Settled by the 2026-09-22 decision and no longer open: whether `git rm`
of 45k lines of Dart plus 51k of test is one commit or several — there
is no such commit in this task.

# Goal

The repository has one client, `mobile/`, described by its own docs and
its own slice registry; the golden path passes on Android against a stack
of the branch; `frontend/` is a frozen reference that nothing outside it
builds, tests, binds or reads; and `F100`'s acceptance criteria are
checked one by one and hold.

# Acceptance Criteria

- `frontend/` exists and is unchanged by this task, apart from one
  paragraph at the head of `frontend/CLAUDE.md` saying it is a frozen
  reference.
- Nothing outside `frontend/` builds, tests or reads it: `git grep -n
  "frontend" -- ':!frontend'` finds only the pages that say it is a
  frozen reference, the dated design notes, comments naming where a
  port came from, and task text — every hit in the result, each with
  its reason. `docker-compose.yml` has no service whose context is
  `frontend`, and no `doc/toolbox.md` row runs in it.
- `doc/architecture/slices/schema.yml` has three registries; `cairn arch
  check` and `cairn adr check` pass, and `cairn context mobile/lib/
  main.dart` answers with `mobile/`'s pages.
- The golden path passes on an Android device or emulator against a
  backend of this branch, checked twice over as it is today: what the
  screen publishes, and the on-device SQLite file — now the core's, read
  by `mobile/tool/golden_path_check.py`.
- The cross-origin isolation headers are recorded in
  `doc/architecture/deployment.md`, the wasm check reads them from
  outside `frontend/`, and that page says `:9090` serves nothing until
  `F099`.
- `ADR-0038`'s `binds` names no `frontend/` path; none of its prose,
  rationale or `built_note` says the Dart underside is deleted or that
  `frontend/` is frozen, and no `## Revisions` line or `revised` date is
  added for it; its `built_note` says the Flutter shell on Android is
  built and names `F099` and `F037` as what remains. No record in
  `doc/adr/` names `frontend/` as a reference.
- The root `CLAUDE.md` and `README.md` describe `mobile/` as the client
  and `frontend/` as a frozen historic reference for the transition, not
  built, not tested,
  removed when the maintainer chooses; `doc/areas.yml` no longer defines
  `client` as the Flutter client; every `doc/toolbox.md` row runs.
- **`F100`'s acceptance criteria are gone through one by one in this
  task's result**, each with what was run:
  - `mobile/pubspec.yaml` has no `drift`, `http`, `cryptography` or
    `appflowy_editor`, and `fvm flutter analyze` is clean;
  - exactly one Dart file names the generated output directory
    (`F110`'s amended wording), enforced by `cairn arch check`;
  - no Dart file parses a record, holds a key, or decides which notes a
    view holds; a cubit may exist and none holds a rule — reviewed, not
    grepped;
  - widget tests fake the Dart interface and pass with no core library
    present;
  - a note edited on a second device appears in the phone's open editor
    without closing it.

# Evidence

- `F100`'s description — the map, the criteria, and what the closing unit
  owes
- `doc/design-notes/2026-09-20-shell-over-the-core-the-cut-and-the-order.md`,
  fork 3 and "What stays, what goes"
- `U010`'s `50-result.md` — the isolation headers read out of
  `frontend/nginx.conf`
- `ADR-0038`, `ADR-0037` (superseded), `doc/architecture/deployment.md`
- The maintainer's decision of 2026-09-22 that `frontend/` stays as a
  reference, quoted under Context
- The maintainer's ruling of 2026-09-23 on how `ADR-0038` treats
  `frontend/`, quoted under *How ADR-0038 treats frontend/*
