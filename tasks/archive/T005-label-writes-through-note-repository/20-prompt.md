# Execution Prompt

Read `10-description.md` first: this prompt assumes its context and evidence
and does not repeat them.

---

Close the last side door around the note funnel. `T016` already built the
funnel and made it public, so this is wiring plus one test, not a design.

1. Give `LabelService` a `NoteService`. `NotesModule` builds `NoteService`
   first and passes it in; nothing in the note domain reaches back, so there
   is no cycle to design around.
2. `LabelRepository.stripFromNotes` deletes the `note_labels` rows and
   returns the note ids it touched. Delete the `notes` update from it — that
   is the note domain's write, and `NoteRepository.update` already does it.
3. `LabelService._stripFromNotes` calls `_notes.touch(noteId)` for each
   returned id instead of `_snapshots.scheduleNote(noteId)`. Keep the
   surrounding `_transactor.run`: `touch` nests inside it, which is what
   keeps the whole purge one transaction. Drop `scheduleNote` from this
   class entirely; `scheduleLabels` stays.

**Write the failing test first, and make sure it fails.** The defect is that
the labels path queues per `note_labels` row rather than per note that
changed. Insert a `note_labels` row naming a note id with no `notes` row —
there is no foreign key, deliberately — then purge that label and check the
outbox holds nothing for it. Against today's code it queues; after the
change it must not. A test written after the fix would pass either way and
prove nothing.

Then verify `B004`'s `trashedAt` stamp reaches a label purge, which it does
by construction once the write goes through the funnel. If `B004` has not
landed, say so and stop rather than working around it.

Everything else about a purge stays as it is: the label marker, the alias
stripping, one transaction, and the notes that really changed still queued.
No wire change, no schema change. `fvm flutter analyze` clean,
`fvm flutter test` green.
