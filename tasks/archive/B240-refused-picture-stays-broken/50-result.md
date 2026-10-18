# B240 result

## Commit

On branch `fix/B240-refused-picture-stays-broken` in the worked
repository, one commit on 894df817, tip b7fe18d6, committed (and amended
after review round 1) by the executor under the lead's permission:

```text
fix(editor): keep a picture the phone could not store off every device

When the store refused a picture's attach (a full disk, say), the open
note kept the entry, and the next write of the note (an edit, or a
pass's refresh, within seconds) stored it without the picture's bytes:
a broken tile on every device, after the editor said the picture did
not go on. A refused removal was stored the same way, with no delete
of the bytes queued.

The session now takes the store's write with a picture's change and,
when it fails, puts its document back to the version before the
change. Every other refused write keeps the session ahead of its row.

Closes B240
```

## Summary

- `Session::add_attachment_storing` / `remove_attachment_storing`
  (document crate) make the picture's change, hand the document to the
  caller's store write, and on a refusal put the document back
  (`Document::put_back_to`). The account's `attach_picture` and
  `remove_attachment` use them; their success path is the same write in
  the same transaction.
- `Document::put_back_to` is new on the trait. `LoroDocument` rebuilds
  through `for_editing`'s path stopped at the earlier version: state at
  a compacted note's root, updates up to the version, undo stack after
  the imports, stamp, counter and watch carried over.
- Where to look: `loro/document.rs` (`rebuilt_until`,
  `updates_between`, `holds_whole`, `put_back_to`), `session.rs`
  (`change_storing`).

## Acceptance Criteria

Each core test below fails on the base 894df817 (run there with the new
test file and the old code; output kept in the executor's scratch file
`B240-base-core.txt`) and passes on the branch.

1. **After a refused attach, the open note does not show the picture,
   and no later write stores its entry.**
   `refused_picture_write.rs`
   `a_picture_the_store_refused_is_on_no_device_after_later_writes`:
   the attach refused by a fault on the `blobs` insert, then a pass's
   refresh, an edit, an undo, a redo, a pass, the close, and passes on
   both devices. The second device's note has no entry; neither has
   this device's stored note; the open note showed none. On base:
   `assertion failed: another device has it`, the entry on the second
   device. Document level: `session.rs`
   `a_picture_attach_the_store_refused_leaves_the_note_as_it_was`
   (no entry, version equal to before).
2. **After a refused remove, the picture stays, and a later remove the
   store takes queues the delete.**
   `a_picture_the_store_refused_to_take_off_stays_on_every_device`
   (fault on the `blob_deletes` insert, same later writes): the entry is
   on both devices and on the open note. On base: `taken off there`.
   `a_removal_the_store_takes_after_a_refused_one_queues_the_delete`:
   the fault dropped, a second remove answers `changed` and the device
   owes the delete (`blob_deletes` row read beside the account). On base:
   `the second removal wrote nothing`.
3. **Edits after either refusal reach the other devices as made.** Both
   tests in 1 and 2 type "sea" after the refusal and assert the second
   device's note equals this device's (`there == here`) with the body
   `sea`. Document level:
   `typing_after_a_refused_picture_change_reaches_another_device_as_typed`
   (a refused attach and a refused remove, typing after each, a device
   that never saw the dropped changes reads the same note).
4. **An attach and a remove the store takes behave as today, the undo
   stack included.** New: `session.rs`
   `typing_before_a_stored_picture_attach_is_still_the_next_undo`,
   `typing_before_a_stored_picture_removal_is_still_the_next_undo`,
   `the_store_is_handed_the_note_with_the_picture_on_or_off`,
   `a_refused_attach_of_a_picture_the_note_holds_keeps_the_undo_stack`.
   Existing tests that now run through the storing path and pass
   unchanged: `application_editor.rs`
   `the_first_undo_after_a_picture_delete_takes_the_typing`,
   `a_picture_attached_and_deleted_comes_back_with_no_undo_or_redo`,
   `a_picture_delete_leaves_the_redo_it_found`,
   `a_picture_attached_through_the_vocabulary_reaches_the_other_device`;
   every test in `attachments.rs` and `application_transfer.rs`.
