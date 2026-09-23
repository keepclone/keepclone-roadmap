# Give the board a word for work in the phone shell

# Abstract

The store's schema offers `backend`, `frontend` and `meta`, so every
unit of the phone shell records `frontend` — the field cannot tell
which of two client trees a task is about while both exist.

# Context

The schema describes the field as "which sides of the wire the work
touches: backend, frontend, or both". That was true when there was one
client. There are now four trees — `backend/`, `frontend/`, `mobile/`
and `core/` — and a web shell is planned (`F099`). The field
distinguishes two of them.

Every task of the transition, and every core task filed alongside it,
carries `frontend`. 341 of the 354 tasks and all 16 epics use the
value, so the field answers almost nothing when it is queried.

The maintainer decided (2026-09-24):

- The vocabulary gains `mobile`, `android`, `ios` and `web`.
  `frontend` stays.
- `mobile` is the Flutter shell, the `mobile/` tree. It is preferred
  over `android` and `ios`, which are only for work specific to that
  platform.
- `web` is the web shell: `F099` and its units.
- `frontend` is for work that affects every shell. It should be rare.
  `mobile` and `web` are the defaults, unless a task is really more
  specific (`android`, `ios`) or really more general (`frontend`).
- Every existing task is migrated, in every tier, archived and
  deprecated ones included: every `frontend` becomes `mobile`. There is
  no per-task judgement.

The epics carry the same field, defined as the union of their tasks'
components, so they are migrated by the same rule.

Only two places hold the list of values: the store's `schema.yml`,
which is the definition, and `task-meta.schema.json`, which editors
check against. `roady` reads the field but does not validate it, so
neither `roady` nor `cairn` needs a change. One repository page,
`doc/architecture/slices/README.md`, says the roadmap's field is the
same word as a slice registry's component. That is no longer true.

# Goal

A filer can tell from the schema which value a task takes, and every
existing task and epic carries a value from the new vocabulary.

# Acceptance Criteria

- The store's `schema.yml` lists the seven values `backend`,
  `frontend`, `mobile`, `android`, `ios`, `web` and `meta`, and says
  in its task `components` description what each covers and which are
  the defaults, as decided above. The epic `components` description no
  longer names a two-sided world.
- `task-meta.schema.json` allows exactly those seven values.
- No `00-meta.yml` in any tier and no epic `meta.yml` carries
  `frontend` in `components`; each one that did now carries `mobile`
  in its place.
- The rewrite changed no other line in any of those files.
- `doc/architecture/slices/README.md` no longer says the roadmap's
  `components:` field is the registries' word.
- `roady task check` is clean.

# Evidence

- `F114`'s preparation — the store's `schema.yml` has no `components`
  value for `mobile/`, and every unit records `frontend`
- the store's `schema.yml`, the task and epic `components` fields, and
  `task-meta.schema.json`, whose enum is `backend`, `frontend`, `meta`
- a count over the store at `1132b75`: 337 task files and 16 epics
  write `  - frontend` under `components:`, 4 task files write it
  inline (`[frontend]` three times, `[backend, frontend]` once), and
  no file carries `mobile`
- roady's `task check` covers four rules (path references, tier, ids,
  milestones) and never reads `components`
