# Execution Log

## 2026-08-10 — ready → in-progress, and what the code actually looks like

**Actor:** execution agent (`task-execute.md`).
**Action:** read the task files, `schema.yml`, `instructions.md`,
ADR-0022's 2026-08-10 revision and every file the Evidence section names;
moved the task to `in-progress`.
**Reasoning:** the plan is a move, not a design, so the only thing worth
doing before touching code is confirming that what it says moves is where
it says it is. It mostly is. Four things it does not mention are recorded
below, because each one changes a decision the executor would otherwise
take silently.

### Confirmed against the code

- `depends_on: []` and nothing upstream is unfinished, so there is no
  dependency to verify away.
- The transaction coupling really is a convention kept in four separate
  places: `NoteRepository._write`, `LabelRepository._write`,
  `DeviceNameRepository.rename`, `SettingsRepository._mintIfAbsent` /
  `markRecoveryKitSaved`, plus `DocumentRepository.recordTransaction`.
- 21 presentation references reach a repository, across six widgets, plus
  `NotesListCubit`.

### Decisions taken, with reasons

1. **`SyncRepository` is a repository on the widget context too**, and the
   acceptance criterion says none may be. It is read for exactly one thing
   — `pendingChangeCount()`, by `NotesListCubit` and `AccountScreen` — so
   that one method moves onto `SyncModule`, which is already the sync
   feature's published surface and already what both callers use for
   `syncNow()`. No fifth service; `Provider<SyncRepository>` goes.
2. **Repositories stop taking `SnapshotQueue`, with one deliberate
   exception in shape only.** `LabelRepository._stripFromNotes` writes note
   rows and queues each note it touched. The plan says it "moves as-is" and
   that routing it through the note domain is `T005`. It therefore stays a
   row write in `LabelRepository`, but returns the note ids it touched so
   `LabelService` does the queueing. Same rows, same notes queued; the
   queue simply stops being a repository's dependency.
3. **The repositories' drift types do not cross into the services.**
   `NotesCompanion` and `Value<bool>` are the two that would have, so
   `NoteRepository.update` takes nullable named fields (null = leave it)
   and `SettingsRepository.store` takes `bool? recoveryKitSaved` with the
   same meaning. This is a translation of `Value.absent()`, not a change to
   it.
4. **`SettingsRepository.snapshot()` returns `SettingsSnapshot?`** rather
   than a new domain type or a drift row. `DeviceNameRepository.snapshot()`
   already sets that precedent, the three fields are literally the same
   ones, and `T015` moves that type into `settings/` anyway.

### Next planned step

`core/transactor.dart`, then settings → labels → notes → devices, each
landing with a green suite before the next starts, then `app.dart` /
`main.dart`.

## 2026-08-11 — implemented, suite green, in-progress → review

**Actor:** execution agent (`task-execute.md`).
**Action:** built the layer in the order the prompt sets — `Transactor`,
settings, labels, notes, devices, then `app.dart` / `main.dart` — updated
every call site and test, added the three tests the criteria name, and
updated `frontend/doc/architecture.md`.
**Reasoning:** the plan held. What follows is only where the work went
beyond it or differed from it, so a reviewer does not have to find those by
reading the diff.

### Behaviour is unchanged, and this is how that is known

The suite was green at **290 passed / 8 skipped** before the first line
changed and is green at **298 passed / 8 skipped** now — the same 290, plus
the 8 new ones. The 8 skips are the integration tests, which skip
themselves with no backend on `localhost:8080`. `fvm flutter analyze` is
clean.

### Beyond the plan

- **`SyncModule.pendingChangeCount()`** (see the first entry's decision 1).
  `Provider<SyncRepository>` is gone with it.
- **`AuthModule` gained four constructor arguments** —  database, queue,
  transactor, settings service — because the criteria say each service is
  *built* by its feature's module, not handed to it. The cost lands on
  `auth_module_test`, which now needs an in-memory database for a feature it
  never exercises. Taking `DeviceNameService` as an argument instead would
  have kept that test as it was; the criterion decided it.
- **`SyncRepository` is still built by `App`**, not by `SyncModule`.
  Everything else moved into a module, but moving this one would have made
  `sync_module_test` build four services to test a flush timer, and no
  criterion asks for it. Worth revisiting when `T015` reshapes `sync/`.
- **`test/support/test_services.dart`** builds the four services over one
  database exactly as the modules do. Ten test files needed the same
  four-service preamble; without it each would have hand-wired it, and a
  test that hand-wires can pass against a wiring the app does not use.
- **Four test files were renamed** to the class they now drive:
  `note_repository_test` → `note_service_test`, `label_repository_test` →
  `label_service_test`, `device_name_repository_test` →
  `device_name_service_test`, and `document_repository_test` →
  `note_document_test` (its subject is now the document half of
  `NoteService`).

### Looked wrong on the way past, and left alone

Per the prompt, noted rather than fixed:

- **`LabelService` still schedules *note* records.** `purge` strips a label
  id from every note carrying it and queues those notes, so the labels
  domain reaches into the note domain's outbound path. `T005` closes it.
- **The settings coupling moved up a layer rather than going away.**
  `LabelRepository` and `DeviceNameRepository` no longer hold
  `SettingsRepository` — but `LabelService` and `DeviceNameService` hold
  `SettingsService`, for the same reason: the queue's API wants a record id
  and the pointers are where one is found. `T015`'s criterion "no service
  and no repository names a record id" is therefore still entirely open.
  Its description says the coupling is between repositories; after this task
  it is between services.
- **`DocumentRepository.dispose()`** is named in `frontend/CLAUDE.md`'s
  testing notes and does not exist. It predates this task and is not
  something this task's diff should quietly correct.

### Next planned step

Review. `50-result.md` written; status moved to `review`.
