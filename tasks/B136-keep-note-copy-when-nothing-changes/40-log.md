- 2026-10-09 lead: readied after reading the veto table, Boundaries and Definition of done. V1 to V6 are the lead's defaults, not reviewed; V2 folds in the read-only and pulled-note cases the preparer found at the same line. Core only; rebases onto T115 (engine.rs) and B183 (account/notes.rs, application_sync.rs).
- 2026-10-09 lead's decisions, logged by the executor: V1 to V6 stand as written, V2 included; V4 rewrites the one existing test and no other existing test is edited; no message, binding, wire, schema, migration, ADR or Dart change. The lead took over `roady task start`/`review` and the commit; the branch was cut from main's hash 31194dff (B147's merge), not from `main` by name.

## Execution, 2026-10-09

Assumptions in the plan's Definition of done, at 31194dff:

- held: `merge_edit` is the one place a merge decides on the copy; its callers are `checked.rs` `Writing::records`, `write_note_with_blob` and `write_note_removing_blob` (`Kept::editing`) and `account_records.rs` twice (`Kept::none()`). Line numbers moved: `merge_edit` is at engine.rs:1210 (was 1197), its `!applied` return at 1250, `held_as` at 356, the V4 test at 1490.
- held: `Kept::keep` returns at once when `open` is false; `Kept::take` returns `None` then without touching the slot.
- held: `LoroDocument::import` only commits what is pending (nothing, on a fresh decode or the copy) and imports; `applied: false` changes neither version nor state.
- held: `LoroDocument::for_editing` (document.rs:175) says its root, value and version are the row's; `RecordDocument::for_editing` is in keepclone-sync `records.rs`, not the document crate.
- held: `hold_session` calls `engine.open` only; `create_note` writes before it.
- held: `rows_a_tick_decodes` in application_sync.rs is a pass, a transfer and a keystroke.
- held: `_openColours` sends `setColour` for any colour chosen, the ticked one included; `SetColour` reaches `apply_to_note` through `write_meta` and `set_note_meta`.
- T115, B183 and B147 touched none of `merge_edit`, `Kept`, `KeptDocuments` or `nothing_reached`; T115's toolbox greps still print nothing.

Decisions inside the plan:

- V4: the old test is rewritten as the open-note claim and its closed-note half is a second test beside it, so each name says one claim.
- The fix is a `Kept::keep_unchanged` method called from the `!applied` branch, not inline code: the branch stays one line, and the V3 refusal (`held_as(..).ok()`) has its reason in a doc comment.
- AC2a's measured tick is the one after `an_open_note_on_the_account`'s own pass, which is the first tick after the open; no extra tick was needed.
- `rows_a_tick_decodes` now calls a new `rows_a_quiet_tick_decodes` (the same pass and transfer, no keystroke). A helper, not a test; its test's count is unchanged.
- AC4 sets the note's colour before it is pushed, so the later write of that colour changes nothing; a colour cleared that was never set was not relied on.
- Test names shortened to keep `fn ... {` within 80 columns after rustfmt.

Red at the base (tests written first, before the change): V4's open-note test (0 forms built, 1 wanted); AC1 3 decodes, AC2a 10, AC2b 9 (each 0 wanted). AC3 and AC4 green at the base, as the plan said.

Mutations, each restored after:

- `kept_note_is_current` answering yes without the version compare: AC4's test and B117's `a_pull_a_failed_refresh_missed_reaches_the_session_after_a_keystroke` red (B136-mutation-version.txt).
- The `!applied` branch moved above the pending refusal: AC3's test and B050's `a_local_edit_that_would_wait_on_history_the_row_lacks_is_refused` red, both answering `Ok(())` (B136-mutation-order.txt).
- The refused document kept before the refusal returns: only AC3's test red, 2 decodes where 3 were wanted (B136-mutation-keep-refused.txt).

Full run: T088's `a_tick_costs_the_same_late_in_a_session` red under load (5.29 -> 26.60 ms), green alone (5.04 -> 5.16 ms); everything else green, 1586 passed and 55 ignored. Committed on the task branch as c838369c (AC4's test) and 2f72f657 (the fix, `Closes B136`); tip 2f72f6572df1ed3b8c05bba32de7cdca8135f79c.
