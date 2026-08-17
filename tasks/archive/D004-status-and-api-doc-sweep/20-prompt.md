# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

Sweep the status and API docs against the code as it stands at the end of
v1: doc/prototype.md's checklist (applying pulled changes is closed;
checkboxes are not built until F008; the scope and business-model sections
predate shipped e2ee), frontend/README.md's layer-first tree that no longer
exists, and backend/README.md's endpoint table (missing POST
/sync/records:fetch, DELETE /sync/records/{recordId}, POST
/sync/snapshots:purge; and listing the key endpoints at /account/keys, which
T009 moved to /auth/keys). Verify each claim against the code before writing
it.

SyncMaintenance and the 90-day threshold are no longer part of this: the
pass is described in backend/doc/architecture.md and the value is recorded
in ADR-0003 under "Also decided".
