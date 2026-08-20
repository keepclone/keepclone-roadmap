# Review conflict copies

# Abstract

A conflict copy exists but cannot be compared or resolved

# Context

Re-scoped 2026-08-09, and again 2026-08-20. As first written, this task
reconstructed the last-write-wins loser from retained history after the fact,
because nothing captured it at the moment of loss. ADR-0027 changed the
premise: the outbox gate (`B010`) detects the fork at that moment and keeps
both sides automatically — the pulled version stays the note, the local edit
becomes a conflict copy carrying `forkedFrom: {recordId, changeId}`. The copy
is durable and synced before any UI exists.

What `B010` deliberately does not build is the resolution surface: the copy
appears as a note with a rewritten title, the notice says it exists, and that
is all. Comparing the two and collapsing back to one note is this task, and
now it is the whole of this task.

**The inbound recovery step is gone.** It survived the 2026-08-09 re-scope as
"defence in depth": an inbound fork — a version arriving whose parent is not
the version it supersedes — is applied under seq order, and its overwritten
side exists only in retained history. Preparing this task found that the case
is not a conflict this device has at all, that the client-side gate has a race
window which makes a stale parent no proof of a misbehaving client, and that
the right answer is to close the window rather than to build a fourth
resolution path. `B022` does that, and retires ADR-0027 §2's promise that this
task recovers the overwritten side. The reasoning is in
`doc/design-notes/2026-08-20-one-conflict-algorithm.md`.

Still no OT and no CRDTs, and now no merge affordance either: resolution is
reading, choosing and trashing. A diff would have to run over the editor's
document structure, and a merge UX nobody can use confidently is worse than
three clear buttons.

**A second kind of copy arrived with `F012`, and it is misnamed.** A device
the server signed out comes back with edits for notes the account deleted
while it was gone, and those edits are kept as notes of their own through the
same path — fresh id, root version, `forkedFrom` naming the dead record — so
they are titled `Conflicted copy:` too. Nothing conflicts with them: the note
they came from is purged, and the copy is the only side there is. The title
was reused deliberately (`F012`'s criteria asked for the copy to be marked the
way `B010` marks one) and left for this task, which owns what a copy looks
like to the user. Decided 2026-08-20: the mark leaves the title entirely and
becomes a field on the record, so the two kinds can be named truthfully and
the user's own words are never rewritten.

# Goal

Give a conflict copy a review surface: the copy and the note it forked off,
side by side and labelled which is whose, with three outcomes — keep both,
keep mine, keep theirs. Works on any device, since both sides are ordinary
synced notes.

# Acceptance Criteria

- A note carries what kind of copy it is on the record: a nullable cause,
  `edited_in_two_places` or `deleted_elsewhere`, set where the copy is
  written and syncing with it. `NoteService._conflictedTitle` is retired and
  no copy's title is rewritten.
- A copy is marked on its card, and so is the note it forked off, while a
  live counterpart exists and the cause has not been cleared. The mark is
  derived from that state — no second stored flag, no bookkeeping push.
- From a copy, its counterpart, or the notice, the user reaches a comparison
  of the two, labelled which is whose.
- **Keep both** clears the cause. Both notes stay, unmarked, ordinary.
- **Keep theirs** trashes the copy. **Keep mine** writes the copy's content
  as a new version of the *original* record and then trashes the copy — both
  outcomes leave the original standing, so the survivor keeps its history and
  `forkedFrom` never dangles because of a user's choice.
- Keep-one goes through the ordinary trash (ADR-0013), so it is undoable for
  the retention window, and the undo restores the marking with the note.
- A dangling `forkedFrom` — the original purged, which is every
  `deleted_elsewhere` copy by construction — degrades to the copy alone with
  an explanation of what happened to it, never an error and never a
  comparison against a note that is not there.
- A restored-after-deletion note is never called a conflicted copy: it says
  the note it came from was deleted on another device and that this edit was
  kept.
- No merge affordance: no diff, no three-way merge, no apply-this-change.
- The comparison works on a device other than the one that made the copy.
- No OT, no CRDT, no server change.
- ADR-0027 §4 and §5 revised for keep-one resolving onto the original and for
  where a copy's mark lives.
- `fvm flutter analyze` clean, `fvm flutter test` green.

# Evidence

- `doc/adr/0027-fork-detection-and-resolution.md` — keep-both, the copy's
  fields, reference-not-copy history.
- `doc/design-notes/2026-08-20-one-conflict-algorithm.md` — the session that
  re-scoped this task, and the two it produced.
- `B010` — creates the copies, and writes the title this task retires.
- `doc/adr/0013-deletion-via-tombstone-and-purge.md` — trash as the undo
  layer under keep-one.
- `F012` `50-result.md` — where the second kind of copy comes from, and why
  it borrowed this one's title.
- `B022` — closes the race that made the inbound case look like this task's
  problem. `F061` — the deletion warning that the shared-history model needs.
