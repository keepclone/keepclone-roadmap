# Close the transition: make mobile/ the client and freeze frontend/ as a reference

# Abstract

Two client trees cannot both be the client: `mobile/` becomes it, and
`frontend/` stays as a frozen reference — not built, not tested, not
bound by a record, read by nothing live — so that removing it later,
when the maintainer chooses, is one `git rm` and nothing else.

# Context

Unit 11 of `F100`, and the last one. Nothing new is built here: every
screen is already in `mobile/` (`F111`, `F112`, `F113`, `F114`, `F115`,
`F116`, `F118`-`F121`) over the core's application API (`F107`, `F108`,
`F109`) through the bridge (`F110`) in the tree `F106` stood up. This
task makes the records true and takes `frontend/` out of everything
that runs.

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

## What a `git rm` of `frontend/` breaks today

Measured in preparation (2026-09-26, at `d172a3a`) on a throwaway copy
of the tree with `frontend/` removed. This is the list the task empties;
the same simulation is its gate. Re-read at `84607642` and on `F151`'s
review tip: the counts stand (six trap binds; 124 entries across 34
records and `P001`), and the re-read added the status sentences under
*what is read as if it were the client* that name no `frontend/` path.

```yaml
cairn arch check:  refuses to run - the registry declares frontend/doc/slices/
  with the registry block gone: six trap binds outside frontend/ match
  nothing - account-records.md (2), deletion.md (2), deployment.md
  (frontend/nginx.conf), wire-contract.md (1)
cairn adr check:   124 findings - 111 binds and 13 detail entries naming
  frontend/ paths, across 34 records and P001 (accepted and superseded
  alike; ADR-0032 and ADR-0039, D013's two, among them)
what runs:
  docker-compose.yml     the `web` service builds frontend/ (Flutter web)
  backend/tool/smoke_test.py  section 12 checks that Flutter web image:
                         canvaskit, flutter_bootstrap.js, drift's
                         sqlite3.wasm, config.json, the isolation headers
  core/bindings/wasm/check/check.mjs  parses frontend/nginx.conf
  doc/toolbox.md         eight `cd frontend` rows, the crypto-vector
                         regeneration and the golden path among them,
                         and the web-image row
  .cairn/cairn.yml       toolchain.pins lists frontend first
  .vscode/               the Dart SDK and every launch config point at
                         frontend/
what is read as if it were the client:
  README.md (its layout has no mobile/ at all), the root CLAUDE.md
  (tree, commands, the hand-run checks), core/CLAUDE.md and
  core/doc/architecture/crypto.md (the Dart client as the crypto
  reference), doc/architecture.md's index, records.md, scope-and-limits.md,
  sync-loop.md, deployment.md, slices/README.md and slices/schema.yml,
  doc/areas.yml (`client` is "the Flutter client"), doc/prototype.md
  (Android + Linux desktop verified; web under ADR-0037), .env.example
  (the web image's variables), mobile/CLAUDE.md and
  mobile/doc/architecture.md ("until it goes"), backend/README.md and two
  comments that call fvm "frontend's"; and, naming no frontend/ path,
  the sentences that say the transition is still under way -
  doc/architecture.md's implementation status ("the Flutter app does
  not sync today"), account-records.md and sync-loop.md ("does not sync
  until F100"), records.md, scope-and-limits.md, doc/encryption.md
  (sync_codec.dart; "the Dart client stays the reference until the
  Flutter shell is re-plumbed"), core/doc/slices/crypto/crypto.md,
  mobile/doc/architecture/android-build.md
markdown links into frontend/ from live pages: core/doc/architecture/
  attachments.md, document.md; doc/architecture.md, deployment.md,
  slices/README.md, wire-contract.md; doc/differences-from-keep.md;
  doc/toolbox.md; README.md; ADR-0034's prose and ADR-0032's and
  ADR-0033's evidence
not broken, and kept: doc/architecture/traps/schema.yml keeps frontend/doc/
  among its scanned roots - a missing root is silent, while dropping it
  from a tree that still exists reports every trap in it as misplaced
  (about a hundred findings, measured)
```

## What freezes, and what has to be somewhere else first

