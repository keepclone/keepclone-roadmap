# Execution Log

## 2026-08-11 — agent — context read, plan refined

Read the task files, `roadmap/schema.yml`, `roadmap/instructions.md`, and the
code the task names: `notes_table.dart`, `note_repository.dart`,
`note_service.dart`, `note_snapshot.dart`, `sync_repository.dart`,
`sync_engine.dart`, plus ADR-0011, ADR-0013, ADR-0018, ADR-0024, ADR-0026 and
`doc/architecture.md`. `depends_on` is empty and nothing blocks the work.

Four things the plan, written against the legacy roadmap, no longer matches:

1. **`NoteRepository._write` does not exist.** T016 moved the write funnel up
   into `NoteService._write`; the repository now exposes `update`, which
   applies named fields and stamps `updatedAt`. The stamp belongs wherever
   the trash transition is expressed, which is the repository — `update`
   already owns `DateTime.now()` for `updatedAt`.

2. **There is no drift migration to add.** `AppDatabase.schemaVersion` is 1
   and deliberately so: the upgrade chain was folded away in `cea8a80`
   because no installation ever shipped those shapes, with the note "add a
   real migration the moment there is an install worth migrating". Nothing
   has shipped since, so the column changes in place and the version stays
   at 1. The cost belongs in the result: an existing *developer* database
   has to be deleted, because a fold means no upgrade path.

3. **"Stamped when `trashed` would flip false to true"** is expressible in
   SQL rather than by reading the row first: the trash write can carry
   `WHERE trashed_at IS NULL`, so re-trashing a note already in the trash
   changes nothing, reports no change, and queues nothing. Today it writes a
   row and pushes a snapshot for a change nobody made.

4. **The reader question is decided against ADR-0026, not invented here.**
   The envelope that would let a reader recognise an older payload
   generation is unbuilt, and ADR-0026 records that there is no shipped data
   to grandfather. So: **a payload with no `trashed_at` is a live note**, and
   the boolean is not kept as a fallback reading. Absence is the only way a
   live note is expressed on the wire, and it fails towards showing a note
   rather than hiding or purging one.

Next: the column, the payload, the two repositories, then the tests, then the
ADRs and `doc/architecture.md`.

## 2026-08-11 — agent — implemented

Order of work: `notes_table.dart` → `build_runner` → `note_repository.dart`
→ `note_service.dart` → `note_snapshot.dart` → `record_payload.dart` →
`sync_repository.dart` → tests → docs.

Three decisions taken while writing it:

- **`trash()` and `restore()` on `NoteRepository`**, rather than a
  `trashedAt` parameter on `update`. "Leave the field alone" and "clear the
  field" are different intents and one nullable parameter cannot carry both;
  drift's `Value` can, but that would put a drift type in `NoteService`'s
  call and the domain does not import drift. Two named methods say what they
  do, and the stamp-once rule lives in the `WHERE` of the write that makes
  the transition.
- **`NoteService._writeThenQueue`** generalises the old `_write`: it takes
  the row write and queues the note when the write reports a change. `_write`
  stays as the field-update wrapper, so every mutation still passes one
  funnel and `trash`/`restore` join it without each repeating the
  transaction and the `markDirty`.
- **`parseOptionalRecordTime`** next to `parseRecordTime` in
  `record_payload.dart`, so "absent reads as null, malformed still throws" is
  written once, where every kind's timestamp reading already lives.

## 2026-08-11 — agent — a formatter run restyled the repository

`fvm dart format .` run from the repository root reformatted 86 files.
Cause: `.fvm` lives in `frontend/`, so from the root `fvm` fell back to the
machine's global Flutter 3.22 / Dart 3.4, whose formatter predates the tall
style this codebase is written in. Reverted with `git checkout` on
everything outside this task, then reformatted the eight files it does touch
with the pinned SDK (`frontend/.fvm/flutter_sdk/bin/dart`, Dart 3.8.0).

Worth remembering: **`fvm` only resolves the pin from inside `frontend/`.**
`fvm flutter --version` from the root reports 3.22.1 and from `frontend/`
reports 3.32.0. Everything after this was re-run from `frontend/`.

## 2026-08-11 — agent — validated

From `frontend/`, on the pinned SDK: `fvm flutter analyze` — no issues.
`fvm dart format --output=none --set-exit-if-changed .` — clean.
`fvm flutter test` — 330 passed, 8 skipped (the cross-device tests, which
skip themselves without a backend).

Then brought the real stack up (`docker compose up --build -d` in
`backend/`) and re-ran: **338 passed, 0 skipped**, including "a note trashed
on one device disappears on the other" — so `trashed_at` round-trips through
the real server and deletion still converges. Stack stopped again
afterwards.

The two new retention tests are regression tests: under the old
`updatedAt < cutoff` predicate, "retention runs from the trashing, not from
the last edit" would not purge and "a note trashed just now survives an old
last edit" would purge. Both fail against the code this task replaced.
