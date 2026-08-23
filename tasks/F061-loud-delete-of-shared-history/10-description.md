# Say what deleting a note takes from the copies that forked off it

# Abstract

Deleting a note silently deletes the past of every copy of it

# Context

A conflict copy is a new record whose history starts at the fork. Everything
before that fork belongs to both notes and is stored once, under the
original's record id — history is referenced, never copied (ADR-0027 §4).
The copy carries `forkedFrom` and follows it to reach that shared past.

Purging the original takes those versions with it. ADR-0027 calls the
resulting dangling pointer "benign", and for the pointer it is: the copy is a
whole snapshot and functions on its own. **For the user it is not.** A person
who copies a note assumes the copy is complete and that the original is now
disposable. It is not: deleting it destroys versions that exist nowhere else,
and the app says nothing.

Preserving that past instead was considered and rejected. Moving the versions
to the copy is structurally impossible — the record id is additional
authenticated data, so the ciphertext is bound to the original's id, and
handing them over means decrypting and re-encrypting every one of them, which
§4 rejects and which the client has no history to do it with. Keeping them
while the record is deleted needs a new server concept — a record that is
deleted but whose versions are retained because something the server cannot
see depends on them — and storage the user can neither see nor reclaim.

So the decision is to keep the mechanism and stop it being silent: tell the
user what a delete takes with it, and let them decide. That is the correction
ADR-0027 §4 needs — not "benign", but "loud".

Note that the ordinary conflict resolution never reaches this: `F013`'s
keep-one resolves onto the original record, which is what keeps its history.
This is about a delete made later, on its own terms, once the fork is
forgotten.

**The warning cannot sit at trash time alone.** A fork can appear *after* a
note is trashed — an offline device edits a note the account trashed
meanwhile, and the copy it mints names a note already in the trash — and a
note can be trashed on a different device from the one that purges it. So
whoever destroys the history is not reliably the person who was shown the
trash-time dialog.

**And the commonest purge has no dialog at all.** The retention window
expiring is unattended; nothing can ask. That path is answered by making the
dependency visible on the trashed note's own card, while the clock is still
running.

# Goal

Before a note whose versions are the shared past of live copies is deleted,
say what goes with it and how many notes it affects, and let the user
continue or stop. Where nobody can be asked, show the dependency in the trash
while there is still time to act on it. Correct ADR-0027 §4's claim that a
dangling `forkedFrom` is benign.

# Acceptance Criteria

- Every deletion a user confirms warns first when live notes depend on the
  history being destroyed, and can be cancelled: trashing one note, trashing
  a selection, delete-forever, and empty-trash.
- The wording says what the user loses in their terms — the earlier versions
  of the copies, not "a dangling pointer" — and names how many notes.
- A note nothing forked off deletes exactly as it does today, through every
  one of those, with no extra step and no changed sentence.
- The retention window expiring is deliberately exempt from the dialog,
  because nobody is present to be asked. Instead a trashed note whose history
  live notes depend on says so on its card in the trash.
- A dependent that is itself going in the same act does not count: trashing a
  note together with the only copy of it raises nothing, since afterwards
  nothing live depends on that history.
- The conflict review's keep-one is exempt. It trashes the copy, which is not
  a delete made on its own terms, and ADR-0027 §5 requires that flow to stay
  free of modals; the copy is then in the trash, where the card says what
  depends on it.
- The dependency is transitive. A copy of a copy depends on the original's
  history too, and a **trashed** note in the middle of that chain still links
  it — it does not count as a dependent itself, and it does not break the
  walk.
- The check is a local read of `forked_from_record_id` over the notes already
  on the device; no new synced state, no new payload field and no
  bookkeeping push.
- ADR-0027 §4 revised: the dangling pointer is a cost the user is told
  about, not a benign one.
- `fvm flutter analyze` clean, `fvm flutter test` green.

# Evidence

- `doc/adr/0027-fork-detection-and-resolution.md` §4 — history referenced
  not copied, and the two consequences it accepts.
- `doc/adr/0013-deletion-via-tombstone-and-purge.md` — trash, retention and
  purge, which is where the warning has to sit.
- `frontend/lib/notes/data/notes_table.dart` — `forkedFromRecordId`, which
  makes "what forked off this note" a query.
- `F013` — the surface where copies are reviewed, and where keep-one is
  arranged so it never triggers this case.
- `doc/design-notes/2026-08-20-one-conflict-algorithm.md` — the options
  weighed, and why loud beats preserved; its `still_open` entry on the trash's
  own expiry and empty-trash is what this task closes.