```yaml
frozen, not deleted:
  frontend/   the whole tree stays as it is, readable, edited by nobody;
              its own CLAUDE.md, README.md and doc/ stay as the reference
              they are; its slice registry stays as documentation and is
              no longer checked
carried over first:
  the isolation headers   frontend/nginx.conf's COOP/COEP pair, which the
              core's OPFS storage needs (ADR-0038 r5), is written down in
              doc/architecture/deployment.md for F099, and check.mjs sends
              it without reading frontend/
  the golden path         frontend/tool/golden_path_check.py is ported to
              mobile/tool/golden_path_check.py over mobile/'s published
              names and the core's SQLite file; the frozen copy stays
  frontend/doc/architecture/  every page is named with where its content
              now lives (mobile/doc, core/doc, doc/); a subject only a
              browser has is named for F099, and a gap with no successor
              is filed as a v2 task rather than written here
records to correct:
  ADR-0038    a revision that removes claims, not one that rewords them
              (see "How ADR-0038 treats frontend/" below)
  every other record, and P001, whose binds or detail name frontend/:
              each entry moves to the mobile/ or core/ path that now
              implements it, or goes; a record left with no binds takes
              the successor's path (min_items is 1). No Revisions line
              and no `revised` date for a bind moving - the 2026-09-23
              ruling - and no record says frontend/ is frozen
  the design notes that say frontend/ is deleted: dated thinking, not
              edited and not marked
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

```yaml
ADR-0038:
  keeps:   the target architecture, its reasoning and the rejected
           alternatives
  removes: three "deleted" sentences - built_note "and the deletion of
           the Dart underside", r7 "so its underside is deleted when the
           shell is re-plumbed", and The phones "the Dart domain, data,
           sync and crypto are deleted when the shell is re-plumbed" -
           and the binds frontend/lib/**, frontend/doc/architecture.md,
           frontend/Dockerfile; no "frozen" wording in their place
  kind:    a revision that removes claims; r7 keeps its argument (what
           the Dart client knows about Keep is in the core's pages and
           tests) and loses only the status clause after it
  revisions_entry: none - no `## Revisions` line, no `revised` date
  authority: doc/adr/00-RULES.md sends a record with preference claims
           (r1, r6) to the maintainer; he has ruled, so the executor
           makes this edit without asking again
where "frozen" lives: README.md, the root CLAUDE.md's tree line,
  frontend/CLAUDE.md's head, and the roadmap (this task, F100); no
  record in doc/adr/ or doc/principles/
```

## Defaults, open to the maintainer's veto

The lead's defaults of 2026-09-22, and preparation's of 2026-09-26. Each
is taken unless the maintainer says otherwise before `roady task ready`.

| Question | Default | What a veto would mean |
|---|---|---|
| The compose stack | the `web` service leaves `docker-compose.yml`; nothing listens on `:9090` until `F099`, and `deployment.md` says so; `WEB_PORT` stays because the backend's allowed origin defaults from it | keeping it builds the frozen tree on every `docker compose up`, on a stack every worktree shares; a placeholder page is an image to maintain for a tree of its own |
| The smoke test | section 12 (the Flutter web image) leaves `smoke_test.py`; section 13 (the API's CORS answer to the one allowed origin) stays, since the backend still has that policy | keeping 12 fails the smoke test on every stack |
| `.env.example` | `KEEPCLONE_BACKEND_URL` goes (no service reads it until `F099`); `WEB_PORT` and `KEEPCLONE_WEB_URL` stay | — |
| The toolbox and the gates | every `cd frontend` row and the web-image row leave `doc/toolbox.md`; `cairn arch check` covers what the registry names, so dropping the `frontend:` block is what takes `frontend/` out of the gate | keeping a row keeps a Flutter toolchain working for a tree nobody changes |
| The crypto vectors | the committed vectors stay and stop being regenerated; `core/CLAUDE.md` and `crypto.md` call them the reference | keeping the regeneration keeps `frontend/`'s suite runnable, and with it the pin |
| `toolchain.pins` | `frontend` leaves it; `mobile` becomes the first, where a refusal sends a call naming no package; the guard then refuses `fvm` in `frontend/`, which is what frozen means | only needed if a `frontend/` command stays in the toolbox |
| The trap roots | `frontend/doc/` stays among the scanned roots | dropping it reports every trap in the frozen tree as misplaced, unless an exclusion is added for it |
| `check.mjs`'s headers | two constants in `check.mjs` naming `deployment.md`; with no image there is nothing to drift from, and `F099` points it at its image's config | parsing a page of prose is the clever form |
| Superseded records | binds and detail move like any other record's; their prose and `evidence:` stay, since they record what was argued against the code of the time | rewriting them edits the record of an abandoned decision |
| `ADR-0038`'s "already" | r5's and *The browser*'s "the isolation headers the web image already sends" lose "the web image already sends" (status: there is no web image until `F099`); the headers are named in `deployment.md` | leaving it is a sentence that is false until `F099` |
| `frontend/doc/` successors | mapped in the result; browser-only subjects named for `F099`; a gap is filed, not written here | writing every gap here makes this task a documentation sweep of unknown size |
| The wording | "a frozen historic reference for the transition: not built, not tested, removed when the maintainer chooses" in `README.md`, the root `CLAUDE.md` and `frontend/CLAUDE.md` | — |
| `F100`'s closure | when this task is accepted, the lead moves `F100` through `ready`, `in-progress` and `review` with a `50-result.md` that points at this task's, and the maintainer accepts it | — |

## Two forks, taken as defaults by the lead (2026-09-26)

Both are drawn in `30-plan.md` and stay open to the maintainer's veto.

- **The golden path's database half reads what the core's tables
  publish:** record rows by type, the outbox empty, delivered equal to
  exported, the cursor advanced. The note's content — a CRDT document in
  one `BLOB` — is checked on screen and by the core's own tests.
  Alternative: a host-side core example that dumps a record as JSON,
  which becomes its own core task only if the maintainer asks for it.
  Since `T027` the core also keeps `note_index`, each closed note as
  JSON; the plan reads it inside A (SQL on the host, no core work) where
  the screen has just walked the note — the lead's to confirm, since
  the 2026-09-26 wording of A predates the table.
- **Every `frontend/` bind moves to its `mobile/` or `core/` successor in
  the same edit**, `ADR-0032`'s and `ADR-0039`'s included, so this task
  absorbs `D013`'s binds half; `D013` keeps only `ADR-0032`'s prose about
  the Sync tile. Alternative: drop the `frontend/` binds only and leave
  the `mobile/` ones to `D013` in v2.1.

## Order

This task executes only after `F150` and `F151` land (the maintainer's
order), and rebases onto their landings: both touch `ADR-0038`'s r8/r9
ground and its `built_note`, which this task rewrites. `F150` landed;
`F151` is at review (2026-09-26).

# Goal

The repository has one client, `mobile/`, described by its own docs and
its own slice registry; the golden path passes on Android against a stack
of the branch; `frontend/` is a frozen reference that nothing outside it
builds, tests, binds or reads, so that its removal is one `git rm`; and
`F100`'s acceptance criteria are checked one by one and hold.

# Acceptance Criteria

- `frontend/` exists and is unchanged by this task, apart from one
  paragraph at the head of `frontend/CLAUDE.md` saying it is a frozen
  reference.
- **The removal is one `git rm`:** on a throwaway copy of the branch with
  `frontend/` removed, `cairn adr check` reports nothing and
  `cairn arch check` reports nothing beyond the `unused` notices of the
  baseline.
- Nothing outside `frontend/` builds, tests or reads it: `git grep -n
  "frontend" -- ':!frontend'` finds only the pages that say it is a
  frozen reference, the dated design notes, superseded records' prose and
  evidence, comments naming where a port came from, the commit scope, and
  task text — every hit in the result, each with its reason. No markdown
  link into `frontend/` remains outside `frontend/`, the design notes and
  superseded records. `docker-compose.yml` has no service whose context
  is `frontend`, and no `doc/toolbox.md` row runs in it.
- `doc/architecture/slices/schema.yml` has three registries; `cairn arch
  check` and `cairn adr check` pass, and `cairn context mobile/lib/
  main.dart` answers with `mobile/`'s pages.
- A stack of the branch comes up with `db` and `backend` only, and
  `smoke_test.py` passes against it.
- The golden path passes on an Android device or emulator against a
  backend of this branch, checked twice over: what the screen publishes,
  and the on-device SQLite file — now the core's, read by
  `mobile/tool/golden_path_check.py`.
- The cross-origin isolation headers are recorded in
  `doc/architecture/deployment.md`, the wasm check sends them without
  reading `frontend/`, and that page says `:9090` serves nothing until
  `F099`.
- `ADR-0038`'s `binds` names no `frontend/` path; none of its prose,
  rationale or `built_note` says the Dart underside is deleted or that
  `frontend/` is frozen, and no `## Revisions` line or `revised` date is
  added for it; its `built_note` says the Flutter shell on Android is
  built, names what `F150` and `F151` built, and names `F099` and
  `F037` among what remains, beside whatever of r8 and r9 is still
  unbuilt when `F151` lands. No record in
  `doc/adr/` or `doc/principles/` names `frontend/` as a reference.
- The root `CLAUDE.md` and `README.md` describe `mobile/` as the client
  and `frontend/` as a frozen historic reference for the transition, not
  built, not tested, removed when the maintainer chooses;
  `doc/areas.yml` no longer defines `client` as the Flutter client; every
  `doc/toolbox.md` row runs. No page outside `frontend/`, the design
  notes and the records says the app does not sync until `F100` or that
  the Dart client is the reference.
- Every page under `frontend/doc/architecture/` is named in the result
  with where its content now lives, or with the task filed for it.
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
  - `flutter_rust_bridge` is pinned without a caret on all three sides,
    and both generated halves are committed;
  - the golden path, as above;
  - a note edited on a second device appears in the phone's open editor
    without closing it, and the note the phone has open reaches the
    other device;
  - `mobile/`'s architecture page, `CLAUDE.md` and slice registry
    describe a shell.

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
- Preparation's removal simulation, 2026-09-26 — the list under *What a
  `git rm` of `frontend/` breaks today*
- `D013` — the two client records it rebinds, and the overlap above
