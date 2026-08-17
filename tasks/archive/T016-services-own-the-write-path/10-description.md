# Give each feature a service that owns its writes and their transaction

# Abstract

Business rules and the transaction rule live in the repositories

# Context

The client has no business-logic layer. `AuthService` and `EditorSession`
are the only two classes shaped like one; everywhere else the repository is
the funnel. `LabelRepository` resolves aliases, collapses duplicates and
decides merge policy, and `_stripFromNotes` writes note rows on the labels
domain's behalf.

The cost is not tidiness. **A change and its schedule have to commit
together** ([ADR-0016](../../../adr/0016-snapshot-cadence-and-retention.md)),
and today that is an unwritten convention three repositories each happen to
remember. A caller that forgets loses the edit silently, and nothing catches
it — because no layer exists that can see both the write and its
publication.

Presentation has the same problem read the other way: 21 references in
`lib/*/presentation/` reach a repository, so a widget listening to
`watchIndex()` cuts past the business layer into storage.

[ADR-0022](../../../adr/0022-features-are-modules.md)'s 2026-08-10 revision
settles the shape: a feature is `presentation → service → data`, the service
owns the rules and the transaction boundary, and the repository holds rows
and does not leave its feature.

## Why now

`T015` moves both directions of record traffic across one gateway and has to
know who calls `markDirty()` inside the transaction. The answer is the
service. Doing `T015` first would put that call in a repository and move it
again a task later.

This task is deliberately behaviour-neutral: it moves code and rewires
constructors, and the existing suite is what proves it.

## Decided, so the executor does not have to

- **Device names get their own `DeviceNameService`** in `auth/domain/`,
  rather than joining `AuthService`. Sessions and keyrings are a different
  concern that happens to share a folder.
- **`NoteService` covers notes and documents.** They travel as one record
  ([ADR-0011](../../../adr/0011-one-snapshot-per-note.md)) and no caller
  wants one without the other. `EditorSession` stays what it is — the
  editor's session-scoped orchestrator — and takes services instead of three
  repositories.
- **The UI moves in this task**, reads as well as writes. Leaving reads on
  the repositories would keep them on the widget context, which is the thing
  being removed.
- **`applyRemote` moves to the services.** Applying a remote record is a
  domain write with invariants — label merge, alias collapse — not a row
  write.

# Goal

Each feature has a service that holds its business rules, owns the
transaction boundary, and is the only thing the rest of the app talks to.
Repositories hold rows and queries and are reachable from nowhere else.

# Acceptance Criteria

- `NoteService`, `LabelService`, `SettingsService` and `DeviceNameService`
  exist in their features' `domain/`, each built and disposed by its
  feature's `Module`, each published through `providers`.
- **No repository is on the widget context**, and nothing under
  `presentation/` imports one.
- Services expose the streams the UI reads; `watchNotes`, `watchIndex` and
  `watchNames` are reached through the service.
- `EditorSession` and `NotesListCubit` take services.
- **Every write that also schedules a snapshot runs in one transaction
  opened by the service**, through a `Transactor` in `core/` — not through
  `AppDatabase`, which a business class must not import.
- Business logic moves with it: label alias, merge and collapse policy, the
  note-and-document coordination, the recovery-kit rule, and `applyRemote`
  for every kind. Repositories keep queries and row writes.
- **Behaviour is unchanged.** No wire change, no schema change, nothing a
  user could notice. The existing tests are the proof, edited only where a
  constructor moved.
- New tests: a service write and its schedule commit or roll back together;
  at least one service test drives a fake `Transactor`; `NoteEditorScreen`
  opens as a pushed route, proving cross-route provider visibility survives
  the new list (carried from `T007`).
- `fvm flutter analyze` clean, `fvm flutter test` green, and
  `frontend/doc/architecture.md` describes the layer as built.

# Evidence

- `doc/adr/0022-features-are-modules.md` — the 2026-08-10 revision that
  decides this.
- `frontend/lib/notes/data/label_repository.dart:148-196` — merge policy,
  alias resolution and duplicate collapse, in a repository.
- `frontend/lib/notes/data/label_repository.dart:218-225` — `_write`, the
  transaction coupling a row to its schedule.
- `frontend/lib/auth/data/device_name_repository.dart:37-48` and
  `frontend/lib/settings/data/settings_repository.dart:95-107` — the same
  coupling, remembered separately, twice more.
- `frontend/lib/sync/data/snapshot_queue.dart:44-51` — the rule stated as a
  convention every repository has to keep.
- `frontend/lib/notes/domain/editor_session.dart:20-40` — the closest thing
  to a service today, taking three repositories.
- `T007` — absorbed here; its provider duplicate cannot survive this.
- `T005`, `T001`, `T013` — all land on this shape afterwards.
