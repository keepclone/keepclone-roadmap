# Close the transition: delete frontend/ and make mobile/ the client

# Abstract

Two client trees cannot both be the client: `frontend/` has to go, and
with it the web image, the Linux target, the slice registry, the
component docs and every path in a record that still names it.

# Context

Unit 11 of `F100`, and the last one. Nothing new is built here: every
screen is already in `mobile/` (`F111`, `F112`, `F113`, `F114`, `F115`,
`F116`) over the core's application API (`F107`, `F108`, `F109`) through
the bridge (`F110`) in the tree `F106` stood up. This task takes the
reference away and makes the records true.

`frontend/` was kept read-only through the whole transition as the
specification of Keep's phone behaviour. Once it is deleted, everything a
future reader needs has to already be in `mobile/doc/`, in the core's
pages, or in an ADR — that is the check this task is really making.

## What goes, and what has to be somewhere else first

```yaml
deleted:
  frontend/                    the whole tree, including linux/ and web/
  frontend/Dockerfile          and the `web` service in docker-compose.yml
  frontend/doc/                its architecture pages and slice registry
  frontend/CLAUDE.md
the registry:
  doc/architecture/slices/schema.yml loses its `frontend:` block; only
  backend, core and mobile remain, and cairn arch check passes
carried over first:
  frontend/nginx.conf carries the two cross-origin isolation headers
  U010 parsed out of it for the OPFS VFS. F099 needs them. They must be
  written down where F099 will find them — doc/architecture/deployment.md
  — before the file is deleted
  frontend/tool/golden_path_check.py moves to mobile/tool/ and reads the
  core's SQLite file instead of drift's
records to correct:
  ADR-0038  binds and built_note: the Flutter shell is built on Android,
            and what remains is the DOM shell (F099) and iOS (F037)
  ADR-0006, ADR-0022, ADR-0031  already superseded; check their binds do
            not name a deleted path
  doc/areas.yml  still defines `client` as the Flutter client
  CLAUDE.md at the repository root, and README.md — the tree diagram,
            the command list, the doc index
  doc/toolbox.md  every row whose command starts `cd frontend`
  doc/architecture/deployment.md  :9090 serves nothing until F099 has an
            image, and that has to be said rather than left to be
            discovered
the guard:
  the fvm guard's directory (see F106's open question) now has one
  answer, mobile/, and frontend/ can be dropped from it
```

## Open questions

- Whether the `web` service is removed from `docker-compose.yml` or left
  with no image and a comment. Removing it is cleaner; leaving it means
  `F099` re-adds nothing. The stack is machine-wide and shared by every
  worktree, so whichever is chosen changes everybody's.
- Whether anything under `frontend/doc/architecture/` has no successor
  yet. The honest way to find out is to list the pages and name where
  each one's content now lives; a page with no successor is a gap this
  task fills rather than deletes.
- Whether `git rm` of 45k lines of Dart plus 51k of test should be one
  commit or several. One is easier to revert and impossible to review;
  several are reviewable and none of them builds.

# Goal

The repository has one client, `mobile/`, described by its own docs and
its own slice registry; the golden path passes on Android against a stack
of the branch; and `F100`'s acceptance criteria are checked one by one
and hold.

# Acceptance Criteria

- `frontend/` does not exist. `grep -rn "frontend/" --exclude-dir=.git`
  finds nothing but archived task text and history.
- `doc/architecture/slices/schema.yml` has three registries; `cairn arch
  check` and `cairn adr check` pass, and `cairn context mobile/lib/
  main.dart` answers with `mobile/`'s pages.
- The golden path passes on an Android device or emulator against a
  backend of this branch, checked twice over as it is today: what the
  screen publishes, and the on-device SQLite file — now the core's, read
  by `mobile/tool/golden_path_check.py`.
- The cross-origin isolation headers are recorded in
  `doc/architecture/deployment.md`, and that page says `:9090` serves
  nothing until `F099`.
- `ADR-0038`'s `binds` names no deleted path, and its `built_note` says
  the Flutter shell on Android is built and names `F099` and `F037` as
  what remains.
- The root `CLAUDE.md` and `README.md` describe `mobile/`; `doc/areas.yml`
  no longer defines `client` as the Flutter client; every `doc/toolbox.md`
  row runs.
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
