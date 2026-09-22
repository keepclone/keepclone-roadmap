# Give the board a word for work in the phone shell

# Abstract

The store's schema offers `backend`, `frontend` and `meta`, so every
unit of the phone shell records `frontend` — the field cannot tell
which of two client trees a task is about while both exist.

# Context

The schema describes the field as "which sides of the wire the work
touches: backend, frontend, or both". That was true when there was one
client. There are now four trees — `backend/`, `frontend/`, `mobile/`
and `core/` — and `components` distinguishes two of them.

Every task of the transition, and every core task filed alongside it,
carries `frontend`. Two hundred and fourteen tasks use the value, so
the field answers almost nothing when it is queried.

There is a real argument for leaving it: `F117` takes `frontend/` out
of everything that runs — it stays as a frozen reference, not deleted
(the maintainer, 2026-09-22) — and afterwards `frontend` means the one
client again. Against that,
`core/` is not a client at all and has never had a word, and the
transition is where the field would have earned its keep.

# Goal

It is decided whether `components` gains values, and the schema says
what the field means either way.

# Acceptance Criteria

- The decision is taken with the maintainer: new values, or the field
  left as it is and its description corrected.
- If values are added, the schema's `components` description names them
  and says which tree each covers.
- Whatever is decided, the store's `schema.yml` no longer describes a
  two-sided world it does not have.
- Existing tasks are not rewritten in bulk; the value is set when a
  task is next created, prepared or updated.
- `roady task check` is clean.

# Evidence

- `F114`'s preparation — the store's `schema.yml` has no `components`
  value for `mobile/`, and every unit records `frontend`
- the store's `schema.yml`, the task schema's `components` field
- `F117` — which makes `frontend` mean one tree again, by freezing the
  old one as a reference
