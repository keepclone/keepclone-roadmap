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

## 2026-09-23 — review

- Branch `review/T056`: baa4cde rebased onto b35575d with no conflict.
  B079's hunks in `mobile/lib/sync/copy_review_screen.dart` (the class
  comment's trash paragraph, `_Review`, the re-read on remote changes)
  and `mobile/doc/architecture/sync.md` (the read table, the redraw
  paragraph) sit below T056's one sentence about trashing the note in
  each; both hold. B075 touches no T056 file.
- Re-derived: `keep_as_copy` builds the copy with `from_local` over the
  device's whole document, under a fresh random id, due now with no
  exported version, so its first push is a checkpoint of its own record;
  `reseal_shared_pictures` gives every picture the copy shows that the
  reset note also shows a fresh address (one with no bytes or no key
  here is left off the copy and stays on the note). `forked_from` is
  written in `fork.rs` and read only by tests; `delete_record` and the
  tombstone branch of `apply_pulled` forget one record and queue deletes
  through `queue_deletes_of_note`, which reads addresses, never
  `forked_from`. The server cannot read it.
- Mutations, each run by the reviewer and restored:
  - `apply.rs` tombstone branch also forgets every note whose
    `forked_from` names the record: test 1 fails (no note on the
    laptop), and test 2 fails with it.
  - `reseal_shared_pictures` returns `Ok(())` first: test 2 fails at
    "the copy's picture is gone from a device", with the four existing
    reseal tests.
- Test 2's setup: with the phone pulling before it deletes, the
  mutation fails only the precondition "the delete went out". A device
  holding both notes sends no delete of an address another of its notes
  names, so it cannot lose the copy's picture under any code; the purge
  from a device without the copy is the one setup a shared address can
  break. The test pins the rule, and a second setup adds no
  discrimination. Tightened instead: the test asserts the phone does
  not hold the copy when it deletes, so a fixture change that lets it
  pull first fails loudly instead of leaving a test that cannot fail;
  its doc comment says why.
- Wording, to plain sentences: ADR-0027's 2026-09-23 revision rewritten
  (what a copy is, why r4's two reasons no longer hold, what a delete
  forever takes, what a history view reads); ADR-0040's Relations
  sentence; the core trap (dropped "nothing but the tests reads", which
  a shell showing the mark would make false; the picture sentence
  narrowed to pictures the copy shows); `sync-loop.md` "history and
  all" to "history included", "asks nothing" to "says nothing". The
  mobile pages and the two Dart comments were already plain.
- r4's removal leaves r1, r2, r3, r5. r5 keeps its id, which the
  2026-08-21 and 2026-09-16 revisions and the CRDT assessment note
  cite, as ADR-0040 kept its ids after removing r8. Nothing cites r4.
- `30-plan.md` Boundaries now name `B088` for the owed-edit tombstone.
- Gates on the squashed commit: `cargo fmt --check` clean, clippy
  clean, `cargo test` 999 passed, 0 failed, 39 ignored; `fvm dart
  format .` 0 changed, `flutter analyze` no issues, `flutter test` 1179
  passed; `cairn adr check` no findings; `cairn arch check` the 10 known
  "unused" notices on core slice meta.yml files.
- Squashed to one commit on b35575d, the executor's message unchanged.
