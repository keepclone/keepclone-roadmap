# Commit

```
feat(frontend): hold a version arriving under a live editor

A note somebody is typing into is no longer overwritten underneath
them. While its session still owes a snapshot the arriving version
waits, durably, and the note is frozen in both directions; when the
session ends that version becomes the note and the text on screen
becomes a conflict copy. A session with nothing outstanding applies
and reloads, so a note being read stays live.

Implements ADR-0030.
```

# Summary

`EditorSession` held an `EditorState` loaded at open; `NoteService.applyRemote`
wrote the `notes` and `documents` rows underneath it, and the session's next
transaction wrote its in-memory document back over them. Which side survived
was decided by whether the user happened to type again — and both directions
were silent.

The rule ADR-0030 records is now built. It turns on what the note *owes*,
not on what the screen is doing:

| The note | The arriving version |
|---|---|
| no session | its pending snapshot is taken, then the version applies |
| session, nothing scheduled | applies, and the editor reloads |
| session, scheduled edit | held until the session ends |

# Changes

## The first row is not about editors

`RecordGateway.receive` now flushes a record's pending snapshot before
applying a version to it, outside the apply's transaction. Assembly is
deferred, so between a change and its flush the edit exists only in the
domain tables, where no outbox rule can see it — there is no queued row yet.
Taking the snapshot first turns it into a row the fork rule can resolve, for
every kind, not just notes.

## The hold

- **`held_note_versions`** (new, in the notes domain): one row per note,
  holding the arriving payload verbatim and the version the two sides last
  agreed on. Replaced by anything newer — a note is a whole snapshot, so the
  newest held version says everything the earlier ones said. The payload
  rather than a re-fetch marker: the cursor has already moved past it, and
  `records:fetch` answers with the *newest* version, which after the
  session's own commit is this device's own text.
- **`RecordHandler.heldInstead`** (default: nothing) is where a kind says it
  is not ready to apply. Only notes are, and `NoteService.holdIfEditing`
  is the rule: a session is open *and* `RecordGateway.hasPendingSnapshot`
  says the note still owes one. Asked of the queue rather than tracked again
  in the domain, because two notions of dirty would eventually disagree and
  the disagreement would be a lost edit.

## The freeze, which ADR-0030 did not have

A held note is frozen in both directions. A session flushes every five
seconds of quiet, and each of those rows is assembled from tables that
provably exclude the held version — releasing one overwrites that version on
the server, winning simply by arriving later. `SyncEngine._released` asks
`RecordGateway.isFrozen` and leaves those rows queued; they leave the outbox
with the conflict copy when the session ends. This is ADR-0024 §2's rule and
ADR-0028's `frozen-by-inbound-hold`, one task ahead of the seam that names
it.

## The session

- Registers on construction and calls `NoteService.endSession` on dispose,
  which replaces the bare `flushPending`: either the commit on close that
  always happened, or the settlement below.
- **Showing an arriving version replaces the `EditorState`**, because
  AppFlowy's `Document` is final on it. The session swaps the field,
  re-subscribes its transaction listener and notifies;
  `AppFlowyEditor.didUpdateWidget` picks it up. The undo history goes with
  it, which is honest — it described a document this note no longer has —
  and this branch only runs when the session had nothing outstanding.

## Settling, in one transaction

`NoteService._release` reads the local text out of the domain tables,
withdraws what the note owed (`RecordGateway.withdraw` → queued rows *and*
the pending snapshot), writes the conflict copy, and only then lets the held
version overwrite the tables the local text came from. Split up, a crash in
the middle either loses that text or leaves a hold that makes a second copy
at the next launch.

`releaseHeldVersions()` runs at launch from the same post-frame callback as
`resumeScheduled()`, and before it: a killed process leaves the version
durable and the session not.

The notice needed no new code — B010's `conflictCopies` stream and the
notes-list `SnackBar` cover this trigger too.

# Tests

- `fvm flutter analyze` — clean.
- `fvm flutter test` — **360 passed, 8 skipped** (the live-backend
  integration tests skip themselves with no server on `:8080`).
- Backend untouched.

Seven new tests in `editor_session_test.dart`, driving the real
`RecordGateway.receive` against a real open session:

- is shown when the editor has nothing outstanding
- waits while the editor still owes a snapshot
- freezes what the note owes until the editor closes
- is superseded by a later version of the same note
- becomes the note when the editor closes, and keeps both
- leaves nothing queued that would push the local text back
- is released at the next launch when the process died first (a second
  stack over the same database, which is what a relaunch is)

One in `sync_engine_test.dart`: a note holding a version pushes nothing
meanwhile — end to end against the fake server, proving the frozen row does
not overwrite the version the device waited on.

The file's debounce moved from 20 ms to an hour: whether a note still owes a
snapshot is the condition every one of these turns on, and a timer deciding
it between two lines would make them mean nothing. No existing test depended
on it firing.

# Documentation

- **ADR-0030** → `Accepted, revised, built`, with a revision recording that
  its cost section was wrong about the outbox: the corrected text says the
  two inbound holds *agree* on freezing and differ on what releases them.
- **ADR-0024** carried the same wrong sentence in its 2026-08-12 revision
  (written in the same pass) and is corrected the same way.
- `doc/architecture.md` — the freeze in the sync loop; the "not built yet"
  entry for this rule removed; two of the gate's three hold reasons now
  built.
- `frontend/doc/architecture.md` — the built mechanism under "A live session
  is a writer": the freeze, the single transaction and why its order is
  load-bearing, the launch release, and the `EditorState` swap;
  `held_note_versions` added to the persistence table with why it sits with
  the domain tables rather than sync's.

# Follow-up

- **F043** (the outbox gate) should absorb both inline checks — `conflict`
  from B010 and `frozen-by-inbound-hold` from here — and add
  `rejected-permanently`. Neither rule should change in the move, only where
  it is asked.
- **B003** builds ADR-0024's quarantine. It is the *other* inbound hold:
  same outbox freeze, different release rule, and it keeps a chain where
  this one keeps a row. ADR-0024's revision spells out which is which.
- **F013** owns the review surface for a conflict copy, whichever trigger
  made it.
- A hold left by a previous process is invisible to `endSession`'s in-memory
  shortcut until `releaseHeldVersions()` has run. The note stays frozen
  meanwhile — nothing is lost, and the next launch settles it — but a
  session opened on that exact note in the first moments after launch would
  close without settling. Worth closing when F043 gives holds a common home.
