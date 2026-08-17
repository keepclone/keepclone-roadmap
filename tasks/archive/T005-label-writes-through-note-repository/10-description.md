# Route the labels domain's note writes through NoteService

# Abstract

A side door around the note funnel

# Context

Purging a label strips its id from every note carrying it, and that write
does not go through the note domain. `LabelRepository.stripFromNotes`
deletes the `note_labels` rows and then open-codes what the note funnel
does — update `notes` with a fresh `updatedAt` — while `LabelService`
open-codes the other half, `scheduleNote` per touched note. The note domain
is never told.

The two paths already differ. `NoteService._write` queues **only when a row
actually changed**; the labels path stamps and queues unconditionally, once
per `note_labels` row it found. `note_labels` carries no foreign key
(deliberately — `note_labels_table.dart` says why), so a row can name a note
that no longer exists, and the labels path then queues a snapshot for a note
there is nothing to snapshot.

`B004`'s `trashedAt` stamp lands in the note funnel. Every write that skips
the funnel silently skips the stamp with it, which is why that task comes
first.

## What `T016` already did, and did not do

`T016` moved orchestration into services, so the shape of this fix is
settled and small:

- **The funnel already exists and is already public.** `NoteService.touch`
  (`note_service.dart:124`) is exactly "something about this note changed in
  another table" — it stamps `updatedAt` and queues, in one transaction,
  only when a row changed. `addLabel` and `removeLabel` already use it.
- **The side door moved but stayed open.** It is now split across two
  classes: the `notes` row write sits in `LabelRepository.stripFromNotes`
  and the `scheduleNote` sits in `LabelService._stripFromNotes`.
- **`LabelService` keeps its queue.** It still needs `scheduleLabels` for
  its own record; what goes is `scheduleNote`, which is the note domain's to
  call.

# Goal

The labels domain stops writing note rows and queueing note records. A label
purge reaches notes through `NoteService.touch` and nowhere else, so it
inherits the funnel's rules — including `B004`'s stamp — instead of
re-implementing them.

# Acceptance Criteria

- `LabelService` takes `NoteService` and calls `touch(noteId)` for each note
  a purge stripped. `NotesModule` builds them in that order; there is no
  cycle, because nothing in the note domain reaches back.
- `LabelRepository.stripFromNotes` deletes the `note_labels` rows and
  returns the notes it touched, and writes no `notes` row.
- `LabelService` no longer calls `SnapshotQueue.scheduleNote`. It keeps
  `scheduleLabels`, which is its own record.
- **A purge queues exactly the notes that changed.** A `note_labels` row
  naming a note that does not exist queues nothing — today it queues a
  snapshot for a note the assembler will find missing. That is the defect,
  and the test builds the state directly, since no foreign key prevents it.
- `B004`'s `trashedAt` rule demonstrably applies to a label purge, by the
  same route every other note write takes.
- The purge still commits as one transaction: the label marker, the
  `note_labels` deletions and every `touch` together, as they do today.
- No wire change, no schema change, and the pushed payloads are unchanged.
- `fvm flutter analyze` clean, `fvm flutter test` green.

# Evidence

- `architecture-and-drift-review.md` B4 — the original finding.
- `frontend/lib/notes/data/label_repository.dart:57-74` —
  `stripFromNotes`, whose own doc comment names this task as what closes it.
- `frontend/lib/notes/domain/label_service.dart:225-231` — the other half,
  `scheduleNote` per touched note.
- `frontend/lib/notes/domain/label_service.dart:115-127` — `purge`, the only
  caller.
- `frontend/lib/notes/domain/note_service.dart:124` — `touch`, already
  public; `note_service.dart:181-198` — `_write`, and the
  `if (changed)` this task is about.
- `frontend/lib/notes/data/note_labels_table.dart` — no foreign key, stated
  as a decision. That is what makes the failing case constructible.
- `frontend/test/notes/label_service_test.dart:107,122,221` — the three
  tests that already cover purging and its queueing; the new case belongs
  beside them.
- `T016` — the precursor: it created `NoteService.touch` and moved the side
  door up a layer without closing it.
