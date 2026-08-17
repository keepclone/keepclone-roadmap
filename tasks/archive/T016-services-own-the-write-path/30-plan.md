# Analysis

A move, not a design: every rule this task relocates already exists and is
already tested. The risk is therefore not "will it work" but "did anything
change on the way", which is why the strategy is feature-by-feature with a
green suite between each.

Two things are genuinely new: `Transactor`, and the fact that a service —
not a repository — is what opens a transaction. Everything else is
constructor rewiring.

# Implementation Strategy

1. `core/transactor.dart` + its fake, with the zone marker `T015` reads.
2. Settings: `SettingsService`, `SettingsModule`. Smallest surface, and the
   other three features read it.
3. Labels: `LabelService` takes the merge, alias and collapse policy and
   `applyRemote`; `LabelRepository` keeps `index()`, `watchIndex()` and row
   writes. `_stripFromNotes` moves as-is — routing it through the note
   domain is `T005` and not this task.
4. Notes: `NoteService` over `NoteRepository` and `DocumentRepository`;
   `EditorSession` and `NotesListCubit` take it.
5. Devices: `DeviceNameService` in `auth/domain/`, registered by
   `AuthModule`.
6. `app.dart` and `main.dart` last: modules build their own parts, so
   `main.dart` stops constructing repositories and `app.dart`'s provider
   list becomes the modules' `providers` flattened.

# Files to Modify

- new `frontend/lib/core/transactor.dart`.
- new `<feature>/domain/<x>_service.dart` ×4, and
  `notes/notes_module.dart`, `settings/settings_module.dart`.
- `notes/data/{note,label,document}_repository.dart`,
  `settings/data/settings_repository.dart`,
  `auth/data/device_name_repository.dart` — stripped to rows and queries.
- `auth/auth_module.dart` — builds `DeviceNameService`.
- `app.dart`, `main.dart` — construction and providers move.
- `notes/domain/editor_session.dart`,
  `notes/presentation/notes_list/notes_list_cubit.dart`, and the screens
  reaching a repository from context.
- `test/support/test_harness.dart` and every test naming a repository
  constructor.
- `frontend/doc/architecture.md`.

# Task Checklist

- [ ] `Transactor` in `core/`, with the zone marker and a fake.
- [ ] Four services, four modules' worth of wiring, each feature green
      before the next begins.
- [ ] No `Provider<…Repository>` anywhere; nothing in `presentation/`
      imports a repository.
- [ ] Streams reach the UI through services.
- [ ] Writes and their schedules commit in one service-opened transaction.
- [ ] Tests: commit-or-roll-back together; a faked `Transactor`;
      `NoteEditorScreen` as a pushed route.
- [ ] `fvm flutter analyze` / `fvm flutter test` green; component doc
      updated.

# Risks

- **A behaviour change smuggled inside a move.** The mitigation is the
  order: one feature at a time, suite green between each, and anything that
  looks like a bug goes in the log rather than in the diff.
- **The transaction rule silently lost.** Moving `_write`'s
  `_db.transaction` up a layer is exactly where the schedule can end up
  outside it. `snapshot_queue.dart:44-51` states the rule; the new test
  pins it.
- **`SnapshotQueue`'s zone trap.** Its timers must keep being created in
  its own zone, or a debounce armed inside a service transaction fires into
  a committed one and drift rejects it.
- **Widget tests tear down through `tearDownHarness`**, whose ordering is
  load-bearing — read the comment before changing the harness.
