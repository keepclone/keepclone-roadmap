# Execution Log

## 2026-08-10 — agent — context read, boundary decided, execution started

Task was `ready` with a prompt and a plan; `depends_on` is empty, so
nothing gated it.

Read `schema.yml`, `instructions.md`, `00-meta.yml`, `10-description.md`,
`20-prompt.md`, `30-plan.md`, `doc/adr/README.md`, ADRs 0011, 0017, 0018,
0023 and 0024, `frontend/doc/architecture.md`, and the code:
`sync/data/sync_repository.dart`, `notes/data/note_repository.dart`,
`notes/data/label_repository.dart`, `sync/domain/note_snapshot.dart`,
`sync/data/snapshot_queue.dart`, `main.dart`, and the five places that
build a `SyncRepository` in `test/`.

**Where the line goes was the one real decision.** After `_applyNote`
moves, `SyncRepository` still holds two things that touch note tables:
`_forget` (the tombstone and purge path) and `notesPastTrashRetention` (a
read). The acceptance criterion says the sync layer holds no inline note
drift statements, which read literally would take both. Neither was moved,
for a reason the description itself supplies: what makes the duplication a
defect is that *adding a note column means editing two files that do not
import each other*. Only `_applyNote` had that property. `_forget` deletes
whole rows and is unaffected by any new column, and splitting it would be
actively worse — its note-table deletes are inseparable from the queue-row
deletion beside them (a queued push for a deleted note resurrects it on
arrival), so a `NoteRepository.forget` that could not touch `sync`'s tables
would be a half-delete waiting to be misused. `notesPastTrashRetention` is
a read that `B004` rewrites onto `trashedAt`; moving it now would collide
with that task for no gain. Both are recorded as follow-ups rather than
silently ignored.

`applyRemote(String noteId, NoteSnapshot)` takes the record id positionally
because for a note the record id *is* the note id — the same shape every
other write in `NoteRepository` already has.

Status moved `ready → in-progress`.

Next: move the method, thread `noteRepository` through the five
construction sites, add the queue-free intake test, update the docs.

## 2026-08-10 — agent — implementation, docs and validation

Moved as planned. The transaction body split into `_replaceLabels` and
`_replaceDocument` on the way, which is what let the "labels are replaced,
not merged" and "a document-less snapshot leaves the local row alone"
rules each sit on the thing they govern instead of inside one 40-line
method.

`dart:convert` is the only import the sync layer shed; the other three
feature repositories are still needed there, and `NoteRepository` joined
them. That is expected — this task routes the note kind to its domain, it
does not build `ADR-0023`'s registry, so the dispatch and its imports stay
where they are.

Two documentation surprises, both found by grepping for the old identifier
rather than by reading:

- `ADR-0024` cites `_applyNote` by name as the example of an apply that is
  already transactional. Renamed in place; the claim is unchanged and
  still true.
- `ADR-0023`'s "what is wrong today" is now half wrong. Added a revision
  recording what this task built and what it did not, and left the status
  at *unbuilt* — the registry, the id adoption and the labels/settings
  rule are all still in `sync/`.

`fvm flutter analyze`: no issues. `fvm flutter test`: 290 passed, 8
skipped (the live-backend integration file, which self-skips with no
server on `localhost:8080`).

Status moved `in-progress → review`.

## 2026-08-10 — agent — correction after reading the board

Wrote in `50-result.md` that no task carries `ADR-0023`'s remainder. Wrong:
`T015` (`ready`, `v1`) is exactly that task and names this one as its
precursor. Corrected, and `T015`'s evidence line numbers were updated to
where the code moved — it cites four ranges in `sync_repository.dart`, all
shifted by this change.
