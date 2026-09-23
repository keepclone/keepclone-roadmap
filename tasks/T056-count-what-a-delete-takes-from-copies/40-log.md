# Log — T056

## 2026-09-23

- Maintainer's decision, relayed by the lead: option B. A copy is an
  independent note holding its whole past; a delete forever takes
  nothing from its copies; no warning; F061's warning is not carried
  into mobile/; T067 is cancelled. The plan's defaults under "Open to
  veto" stand as written.
- Baseline on fcec621, before the first edit: `cargo fmt --check`,
  clippy clean, `cargo test` 989 passed, 0 failed, 39 ignored.
- Line references drifted against fcec621, the plan still holds:
  `engine.rs` `delete_record` is at 585 (plan: 580);
  `mobile/doc/architecture/notes-list.md`'s sentence is at 626-627
  (plan: 591-592); `fork.rs` `keep_as_copy` is 79-117 with its doc
  comment from 74 (plan: 77-121). `apply.rs:85-98`,
  `confirm_delete_forever.dart:7-9` and `tests/notes.rs:246` hold.
- The plan's done gate names agent2's target dir; the lead assigned
  the shared keepclone target instead, used with sources touched first.
- The plan's Boundaries mention "the tombstone that drops an owed edit
  (finding below)", but no finding follows in 30-plan.md. Not fixed,
  not chased.
- Test 2's purge has to come from a device that has not pulled the
  copy. `queue_deletes_of_note` skips an address another note on the
  same device names, so a purge on the laptop (holding both notes)
  sends no delete of a shared address even under the mutation, and the
  test could not fail. The phone deletes before its next pass, which is
  also the realistic race; a fresh device then shows the picture is on
  the account. The fixture `Stale` in `tests/attachments.rs` gained
  `account` and `phone`; one existing destructuring gained `..`.
- Mutations, each reverted:
  - `apply.rs` tombstone branch also forgets every note whose
    `forked_from` names the record: test 1 fails ("no note <copy id>"
    on the laptop).
  - `reseal_shared_pictures` returns `Ok(())` first: test 2 fails (the
    copy's picture is gone from the fresh device), with four existing
    reseal tests.
- Scope beyond the plan's file list, at the lead's word ("the mobile
  comment that still speaks of shared history is fixed"):
  `mobile/lib/sync/copy_review_screen.dart` and
  `mobile/doc/architecture/sync.md` said trashing the note would throw
  away "the shared history"; they now say the edits since the fork and
  the note's history. Comment and prose only.
- ADR-0040's `revised:` is left as it was: its Relations sentence is
  extended with what ADR-0027's revision argues, and the decision and
  its reasoning in ADR-0040 do not change.
- Status set to in-progress by hand; `roady task review` not run (the
  lead's instruction: no roady write), so the lead moves it.
