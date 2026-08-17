# Reconcile a device the server signed out

# Abstract

Unsynced edits from a signed-out device resurrect deletions

# Context

ADR-0003 has the server sign out devices inactive past 90 days and ADR-0013
specifies what the client must then do; none of that client half exists.

B006 built the first piece: a device rejoining the account its database is
already bound to forgets its pull position and re-reads the log from the
start. It does that only when the device owes the account nothing, because
re-reading rewrites the tables a queued snapshot was assembled from - the
device would show its last pushed version while the account holds the newer
one it is about to push. So today the case that actually matters, a device
carrying edits it never delivered, is the one B006 declines to touch.

Three mechanisms this task builds on exist by the time it runs:

- **The fresh pull is the only source of truth about what still exists.** A
  purged note leaves nothing behind once its tombstone is collected, so head
  tracking cannot answer "is this note gone" - only a complete re-read can.
- **B010 supplies the re-create.** Its keep-both conflict copy - fresh record
  id, no `parentChangeId`, `forkedFrom` naming the version the edit was based
  on - is exactly what a deleted note's edit needs. ADR-0027 already accepts
  that `forkedFrom` dangles when the original is purged. B010 also generalizes
  head tracking to notes, which is what separates "deleted on the account"
  from "never pushed from here".
- **B010's gate handles the survivors.** An edit whose note still exists is an
  ordinary queued row: its parent is either the head, and it pushes, or it is
  stale, and B010 forks it. Neither is this task's business.

# Goal

Detect that re-enrolment follows a server-side sign-out, and settle what the
device brings back against a complete re-read of the log: the records it knows
the account had, minus the records the re-read delivered, is what the account
deleted while it was gone. Those go. An unsynced edit for one of them is
re-created under a new UUID rather than pushed - pushing it under the old id
would quietly undo a delete - and the user is told plainly what happened:
"3 notes you edited were deleted on another device. Restored as new notes."

**The unedited notes are in scope too, decided 2026-08-12.** The task was
first written about the undelivered edits alone, on the reading that deleting
a note nobody edited was a separate decision. It is the same evidence and the
same pass: leaving those notes behind is the very defect B006 set out to fix,
and nothing else will ever correct them, because the tombstone that would have
was collected while this device was signed out.

Restoring happens automatically and the notice is not a modal, per ADR-0027
§5. **This is a deliberate departure from ADR-0013**, which says the client
"offers" to re-create; ADR-0013 predates the keep-both decision, and asking
would put a modal in front of a user who has just signed back in and leave
the rows in limbo until they answer. ADR-0013 gets a revision saying so.

# Acceptance Criteria

- Re-enrolment following a server-side sign-out is reconciled even when the
  device holds undelivered work: B006's condition on
  `hasUndeliveredChanges()` is lifted, and the pull position is forgotten in
  that case too.
- The reconciliation survives an interrupted pull. It runs only after the log
  has drained completely, and a pass that ends on the cursor-did-not-advance
  rail does not count as drained.
- A local note the fresh pull delivered is left to the ordinary push path.
- A local note the fresh pull did not deliver, for which a server head was
  tracked, is dropped: the account deleted it, and no tombstone is coming.
- An unsynced edit for such a note is re-created first: a new record id, a
  root version, `forkedFrom` naming the dead record, marked the way B010
  marks a copy. The queued row for the old id is dropped and never pushed.
- A local note the fresh pull did not deliver and that was never on the
  server is pushed normally, neither re-created nor dropped.
- A queued edit that is itself a trash is dropped rather than re-created:
  the account deleted the note and the edit agrees.
- After the pass, the device agrees with what it sent - every payload it
  pushed or re-created is applied locally, so the re-read cannot leave it
  displaying an older version than the account holds.
- The user is told, without a modal, how many notes it affected, reusing the
  notice B010 builds.
- Non-note kinds are out of scope, and are not dropped for being absent
  either: ADR-0027 §3 already resolves labels and devices by re-assembly and
  lets settings proceed. Sync expresses that by asking the domain rather than
  by naming a kind.
- ADR-0013 gains a revision recording the change from "offers" to "restores
  and says so"; ADR-0003 gains one recording that B006's condition is lifted.
  `doc/architecture.md` and `frontend/doc/architecture.md` follow.
- The scenario runs end to end in `test/integration/live_backend_sync_test.dart`:
  a device edits a note offline, another purges it, the first is signed out,
  re-enrols, and comes back with its text as a new note while the old id
  stays dead on the server.

# Evidence

- ADR-0003:32-41, and its 2026-08-09 revision naming this task as what lifts
  the condition
- ADR-0013:57-68 - resurrection, and why re-creation is under a new UUID
- ADR-0027 §3-§5 - keep-both mechanics, dangling `forkedFrom`, notice not
  modal
- B006 `50-result.md` - what was left open and why