5. **The docs.** `application-api.md`, "A refused write leaves the open
   note ahead of its row": the attach/remove entry, the undo stack
   entry and the picture paragraph now say a refused picture write that
   changed the note puts the session back, and one that wrote nothing
   keeps the stacks; the lock paragraph says why locking on a refused
   picture loses nothing (no part of it is left on the session
   unstored). The rest of the trap is unchanged and true of every other
   write; `KeepCopyContent` stays a named defect (`B241`).
   `mobile/doc/architecture/editor.md`, the lock section, read: it
   describes `edit_note`'s case and locks on any refused act not cured
   by a read; both still true, and its picture line ("the pick says what
   did not go on, per picture") is now true of the core too. Nothing
   under `mobile/` changed.

Claims from the plan's checklist not covered above:

- **A put-back over a compacted checklist with marks takes edits, undo
  and redo without aborting:** `reopened_for_editing.rs`
  `a_compacted_checklist_put_back_takes_edits_undo_and_redo`. With the
  undo manager left over the blank document it aborts the process at
  loro-internal `oplog.rs:806` (mutation in `40-log.md`).
- **The rebuild reports no text change:**
  `a_watched_note_put_back_reports_only_what_follows`. With the watch
  left on during the rebuild it reports `[Delete(4), Retain(5),
  Delete(10)]`.
- **The put-back carries the stamp and the recorded text changes
  over:** `a_put_back_note_keeps_its_untaken_text_changes_and_its_stamp`
  leaves a text change untaken before the put-back and takes it after,
  then checks the next commit's stamp. With `handed_to` skipped
  (`rebuilt` in place of `self.handed_to(rebuilt)`) it fails, `left: 1,
  right: 2`: the change recorded before the put-back is lost. The token
  counter is carried by the same call and has no test of its own: a
  tag also carries the Lamport time, so a reset counter shows in no
  read.
- Also: `a_put_back_note_reads_and_stands_as_it_did_at_that_version`,
  `a_put_back_to_a_version_the_note_does_not_hold_is_refused` (fails
  with the version check skipped).

## Changes

```yaml
core/crates/keepclone-document/src/document.rs:
  Document::put_back_to, with what it expects, returns and refuses
core/crates/keepclone-document/src/loro/document.rs:
  for_editing's rebuild as rebuilt_until(until), shared; updates_between
  (a range export short of the latest version); holds_whole; put_back_to
core/crates/keepclone-document/src/session.rs:
  add_attachment_storing, remove_attachment_storing, change_storing
core/crates/keepclone-core/src/account/attachments.rs:
  attach_picture and remove_attachment use them; doc comments
core/crates/keepclone-document/tests/support/mod.rs,
core/crates/keepclone-document/tests/hide_untick_paste_in_one_read.rs:
  the three test doubles forward put_back_to
core/crates/keepclone-document/tests/session.rs: ten tests
core/crates/keepclone-document/tests/reopened_for_editing.rs: five tests
core/crates/keepclone-core/tests/refused_picture_write.rs: three tests
core/doc/architecture/application-api.md: the trap, as in criterion 5
core/doc/architecture/document.md:
  new heading and trap block "A put-back reuses the ids of the changes
  it drops"; one sentence in "A write the session makes on its own has
  to be kept out of undo" for the empty stacks after a refusal
```

## Tests

```yaml
cd core && cargo fmt --check:                      clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test --no-fail-fast:
  2105 passed, 0 failed, 64 ignored, over 117 test binaries
cairn arch check:                                  no findings
the three new core tests, 20 runs (random peers and addresses):
  20 of 20 "3 passed; 0 failed"
the same three on the base code:                   3 of 3 fail (above)
```

No live test or device check: the plan names none, and nothing
under `mobile/` or on the wire changed.

## Documentation

- Updated: the two `core/doc/architecture` pages above, the doc
  comments of the two account methods, the two new session methods and
  the trait method.
- Read and left alone: `mobile/doc/architecture/editor.md` (boundary;
  still true). The other comments citing "A refused write leaves the
  open note ahead of its row" (`account.rs`, `application.rs`,
  `application/editor.rs`, `notes.rs`) say a refused write *may* leave a
  change on the session, which stays true.

## Follow-up

- None filed. `B241` (a refused `KeepCopyContent`) is already in the
  backlog.

## Steps the lead's brief took over

- `roady task start` and `roady task review`: not run; the lead sets the
  status and commits the store.
- The commit in the worked repository: made by the executor on the task
  branch, with the lead's permission.
