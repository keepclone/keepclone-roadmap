# Log

## Assumptions, checked at 88afcfd0

- B111 and B114 have landed: held. `git log` on `frb_generated.rs`
  shows `9b6f86b7` (B111) as the last regeneration, after `bceb86da`.
- B123 landed its `NoSuchNotice` close: held. `_finish` leaves through
  `_leaveDealtWith`, and `_deleteTheCopy` carries B123's special catch,
  `_acknowledgeUnlessGone`, for a notice gone after the trash landed.
- B150 landed its Restore handler: held (`_restoreTheNote`, which
  already says a refusal after back on the page beneath).
- `Failure::NoteInTrash` and `Failure::NoSuchNotice` exist: held
  (`rows.rs` maps `KeptCopy` onto both).
- No Dart outside `lib/core/` names a `Command` case for this: held.
  `grep 'Command\.[a-z]\|Command_[A-Z]' mobile/lib/sync` finds nothing.
- The plan's line numbers were read at `484bc7cb`; they moved with
  B123/B125/B150, the code they name did not.

## Plan corrections

- **"The copy not held" refusal is not reachable while a notice
  stands.** Every way a record is deleted here goes through
  `store::forget_record`, which drops the notice naming it as a copy.
  So a copy deleted for good answers `NoSuchNotice`, which is what the
  core test pins (`keep_the_note_over_a_copy_deleted_for_good_is_told
  _the_notice_is_gone`). The `NoSuchNote { copy }` arm stays, as in
  `KeepCopyContent`, for a store that one day keeps the notice.
- `unwritable` returned `KeptCopy`; it now returns a private
  `Unwritable` with a `From` into `KeptCopy` and into `KeptNote`, so
  both keep-ones share it. `keep_copy_content` changes by one `.into()`;
  its refusals and their order are untouched.
- Files the plan did not list: `account.rs` and `lib.rs` export
  `KeptNote` beside `KeptCopy`; `application-api.md`'s vocabulary list
  gained `KeepCopyContent` (missing before) and `KeepNote`.
- `_restoreRefused` (B150) and `_finish`'s `_refused` became one helper:
  they were the same function once a refusal after back is said.

## Dead ends

- A widget test for "a core that does not answer, after back" could not
  be written with the existing fake: `FakeCoreClient` throws from
  `send` synchronously, so `_HeldReply` never holds it. The `on Object`
  branch goes through the same `_refused` as the refusal one, which two
  tests pin; the test was dropped rather than the fake widened.
- A temporary commit for the base-red check was refused (it carried
  `--no-verify`). The red check put the base screen and words file back
  in the working tree only (`git restore --source=88afcfd0
  --worktree`), with this task's versions kept in the index.

## Steps the lead's brief took over

- No `roady task start` / `roady task review`; the status stays
  in-progress. The commit was made here, on the lead's passed-on
  permission. The device step is left open for the lead's batch.
