# Commit

```text
fix(frontend): measure trash retention from when the note was trashed

Retention selected trashed notes whose updatedAt had passed the window,
and updatedAt means last edited. The two agreed only because trashing
happened to stamp it: any later write to a trashed note -- a label
unlinked, or the rewrite that deleting a label for good forces -- quietly
granted it another seven days, and a snapshot whose last edit predated
its trashing came due before anyone could see it in a trash view.

The `trashed` boolean becomes `trashedAt`, a nullable stamp, in the
column and in the payload as `trashed_at`. Every device reads the same
moment out of the same snapshot, so they reach the same conclusion
without comparing clocks. A payload without the field is a live note.

Trashing a note already in the trash now leaves its stamp alone and
pushes nothing, rather than restarting the clock it should not touch.

Implements B004. ADR-0013 and ADR-0018 revised.
```

# Summary

`notes.trashed` (boolean) is replaced by `notes.trashedAt` (nullable
timestamp), and `SyncEngine`'s purge pass selects on it. The boolean is
gone rather than kept beside the stamp: two fields for one state can
disagree, and "trashed, with no stamp" is exactly the state with no honest
retention answer.

The reader question the task asked to settle — what a snapshot lacking the
field means — is decided as **absent means live**, and written into
ADR-0013, `doc/architecture.md` and the field's own doc comment. It is the
only coherent reading once the boolean is gone: absence is how a live note
is expressed, so there is nothing else to infer from it. Nothing has
shipped, so there is no older writer to grandfather
([ADR-0026](../../../adr/0026-payload-format-versioning.md) says as much),
and it fails towards showing a note rather than hiding or purging one.

**No schema version bump.** `AppDatabase.schemaVersion` is deliberately 1,
its upgrade chain folded away because no installation ever shipped those
shapes. This changes the shape rather than migrating it; the cost is under
Follow-up.

# Changes

**The column and the stamp**

- `notes_table.dart` — `BoolColumn trashed` → `DateTimeColumn trashedAt`,
  nullable, with why a stamp is needed rather than a flag.
- `NoteRepository.trash` / `.restore` — the transition, which `update` no
  longer carries. `trash` writes `WHERE trashed_at IS NULL`, so a note
  already in the trash keeps its stamp, reports no change, and queues
  nothing; `restore` clears it. `update` lost its `trashed` parameter:
  "leave the field alone" and "clear the field" are different intents that
  one nullable parameter cannot express.
- `NoteService.trash` / `.restore` call them through `_writeThenQueue`, the
  generalised half of the old `_write` — it runs a row write and queues the
  note when the write reports a change, so every mutation still goes through
  one funnel.

**The wire**

- `NoteSnapshot.trashed` → `NoteSnapshot.trashedAt`, encoded as
  `trashed_at` (ISO-8601, UTC, present only while the note is in the trash)
  and read back through `parseOptionalRecordTime` — a new sibling of
  `parseRecordTime` in `record_payload.dart` that reads an omitted field as
  null while still throwing on a malformed one.

**The purge**

- `SyncRepository.notesPastTrashRetention` selects `trashedAt < cutoff`. A
  live note has no stamp and a null never compares less than the cutoff, so
  nothing outside the trash is selected; the doc comment says so, since that
  is SQL's three-valued logic doing the filtering rather than a predicate a
  reader can see.

# Tests

Five new, all of which fail against the code this replaces:

- `sync_engine_test.dart` — *retention runs from the trashing, not from the
  last edit* (trashed 30 days ago, written to today: still purged), *a note
  trashed just now survives an old last edit* (the other direction), and *a
  live note is never past its retention*.
- `note_service_test.dart` — *a later write to a trashed note leaves its
  stamp alone*, and *trashing a note already in the trash keeps its stamp*
  and queues nothing.

*restoring brings a note back* now also asserts the cleared stamp reaches
the wire, since that absence is what tells a sibling the note is live.

Run from `frontend/` on the pinned SDK: `fvm flutter analyze` clean,
`fvm dart format --set-exit-if-changed` clean, `fvm flutter test`
**330 passed / 8 skipped**. With the real backend up (`docker compose up`
in `backend/`) the skips run too: **338 passed / 0 skipped**, including *a
note trashed on one device disappears on the other* — so `trashed_at`
round-trips through the server and deletion still converges.

# Documentation

- **ADR-0013** — the trash stage now names `trashed_at`; a new paragraph
  says why the clock has to be a property of the note rather than
  `updated_at`, and a 2026-08-11 revision records the field change, the
  absent-means-live reading and the stamp-once rule.
- **ADR-0018** — a 2026-08-11 revision records the payload change, what it
  is *not* (no envelope field, no kind, nothing about record ids), and that
  the labels record's `trashed(name)` entry state is a different thing
  sharing a word.
- **ADR-0011** — its note-metadata list names `trashed_at`.
- **`doc/architecture.md`** — the snapshot field list, the Deletion section
  (what the stamp is and why `updated_at` will not do), the unbuilt-UI note,
  and a new "things that bit us" entry: *a nearby timestamp is not the
  timestamp*.

# Follow-up

- **An existing developer database breaks.** No migration means no upgrade
  path, so a local `keepclone.sqlite` from before this change has to be
  deleted. No user data is at stake — nothing has shipped — and this is the
  standing consequence of the folded schema, not new to this task.
- **The trash view still orders by `updatedAt`.** `watchTrash` predates a
  stamp it could order by; "recently trashed first" is F011's call when a
  trash screen exists.
- **Restoring still bumps `updatedAt`**, so a restored note returns to the
  top of the list rather than to where it was. Pre-existing, also F011's.
- **A data migration** once accounts hold notes, as the task description
  anticipated. Nothing to do until then.
