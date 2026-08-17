# Execution Prompt

Read `10-description.md` and `doc/adr/0027-fork-detection-and-resolution.md`
first; this prompt assumes both.

Implement fork detection and per-kind resolution:

1. Add `parentChangeId` to the payload envelope (`RecordPayload` and the
   per-kind encoders in `SnapshotQueue`), stamped at assembly time: the
   record's current head change id, or the previous queued row's change id
   when one exists, or absent for a first version.
2. Generalize head tracking: record `(recordId, seq, clientChangeId)` for
   every applied and every acked version, all kinds — extend
   `trackServerVersion` and its table rather than inventing a sibling.
3. Expose `client_change_id` in the pull DTO (backend `PullResponse` row +
   frontend `RemoteSnapshot`), additive.
4. In the push path, before sending: a queued row whose parent is neither
   an own queued change id nor the record's head is a fork. Route
   resolution through the T015 registry (`resolveFork` per kind): notes
   keep-both (build the copy from the frozen payload — new uuid, no
   parent, `forkedFrom`, "Conflicted copy" title prefix — queue it,
   drop the stale row), labels/devices re-assemble, settings proceed.
5. Log the inbound anomaly (pulled version with non-head parent).

If F043 (outbox gate) is not yet built, do the check inline where
`_pushQueued` reads the queue; F043 will lift it into the gate seam.
Keep the resolution behind the registry from the start.

**Vocabulary.** Say "domain tables" for the client's own tables: a
snapshot is assembled *from* them, and there is no local change log — the
head of `## Sync` in `frontend/doc/architecture.md` states it, and `D010`
swept every file this task edits. Keep "materialize" for the inbound
direction only. Here that is the conflict copy: turning the frozen payload
into rows is exactly the direction the word is right for.

Tests to write, named after behavior: the D1/D2 divergence scenario
end-to-end against the sync engine with a fake transport; chained offline
edits are not a conflict; a copy is a root with `forkedFrom`; each
merge-kind re-assembles; settings proceeds. Run `fvm flutter analyze`,
`fvm flutter test`, and the backend suite for the DTO change.
