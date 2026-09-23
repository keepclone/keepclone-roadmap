# Give the board a word for the core, and sort the shell's tasks from the core's

# Abstract

The board has no value for the core, and `D017` wrote `mobile` on every
task that said `frontend`, so a core task, a shell task and a task of
both read the same on the board.

# Context

`D017` gave the `components` field seven values: `backend`,
`frontend`, `mobile`, `android`, `ios`, `web` and `meta`. The core,
the `core/` tree, got no value of its own: the rule said a core task
takes `frontend`, because a core task reaches every shell. The
migration then turned every `frontend` into `mobile`, with no
per-task judgement. After it, 341 tasks and all 16 epics carry
`mobile`, and among them are the core's own tasks — the document
model, the sync engine, the application API — beside the screens of
the phone shell.

The maintainer decided (2026-09-23), right after `D017` landed:

- The vocabulary gains `core`: the Rust core, the `core/` tree.
- `frontend` now means the shell's UI layer across every shell, Dart
  and web alike. It should be rare.
- `mobile` and `web` stay the defaults for shell work. `android` and
  `ios` are only for work specific to that platform. `backend` and
  `meta` do not change.
- Every existing task that carries `mobile` is sorted. Where the work
  is core work — Rust, the wire, the sync engine, the document model,
  the application API, the core's docs and tests — and not shell work,
  `mobile` becomes `core`. A task with a core half and a shell half
  carries both, `[core, mobile]`. When in doubt, the task stays as it
  is. All three tiers are covered.
- The epics follow: an epic's components are the union of its tasks'.
- `F099`, `F092`, `F095` and `B036` are the web shell's tasks and take
  `web` in place of `mobile`.

# Goal

A filer can tell from the schema that a core task takes `core`, and
the board can tell the core's tasks from the shells'.

# Acceptance Criteria

- The store's `schema.yml` lists eight values under `allowed:`,
  `core` among them, and its task `components` description says what
  `core` and `frontend` now cover. The sentence "a core task reaches
  every shell, so it takes `frontend`" is gone.
- `task-meta.schema.json` allows exactly those eight values.
- Every task that carried `mobile` has been judged: core work carries
  `core`, work of both halves carries `core` and `mobile`, and the
  rest is unchanged. Each epic's `mobile`, `core` and `web` follow the
  union of its tasks'.
- `F099`, `F092`, `F095` and `B036` carry `web` and not `mobile`.
- No other line in any task or epic file changed.
- `roady roadmap status` and `roady task check` run clean.

# Evidence

- `D017`'s result: 357 of 370 files changed `frontend` to `mobile`,
  "existing core tasks now read `mobile`", and its follow-up names a
  judged re-labelling as a separate task
- the store's `schema.yml`, task `components`: "The core, the core/
  tree, has no value of its own: a core task reaches every shell, so it
  takes `frontend`"
- `task-meta.schema.json`, whose enum holds seven values and no `core`
