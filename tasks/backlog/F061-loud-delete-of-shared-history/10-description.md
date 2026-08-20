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

# Goal

Before a note whose versions are the shared past of live copies is deleted,
say what goes with it and how many notes it affects, and let the user
continue or stop. Correct ADR-0027 §4's claim that a dangling `forkedFrom`
is benign.

# Acceptance Criteria

- Trashing a note that live copies name in `forkedFrom` warns first, saying
  what is lost and for how many notes, and can be cancelled.
- The wording says what the user loses in their terms — the earlier versions
  of the copies, not "a dangling pointer".
- A note nothing forked off trashes exactly as it does today, with no extra
  step.
- Copies that are themselves trashed do not raise the warning: nothing live
  depends on that history.
- Emptying the trash, and the retention window expiring, are covered by the
  same rule or deliberately exempted, with the choice stated.
- The check is a local query over `forked_from_record_id`; no new synced
  state and no bookkeeping push.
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
  weighed, and why loud beats preserved.
