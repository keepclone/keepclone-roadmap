# Analysis

Position 13 of 34 in the v1 execution order.

One nullable column and one wire field today; a data migration once accounts
hold notes. T005, F007 and v2/v3 items all assume it exists.

Retention is keyed off `updatedAt`, which means *last edited* and not *when
this went to the trash*. The two coincide only because trashing happens to
stamp `updatedAt` — nothing holds them together. Any write to a trashed row
moves the clock: a label unlinked from it, or the rewrite ADR-0018 requires
when a label is deleted for good, silently restarts a seven-day timer on
every trashed note carrying it. In the other direction a snapshot whose
`updatedAt` predates its trashing purges a note the user has not had a
chance to see in the trash. `trashedAt` is the clock the retention rule
actually means.

# Implementation Strategy

The `trashed` boolean is replaced, not supplemented: two fields for one
state would let them disagree, and "trashed with no stamp" is exactly the
state that has no honest retention answer.

The transition, not just the value, moves into the repository. `trash()` and
`restore()` are separate methods rather than a `trashedAt` parameter on
`update`, because "leave this field alone" and "clear this field" are
different intents that one nullable parameter cannot carry — and because the
stamp-once rule is a `WHERE trashed_at IS NULL` on the write rather than a
read-then-decide in the caller.

`NoteService` keeps one funnel: the part of `_write` that queues the note
when a row actually changed becomes `_writeThenQueue`, which `trash`,
`restore` and `_write` all pass through.

# Files to Modify

- `frontend/lib/notes/data/notes_table.dart` — the column
- `frontend/lib/notes/data/note_repository.dart` — `trash`, `restore`, the
  two queries that filter on trash state, `snapshot`, `replace`
- `frontend/lib/notes/domain/note_service.dart` — `_writeThenQueue`
- `frontend/lib/notes/domain/note_snapshot.dart` — field and JSON
- `frontend/lib/sync/domain/record_payload.dart` — optional timestamp
- `frontend/lib/sync/data/sync_repository.dart` — the retention predicate
- tests: `note_service_test.dart`, `sync_engine_test.dart`
- `doc/adr/0013`, `doc/adr/0018`, `doc/adr/0011`, `doc/architecture.md`

# Task Checklist

- [x] Replace `trashed` with a nullable `trashedAt` in `notes_table.dart`
      and regenerate. No schema version bump: the chain is deliberately
      folded at 1 (`app_database.dart`), so this changes the shape rather
      than migrating it.
- [x] `NoteRepository.trash` stamps only a note that is not already in the
      trash; `restore` clears the stamp. Both report whether anything moved.
- [x] `NoteSnapshot.trashedAt`, `trashed_at` on the wire, read back through
      an optional-timestamp reader.
- [x] `SyncEngine.notesPastTrashRetention` selects on `trashedAt`.
- [x] Decide and document how a reader treats a snapshot that lacks the
      field: **absent means live**, per ADR-0026's "no legacy generation to
      grandfather".
- [x] Record the wire change in ADR-0013 and ADR-0018, correct ADR-0011's
      field list, and update `doc/architecture.md` in the same pass.
- [x] Run `fvm flutter analyze` and `fvm flutter test`.

# Risks

- **The column change breaks an existing developer database.** No migration
  means no upgrade path; a local `keepclone.sqlite` predating this has to be
  deleted. Nothing has shipped, so no user data is at stake.
- **Restoring still bumps `updatedAt`**, so a restored note returns to the
  top of the list rather than to where it was. Pre-existing, and F011's
  question when a trash screen exists.
