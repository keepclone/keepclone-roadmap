# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

Fix the cursor race in SyncService.pull. Either read the account high-water
mark BEFORE the row query (a monotonic counter read first is always safe to
jump to) or take pg_advisory_xact_lock as push does - state which you chose
and why, in the code and in backend/doc/architecture.md. Add a
Testcontainers test that commits a push between a pull's two reads and
asserts the returned cursor never exceeds the highest seq actually
delivered; cover the empty-page case too, which has the same shape. Run
`./gradlew test`.
