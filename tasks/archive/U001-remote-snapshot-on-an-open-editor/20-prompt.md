# Execution Prompt

Rewritten 2026-08-12. The decision this task was created to make is made:
read `doc/adr/0030-versions-arriving-under-a-live-editor.md` first, then
`10-description.md` and `30-plan.md`. Do not reopen the rule — it was argued
with the user and the alternatives are recorded with their reasons.

---

Check B010 is done before starting: keep-both belongs to it, and this task
calls it rather than building a second copy of it.

Implement ADR-0030 in the notes domain and in `EditorSession`. A version
arriving for a note with a live session and an unassembled edit is held
durably with its payload; a session with nothing scheduled applies and
reloads; a note with no session has its pending snapshot flushed before the
version is applied, which is the general half and belongs in
`RecordGateway.receive` rather than in the notes domain. At session end,
release a held version through B010's keep-both: the held version becomes
the note, the text that was on screen becomes the conflict copy, and the
note's queued outbox rows change address to the copy.

"Unassembled edit" is the queue's dirty set and nothing else — ask
`SnapshotQueue`, do not track dirtiness a second time in the editor.

Flush *outside* the apply transaction (see the risk in `30-plan.md`).

Tests must drive a remote apply against a genuinely open session, both
branches, and must cover a held version surviving a process that never got
to release it. Update `doc/architecture.md` and
`frontend/doc/architecture.md` if the built shape differs from what they
already describe — both were written in the same pass as the ADR and
describe the rule, not the code.
