# Log — B186

- 2026-10-13 prepared from main cac8f57f under a lead, no signal. The lead reads row 4 (settings changes this phone had not yet sent are dropped when the record is set aside) as a default open to veto: they are changes against bytes that cannot be read, the same as the fork reset for a note, and settings hold no note content. The sibling flaw in the labels and device-names records is filed as B233 (no milestone, proposing v2.1 beside this task).

## Execution

- 2026-10-13 executed under a lead from cec38c62, on branch `fix/B186-damaged-settings-stop-sync`. The lead took over the status changes, `roady task review` and the store commit; the commit in the worked repository is made with the maintainer's permission the lead passed on.
- The plan's base: cac8f57f is T096 itself and B170 (fee46e69) is below it, so the plan was already written over `RecordStep::Continue`, the sealing pieces, `call_lost` and `AccountError::CallLost`. Between cac8f57f and cec38c62 only `core/doc/architecture/sync.md` changed in `core/` (4a0acbfe, the server's nightly clean-up). Every line reference in the plan's Analysis still points at the reader it names.
- Assumptions, checked against cec38c62:
  - The readers: held, with one the table misses. `account/copies.rs` `labels_of` reads the settings through `CheckedWrite::map` as `labels_in` does, so the fallback goes into `CheckedWrite::map` for the settings id and both get it. `settings_id` is read in exactly the six sync files named; the facade reaches the record only through `read_map` and `CheckedWrite::map`. The seal (`seal.rs`) decodes a settings record that owes an edit or a cut; the set-aside clears `due_at`, and a cut is only sealed after the fetch has replaced the record.
  - No test spoils the settings row: held (`grep "SET document"`: storage-level rows and two notes).
  - `records:fetch` answers every row it holds of each record in one answer: held (the backend's `fetchRecords` and the fake's `fetch`, neither paged).
  - `refetch_due` on a live non-note record: held. Its readers are `records_to_refetch`, `forget_refused_deletes` (tombstoned only), `mark_fetched`, `delete_here` and `rows_missing_history`; none assumes a note.
  - `store::forget_rows_of` drops outbox, quarantine and waiting rows and nothing else: held.
  - `mark_fetched` clears `refetch_due` for every owed record still held: held; a record the fetch forgot is skipped, which is what the replacement wants.
