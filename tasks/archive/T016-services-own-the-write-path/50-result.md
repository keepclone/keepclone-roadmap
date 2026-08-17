# Commit

```text
refactor(frontend): give each feature a service that owns its writes

Business rules and the transaction rule lived in the repositories, where
"write the row, then queue the snapshot, in one transaction" was an
unwritten convention five of them each happened to remember. A caller that
forgot lost the edit silently, because no layer existed that could see both
the write and its publication.

Each feature now has a service holding its rules and owning the transaction
boundary, over a repository holding rows and queries. A module publishes its
service, so no repository is reachable from a widget any more.

Behaviour is unchanged: the same 290 tests that passed before pass now.

Implements T016. ADR-0022's 2026-08-10 revision.
```

# Summary

`NoteService`, `LabelService`, `SettingsService` and `DeviceNameService`
exist in their features' `domain/`, each built and disposed by its feature's
`Module` and published through `providers`. Each opens its transactions
through `Transactor` in `core/` rather than reaching for `AppDatabase`.
Repositories keep rows and queries and no longer take `SnapshotQueue` at
all.

The task was deliberately behaviour-neutral, so the proof is the existing
suite: **290 passed / 8 skipped before, 298 / 8 after** — the same 290, plus
the eight added here. `fvm flutter analyze` is clean.

# Changes

**New**

- `core/transactor.dart` — `Transactor.run`, `DatabaseTransactor` over
  drift, and the zone marker `T015` will read before it lets a record be
  scheduled. The marker is forked *inside* drift's own transaction zone, so
  drift still resolves statements to the transaction's executor.
- `settings/domain/settings_service.dart`, `notes/domain/note_service.dart`,
  `notes/domain/label_service.dart`, `auth/domain/device_name_service.dart`.
- `settings/settings_module.dart`, `notes/notes_module.dart`.

**Moved, unchanged**

Pointer minting, the recovery-kit monotonic rule, label alias/merge/collapse
policy, note-and-document coordination, the device-name merge, and
`applyRemote` for all four kinds. Every rule landed bug for bug; three
things that looked wrong on the way past are recorded in `40-log.md` rather
than fixed in this diff.

**Stripped to rows and queries**

`NoteRepository` (gained `update`/`linkLabel`/`unlinkLabel`/`replace`,
each saying whether a row changed so the service knows whether anything is
owed), `DocumentRepository`, `LabelRepository`, `SettingsRepository`,
`DeviceNameRepository`. Two drift types that would have leaked into the
services were translated rather than changed: `NotesCompanion` became
nullable named fields, and `Value<bool>` became `bool?`, both meaning
"absent = leave it".

**Rewired**

`EditorSession` and `NotesListCubit` take services. `SyncRepository`,
`SyncEngine` and `SyncModule` take services. Six widgets read a service from
the context instead of a repository. `App` builds four modules in dependency
order and flattens their providers; `main.dart` builds only the database,
device id, crypto suite, `AuthService` and `SnapshotQueue`.

`SyncModule.pendingChangeCount()` is new: `SyncRepository` was on the widget
context for that one call, and the criteria allow no repository there. It is
sync's published surface already — both callers use it for `syncNow()`.

# Tests

- `test/core/transactor_test.dart` — commit, rollback, nesting joins the
  open transaction, and the zone marker is visible from inside `run` and not
  outside it.
- `note_service_test.dart` — *an edit whose schedule fails leaves the note
  unedited* (a queue whose `scheduleNote` throws; the title stays empty),
  and *nothing is written when the transaction cannot be opened* (a fake
  `Transactor` that refuses to run; not one row lands).
- `note_editor_screen_test.dart` — the editor finds its services when
  reached by `Navigator.push`, the criterion carried from `T007`.

Four test files renamed to the class they now drive, and
`test/support/test_services.dart` added so ten test files share the app's
own wiring instead of each hand-rolling it.

# Documentation

`frontend/doc/architecture.md` gained a **"The service layer"** section —
what the split is, why the transaction rule is the reason for it, and what
`Transactor` buys — and the module list, the persistence notes, the sync
dispatch, the record-id note and the testing list were corrected to name
services. `SnapshotQueue`'s class doc now names its four callers correctly.

# Follow-up

- **`SyncRepository` is built by `App`, not by `SyncModule`** — the one
  piece that did not move into a module. Worth revisiting when `T015`
  reshapes `sync/`.
