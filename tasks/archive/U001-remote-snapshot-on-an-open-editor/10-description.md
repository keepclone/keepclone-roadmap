# Decide and implement what happens when a remote snapshot lands on an open editor

# Abstract

Remote edit silently lost under a live editor

# Context

EditorSession holds an EditorState from open(); applyRemote writes the
documents row underneath it and the next local transaction overwrites the
row from the stale in-memory copy. The remote edit is lost with no notice.

## The rule is decided; the mechanics are not (2026-08-12)

The decision half of this task is done, and
`doc/adr/0030-versions-arriving-under-a-live-editor.md` records it, argued
with the user before it was written:

- **No session on the note** — its pending snapshot is flushed, then the
  arriving version is applied. Not an editor rule: assembly is deferred, so
  between a change and its flush the edit exists only in the domain tables,
  where the outbox gate cannot see it.
- **A session with nothing scheduled** — the version applies and the session
  reloads. A note being read stays live, as in Keep.
- **A session with a scheduled edit** — the version is *held*, durably, with
  its payload. A live session is a continuous writer: applying underneath it
  would be undone by the next keystroke, and reloading would delete text
  under a cursor.

At session end the held version becomes the note and the text that was on
screen becomes the conflict copy (ADR-0027 §4, unchanged), taking the note's
queued rows with it. Keep-both is one resolution with two triggers — the
outbox gate for a queued row, a closing session for a held one.

## Why this is blocked on B010 (2026-08-12)

Keep-both is B010's to build, and building it here first would mean writing
it twice. The alternative orderings were walked and both are worse than
today: flushing the local edit before applying the held version leaves this
device showing one version while it pushes another, and applying before
flushing simply drops the user's unsaved text. Recorded under "Build order"
in ADR-0030.

# Goal

Implement the rule ADR-0030 records: hold an arriving version while a
session has an unassembled edit, apply-and-reload while it does not, flush
before applying where no session exists, and resolve the held version
through B010's keep-both when the session ends.

# Acceptance Criteria

- ~~An ADR records the chosen rule and why the alternatives were rejected,
  argued with the user before it is written.~~ Done 2026-08-12:
  `doc/adr/0030-versions-arriving-under-a-live-editor.md`.
- A remote snapshot arriving for a note with an open editor loses neither
  side silently.
- EditorSession and NoteRepository.applyRemote implement the recorded rule,
  with a test driving a remote apply against an open session.
- A held version survives the process that held it, and a later version of
  the same note supersedes it.
- doc/architecture.md and frontend/doc/architecture.md describe it.

# Evidence

- architecture.md:288
- frontend/lib/notes/domain/editor_session.dart:35-62 - the EditorState
  held from open()
- frontend/lib/notes/domain/note_service.dart:148 - the applyRemote that
  writes underneath it (moved out of the sync layer by T004)
- frontend/lib/notes/domain/editor_session.dart:151-171 - the transaction
  that writes the in-memory document back over it
- frontend/lib/sync/data/snapshot_queue.dart:98-113 - markDirty writes a
  marker, not a payload: the window the gate cannot see
