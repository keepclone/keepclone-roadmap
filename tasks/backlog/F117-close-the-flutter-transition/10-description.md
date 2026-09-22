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
  ADR-0038  binds and built_note: the Flutter shell is built on Android,
            and what remains is the DOM shell (F099) and iOS (F037);
            and three sentences that say the Dart underside is deleted
            - built_note "and the deletion of the Dart underside", r7
            "so its underside is deleted when the shell is re-plumbed",
            and The phones "the Dart domain, data, sync and crypto are
            deleted when the shell is re-plumbed" - which become "not
            carried into mobile/; frontend/ keeps them as a frozen
            reference". The record carries preference claims (r1, r6),
            so doc/adr/00-RULES.md sends the wording to the maintainer
  the 2026-09-20 and 2026-09-16 design notes say frontend/ is deleted;
            they are dated and not edited - the index in
            doc/design-notes/00-RULES.md marks them outdated in part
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

## Defaults, open to the maintainer's veto

The lead's defaults of 2026-09-22. Each is taken unless the maintainer
says otherwise before this task is prepared.

| Question | Default | What a veto would mean |
|---|---|---|
| The compose stack | the `web` service leaves `docker-compose.yml`; `:9090` is empty until `F099`, and `deployment.md` says so | keeping it builds the frozen tree on every `docker compose up`, on a stack every worktree shares |
| The toolbox and the pre-commit gates | every `cd frontend` row leaves `doc/toolbox.md`; the hook's `cairn arch check` covers what the registry names, so dropping the registry is what takes `frontend/` out of the gate | keeping a row keeps a Flutter 3.32 toolchain working for a tree nobody changes |
| The crypto vectors | the committed vectors under `core/crates/keepclone-crypto/vectors/` stay and stop being regenerated from Dart; the core's tests read them as they do today | keeping the regeneration keeps `frontend/`'s test suite runnable, and with it the pin |
| `toolchain.pins` | `frontend` leaves it, since nothing runs there once the rows above go; the guard then refuses `fvm` in `frontend/`, which is what frozen means | keeping it is only needed if a `frontend/` command stays in the toolbox |
| The records' binds | a record binds `mobile/` paths and no `frontend/` path: a frozen tree is governed by nothing | binding both keeps `cairn context` answering in `frontend/`, for a tree nobody edits |
| The wording | `frontend/CLAUDE.md` and the root `CLAUDE.md`'s tree say "read-only reference, not built, not tested, removed when the maintainer chooses" | — |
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
- `ADR-0038`'s `binds` names no `frontend/` path, and its `built_note`
  says the Flutter shell on Android is built and names `F099` and `F037`
  as what remains.
- The root `CLAUDE.md` and `README.md` describe `mobile/` as the client
  and `frontend/` as a read-only reference, not built, not tested,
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
