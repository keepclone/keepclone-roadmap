# Point the client decisions at the shell that implements them

# Abstract

`ADR-0039` and `ADR-0032` bind `frontend/` paths alone, so
`cairn adr for` hands an agent working in `mobile/` neither of the two
decisions that govern the editor and the sync surface it is building.

# Context

`cairn context <path>` is the first thing a session runs, and what it
names is the `binds:` list of each record. Two client records were
written before `mobile/` existed and still name only the tree `F117`
freezes as a reference (not deleted — the maintainer, 2026-09-22):

```yaml
doc/adr/0039-a-note-is-a-crdt-document-of-our-own.md:
  binds: core/crates/keepclone-document/**, core/doc/architecture/document.md,
         frontend/lib/notes/domain/**,
         frontend/lib/notes/presentation/note_editor/**,
         frontend/doc/architecture/editor.md, editor-screen.md,
         doc/architecture/records.md
  missing: mobile/lib/notes/editor/**, mobile/doc/architecture/editor.md

doc/adr/0032-what-the-app-says-about-sync.md:
  binds: frontend/lib/sync/domain/*.dart, frontend/lib/sync/presentation/**,
         frontend/doc/architecture/sync-status.md,
         core/crates/keepclone-core/src/application/status.rs
  missing: mobile/lib/sync/**, and the prose under *Cost accepted* argues
           about an account screen that "kept a Sync tile and its own
           `Sync now`" - screens this shell does not have
```

`F114`'s preparation found the first and `F115`'s the second, each by
noticing that the record governing the unit did not turn up in its
context. The records are not wrong; they are aimed at a tree that is
being replaced, and every unit after `F110` reads them from the other
one.

How far this runs is settled. **The maintainer ruled on 2026-09-23**,
for `ADR-0038` and in terms that hold for every record: a decision
records the target architecture and why, not "how and when things are
or were done"; `frontend/` is "at most" mentioned in the binds, and
"maybe we should already remove it fully", keeping the fact that it is
a frozen historic reference in `README.md` and the roadmap. `F117`
quotes the ruling in full. So a client record binds `mobile/` paths and
no `frontend/` path, and says nothing about `frontend/` being frozen.

`F117`'s *records to correct* list names `ADR-0038`, the already
superseded `ADR-0006`, `ADR-0022` and `ADR-0031`, `doc/areas.yml`, the
root `CLAUDE.md`, `README.md`, `doc/toolbox.md` and
`doc/architecture/deployment.md` — not these two. Waiting for `F117`
also means every unit between here and there works without them.

# Goal

A session opening a file under `mobile/` is handed the decisions that
bind what it is building, and no client record describes screens the
shipping shell does not have.

# Acceptance Criteria

- Every `doc/adr/` record whose `binds:` names a `frontend/` path is
  read, and each one either names the `mobile/` path that now
  implements it or is listed in the result as deliberately left to
  `F117`.
- `ADR-0039` binds `mobile/lib/notes/editor/**` and
  `mobile/doc/architecture/editor.md`; `ADR-0032` binds the shell's sync
  surface; neither binds a `frontend/` path any more, and neither
  mentions `frontend/` as a reference (the 2026-09-23 ruling). No
  `## Revisions` line is added for dropping the old binds; one is added
  only where the prose's reasoning changes, as `ADR-0032`'s may.
- `ADR-0032`'s prose no longer argues from a Sync tile and a `Sync now`
  on an account screen this shell has not, and says what it means for
  the screens that exist.
- `cairn adr for mobile/lib/notes/editor/note_editor_screen.dart` names
  `ADR-0039`, and the sync surface's path names `ADR-0032`.
- `cairn adr check` is clean, and `F117`'s *records to correct* list is
  amended to say which records this task already handled.

# Evidence

- `F114`'s preparation — `ADR-0039` binds only `frontend/` paths so it
  does not reach `mobile/lib/notes/editor/`
- `F115`'s preparation — `ADR-0032` binds only `frontend/**` and
  `status.rs`, and its prose names a Sync tile this shell has not
- `doc/adr/0039-a-note-is-a-crdt-document-of-our-own.md` — the `binds:`
  list
- `doc/adr/0032-what-the-app-says-about-sync.md` — the `binds:` list and
  the *Cost accepted* section
- `doc/adr/00-RULES.md` — a record is never changed in isolation, and
  the architecture docs move in the same pass
- `F117` — the closing unit, whose list does not name these two, and
  which quotes the maintainer's 2026-09-23 ruling on records and
  `frontend/`
