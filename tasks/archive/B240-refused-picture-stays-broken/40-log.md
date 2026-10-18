- 2026-10-18 lead: prepared under a lead; ready, no signal. Row 4 (a refused KeepCopyContent) is filed by the preparer, milestone none. Waits for a core slot; T109 (in review) edits loro/document.rs too.

## Execution (executor under the lead, branch fix/B240-refused-picture-stays-broken from 894df817)

The lead's brief took over the status changes, `roady task review` and
the store commit; the executor commits on the task branch.

Assumptions and references re-checked against 894df817 (main after B237
and B239), before the first edit:

- Callers of `Session::add_attachment` / `remove_attachment`: held.
  `account/attachments.rs` 200 and 227, `account/copies.rs` 358
  (`give_up_pictures`), nothing else outside tests.
- `Document` implemented by `LoroDocument` and `Recording` only:
  **broken**. `tests/hide_untick_paste_in_one_read.rs` has two more
  fakes, `Tracing` (175) and `Counting` (267). Each needs the new
  method; they delegate.
- One `Storage::transaction` each: held. `engine.rs` 979-1002 and
  1012-1046, `keepclone-storage/src/lib.rs` 150-165, unchanged by B239.
  The kept copy (`engine.rs` 245-254, `merge_edit` 1520-1572): a fault
  in `store_sealed` happens before `merge_edit` and leaves the slot as
  it was (it describes the row, at the version before the picture); a
  fault after `save_record` leaves the slot keyed to rolled-back bytes,
  which `take` and `describing` never match.
- A picture change moves no text, and the view log counts only on
  success: held. `application/editor.rs` 345-348 and 354-376.
- `tests/session.rs` `refuse_writes_of` at 1654: held, but it refuses
  every update of the note's row. `two_devices::storage_fault`
  (`refuse_writes`) refuses one table's inserts instead: a fault on
  `blobs` refuses the attach alone, one on `blob_deletes` the remove
  alone, and later writes of the note still land. The tests use that.
- `D045`'s trap at `application-api.md` 1251-1343: held.
- Plan line references: `attachments.rs` 177-208 / 216-234,
  `session.rs` 490-503 / 516-529, `notes.rs` 465-487 / 626-650 /
  664-670 held. `for_editing` is at 176-202 and `handed_to` at 235-249
  (plan: 175-201, 234-248). B237 changed `loro/body.rs` only; nothing the
  plan names moved.

Reproduced first (checklist step 2), on the unfixed tree:
`tests/refused_picture_write.rs`, all three fail. The attach test fails
with the picture's entry on the second device ("another device has
it"), the remove test with the entry gone there ("taken off there").

What the plan did not settle, and how it went:

- **The session's shape.** `Session::add_attachment` and
  `remove_attachment` stay as they are, because `give_up_pictures` in
  `copies.rs` calls `remove_attachment` and the boundaries keep
  `copies.rs` unedited. Two new methods take the store's write as a
  closure: `add_attachment_storing` and `remove_attachment_storing`,
  generic over the closure's error (`E: From<DocumentError>`), so the
  account passes `AccountError` through unchanged.
- **The put-back runs only when the change wrote something**
  (`edit.changed`). A refused attach of a reference the note already
  holds keeps the undo stack.
- **A put-back that fails** answers its own error, and the session
  keeps the change, as on any other refused write. It is the rebuild of
  the session's own changes, so no test reaches it.
- **The rebuild.** `for_editing`'s body became `rebuilt_until(until)`,
  shared by both. Up to the latest version it exports as before
  (`ExportMode::updates(since)`); short of it, it exports a range
  (`ExportMode::updates_in_range`, the spans from `since` to `until`).
  Loro 1.16 slices a change at the range's end
  (`change_store.rs` `export_blocks_in_range`), which matters because
  Loro merges a peer's changes inside one second into one change, so the
  picture's change can share a change with the commit before it.
- **A refused put-back leaves the document usable.** The version check
  runs before anything moves. A rebuild that fails after the checkout to
  the shallow root checks the document out to its latest version again
  and puts the watch back.
- **The waiting import (plan risk).** Not reachable from a session: a
  session imports only deltas from the stored row against its own
  version, which carry what they build on. Written into the new trap.
- The undo stack empty after a refusal (veto row 2) is in the
  application-api trap's undo entry and in `document.md`, "A write the
  session makes on its own has to be kept out of undo".

Mutations run, each restored after (output in the executor's scratch
files):

- no undo manager installed after the rebuild's imports:
  `a_compacted_checklist_put_back_takes_edits_undo_and_redo` aborts the
  process at loro-internal `oplog.rs:806` (SIGABRT). Run filtered to that
  test, since the existing `for_editing` test aborts first.
- the watch left on during the rebuild:
  `a_watched_note_put_back_reports_only_what_follows` fails, reporting
  `[Delete(4), Retain(5), Delete(10)]`.
- the version check skipped:
  `a_put_back_to_a_version_the_note_does_not_hold_is_refused` fails,
  `["other", "other", "malformed"]`.
- no put-back in `change_storing`: five session tests fail.
- 2026-10-19 lead: review round 1, exit back, 5 findings (two untrue sentences in application-api.md's D045 trap at :1356-1357 and :1322-1323; a stale comment at loro/document.rs:252-254; put_back_to's handed_to carry-over untested, the reviewer's mutation M4 survives; an 82-character line at document.md:1638); no RFC; the reviewer ran every probe.

## Review round 1 (answer)

Folded into the one commit with `--amend`; new tip b7fe18d6 (was
6094a0af). Gate after: fmt and clippy clean, `cargo test
--no-fail-fast` 2105 passed, 0 failed, 64 ignored; `cairn arch check`
no findings; `refused_picture_write.rs` 20 of 20 runs pass.

1. Lock reason (`application-api.md`, the lock paragraph): the false
   claim is gone. It now says the lock loses nothing, because after the
   put-back no part of the picture's change is on the session
   unstored; and that a fault refusing only the picture's write may let
   the next keystroke through, so the lock is stricter than needed,
   never wrong.
2. Stacks (`application-api.md`, the undo entry): now conditional. A
   refused attach or remove that changed the note empties both stacks;
   one that wrote nothing puts nothing back and keeps them. The same
   sentence in `document.md` ("A write the session makes on its own has
   to be kept out of undo") had the same flaw and is fixed the same
   way.
3. `state_at_shallow_root`'s comment names both callers: `for_editing`
   throws the document away; `put_back_to` replaces it, or checks it
   out to latest when the rebuild fails.
4. New test `reopened_for_editing.rs`
   `a_put_back_note_keeps_its_untaken_text_changes_and_its_stamp`.
   Under the reviewer's mutation (`rebuilt` in place of
   `self.handed_to(rebuilt)`) it fails, `left: 1, right: 2`; restored,
   it passes. The stamp assertion uses a stamp newer than every change
   held, so a lost stamp would read the older time. The token counter
   has no test: no read shows it.
5. `document.md:1638` wrapped, with the rest of that paragraph rewrapped
   to 80 characters.
- 2026-10-19 lead: re-check round 2 at b7fe18d6, exit accept, 0 findings; one nit (a short rewrapped line at application-api.md:1363). Noticed by the reviewer, not this task's: keepclone-sync's a_refused_connection_is_one_never_made got a 201 once when another process answered on the freed port; it passed on rerun. Accepted by the lead.
