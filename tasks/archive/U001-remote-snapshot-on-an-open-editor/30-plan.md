# Analysis

Rewritten 2026-08-12, after the decision half landed. The rule is
`doc/adr/0030-versions-arriving-under-a-live-editor.md`; nothing about the
outcome is open. What remains is mechanics, and it sits on top of B010.

**Blocked on B010.** Keep-both is the resolution both triggers call — the
outbox gate for a queued row, a closing session for a held one — so it is
built once, in B010, and reached from here. Building it here first means
writing it twice or shipping a device that disagrees with its own push
(ADR-0030, "Build order"). The milestone order was changed to run B010
first.

Three facts from the code shape the work:

- `RecordGateway.receive` runs the whole apply in one transaction, and
  `SnapshotQueue.flush` opens its own. **Flush before entering the apply
  transaction**, not inside it — drift resolves statements through the
  current zone and a nested flush would join a transaction it does not
  belong to (the trap ADR-0016's 2026-08-07 revision records).
- Whether a note owes a snapshot is `SnapshotQueue`'s in-memory dirty set,
  backed by `scheduled_snapshots`. Ask the queue; do not invent a second
  notion of dirty in the editor.
- `NoteSnapshot` carries no record id — the id is a column on
  `record_snapshots` — so moving the note's queued rows to the copy is an
  update of that column.

# Implementation Strategy

Bottom-up, so each step is testable before the next depends on it: the hold
table, then the decision in the funnel, then the session's two reactions,
then the notice.

1. **The hold.** A table keyed by record id holding the payload, written
   when a version is held and read when it is released. One row per record —
   a later version of the same note replaces it (ADR-0030 §3). Deliberately
   *not* ADR-0024's quarantine: different release rule, different freeze
   semantics (see ADR-0024's 2026-08-12 revision before merging the two).
2. **Who is open.** A registry the notes domain owns, telling it which note
   ids have a live session. `EditorSession` registers on open and leaves on
   dispose. Injected, so a test drives it without a widget tree.
3. **The branch**, in the funnel rather than in the editor: no session →
   flush then apply; session with nothing scheduled → apply; session with a
   scheduled edit → hold.
4. **The session reacts.** Applied → reload the note, the labels and the
   document into the `EditorState`. Held → nothing, until dispose.
5. **Session end.** If a version is held for this note, release it through
   B010's keep-both instead of the plain `flushPending`: the held version
   becomes the note, the on-screen text becomes the copy, the note's queued
   rows change address.
6. **The notice.** Non-modal, on the notes list or on the way out of the
   editor — never a modal, never mid-edit (ADR-0027 §5).

# Files to Modify

- `frontend/lib/notes/data/` — the held-version table and its repository.
- `frontend/lib/notes/domain/note_service.dart` — the three-branch apply,
  and the session-end release.
- `frontend/lib/notes/domain/editor_session.dart` — register/unregister,
  reload on apply, release on dispose.
- `frontend/lib/sync/domain/record_gateway.dart` — flush a record before
  applying a version to it (all kinds).
- `frontend/lib/notes/notes_module.dart` — wire the registry.
- `frontend/lib/database/app_database.dart` — the new table.
- Tests: `test/notes/editor_session_test.dart` (a remote apply against an
  open session, both branches), `test/notes/note_service_test.dart` (hold,
  supersede, release), `test/sync/` (flush-before-apply with no session).

# Task Checklist

- [x] Held versions are durable, one row per record, superseded by a later
      version of the same note.
- [x] A record's pending snapshot is flushed before a version is applied to
      it, for every kind.
- [x] A session with nothing scheduled sees the arriving version: note,
      labels and document reload.
- [x] A session with a scheduled edit sees nothing, and its text is intact
      when it closes.
- [x] Session end releases the held version through keep-both: held version
      becomes the note, on-screen text becomes the copy, queued rows follow
      the copy.
- [x] **A held note is frozen in both directions** — not in this list when
      it was written, and the rule without which the remote edit is lost on
      the server anyway. See `40-log.md`.
- [x] A held version left by a killed process is released at the next
      launch.
- [x] Notice is non-modal and never interrupts an edit (B010's, reused).
- [x] `fvm flutter analyze` clean, `fvm flutter test` green.

# Risks

- **The nested-transaction trap** above. It fails at runtime, not at
  compile time, and only when a record is dirty at the moment a version
  arrives — which is exactly the case the tests must drive.
- **A session that dies without dispose** (process killed) leaves a held
  version with no releaser. The next launch has to release it, alongside
  `resumeScheduled()`, or the note stays stale forever.
- **Two holds, one shape.** B003 builds ADR-0024's quarantine. If they end
  up in one table, the reason code has to keep their release rules apart.
- **Reload and cursor.** Replacing the `Document` in a live `EditorState`
  is only safe because this branch runs when nothing is scheduled; if that
  test is ever loosened, it deletes text under a cursor.
