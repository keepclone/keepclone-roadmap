# U023 result

## Commit

Committed on `fix/U023-is-a-placement-an-edit` in the agent2 checkout, on `53de9053` (the lead's brief gave permission), one commit, tip `3fc379f0` (review round 1 folded in with `--amend`):

```text
fix(notes): leave a note's edited time and undo alone when it is moved

A drag counted as an edit. Sorted by Last edited, the dragged note and
every twin the drop re-ranked came to the top and read "Edited just
now", and a note open in the editor gained an Undo step that moved its
card back. Keep leaves the edited time alone on a drag (ADR-0039 r22).

A move now commits the rank alone, outside undo, under a commit
message that marks it as a change of place; updated_at steps past such
changes to the newest edit, on every device, and a checkpoint's cut
never ends on one. Every commit keeps the caller's clock, since the
horizon cuts by timestamp. A MoveNote naming neither neighbour writes
nothing.

Closes U023
```

Steps the lead's brief took over: no `roady task start` / `roady task review`, no store commit; the lead commits the store.

## Summary

A move (`MoveNote`, and every twin it re-ranks) was written like any field: one undo step in an open note, and stamped now, so `updated_at` (the newest change's timestamp) moved. Now `Document::write_rank` commits what is pending, then the rank alone in one commit with the `OUTSIDE_UNDO` origin and the commit message `keepclone:placement`. `LoroDocument::updated_at` walks back from the frontier past changes carrying that message to the newest change that is not one. `horizon::cut_before` leaves a move at the cut's frontier out of the cut, so a checkpoint's root is an edit and a cut note reads the same edited time. `Placing::write_rank` calls the new write on the open session or the stored note. `Placing::move_between` returns before reading anything when neither neighbour is named. Pin, archive, colour, labels, trash and restore are written and stamped as before (r22, V7).

Where to look first: `keepclone-document/src/loro/document.rs` (`PLACEMENT`, `write_rank`, `newest_edit`, `steps_past`), `loro/horizon.rs` (`cut_before`, `placement_at_frontier`), `keepclone-core/src/account/notes.rs` (`Placing`).

## Acceptance Criteria

- **A drag and a twin re-rank leave every moved note's edited time; the Last edited order does not change; on this device and on one that pulls the move.** Core: `a_move_is_no_edit.rs` `a_drop_and_the_twins_it_re_ranks_keep_their_edited_times` (five notes edited a second apart; a drop between twins re-ranks both twins and the moved note, asserted; every `updated_at` and the Last edited view equal before and after), `a_device_that_pulls_a_move_keeps_the_edited_time`, `an_edit_made_elsewhere_before_a_move_is_the_edited_time_on_both` (the edit 10 s before the move; both devices read the edit). Document crate: `change_of_place.rs` `a_move_leaves_the_edited_time_where_the_last_edit_put_it`, `a_device_that_pulls_a_move_reads_the_edited_time_it_had`, `an_edit_made_elsewhere_while_the_note_moved_is_the_time_on_both`, `moves_on_two_devices_one_after_the_other_leave_the_edited_time`. With the move written as before (mutation, log) all the core ones fail.
- **An edit in the same second as a move, before or after, moves the edited time to that second.** `an_edit_in_the_same_second_after_a_move_is_the_edited_time`, `an_edit_in_the_same_second_before_a_move_keeps_its_time` (a later move then steps past only the move), `a_write_pending_when_the_note_is_moved_counts_as_an_edit` (a title write left pending is committed as its own change, not under the mark; fails with the first commit removed), `an_edit_on_a_later_day_after_a_move_is_the_edited_time` (the mark is not carried to the next commit).
- **Pin, archive, colour, labels, trash and restore still move the edited time.** `every_list_command_but_a_move_still_moves_the_edited_time`: seven commands through the facade, each one second later, each reads `updated_at` = that second. It passes on the base too: it guards that only the move changed.
- **A move of an open note adds no undo step; Undo after it takes the step before and leaves the card where it was dropped.** Core: `a_drop_of_an_open_note_adds_no_undo_step_and_an_undo_leaves_it_dropped` (buttons `(true, false)` before and after; Undo empties the typed body; the manual order keeps the drop), `a_twin_open_in_an_editor_is_re_ranked_with_no_undo_step`, `a_note_open_during_a_drop_keeps_its_place_once_closed_and_elsewhere` (the rank written into the open note is stored too: after `close_note` and a pass both devices hold the rank dropped to; fails with that record never written). Document: `a_move_of_an_open_note_adds_no_undo_step_and_an_undo_keeps_it`, `a_move_between_an_undo_and_its_redo_keeps_the_redo`. Both document tests fail with the move committed inside undo; both core tests fail with the move written as before.
- **A note cut at the horizon reads the same edited time, moves after its last edit included.** `a_note_moved_after_the_horizon_reads_its_last_edit_once_cut`, `a_note_moved_before_the_horizon_reads_its_last_edit_once_cut` (checkpoint), `a_note_compacted_after_a_move_reads_its_last_edit` (compaction), `moves_two_devices_made_before_the_horizon_are_both_left_out_of_the_cut`. With the cut rule off the last three fail (day 20 or 25 read in place of day 10). `a_delta_written_before_a_move_merges_into_a_cut_made_after_it` shows the cut stands further back, never nearer; `a_cut_with_no_move_in_it_still_refuses_a_delta_from_before_it` that the rule is the move's only. `a_cut_leaving_out_a_merged_move_leaves_out_the_edit_built_on_it` and `a_delta_from_before_a_merged_move_merges_into_the_cut` cover the closure checked again after a move is left out (two same-second moves Loro merged, another device's edit built on the first): without the re-check the checkpoint opens as `Err(MalformedBytes)`.
- **A `MoveNote` naming neither neighbour leaves the rank and writes nothing; whether a shell can send one.** `a_move_naming_neither_neighbour_writes_nothing_and_answers_done` (`Reply::Done`, `newest_change()` unchanged, every note's rank and edited time unchanged; fails without the early return), `a_move_naming_neither_neighbour_of_a_note_not_held_is_refused` (`NoSuchNote`, as on the base). **A shell can send one**: `mobile/lib/notes/list/drag/card_drag.dart` `moveAcross` names the nearest card of the section still in the view on each side; when every other card left the section during the drag (a redraw already in flight at the lift, a pin on another device say), both are `null`. `moveIn` alone never does: a section of one card makes no move.
- **Docs say the new rule; ADR-0039's `built_note` no longer names this.** `core/doc/architecture/document.md`: the model's `updated_at`, the merge trap (equal commit messages), `write_rank` under "Title, registers, sets", the trap on writes kept out of undo, the cut, a new trap "A change's timestamp is also where the horizon cuts", D8 (`# prep`). `application-api.md`: MoveNote naming neither neighbour, "A move is no edit", the twins paragraph, "A move is the other exception". `Note.updated_at` in `messages.rs` (and its generated Dart copy), `model.rs`, `Document::updated_at`. ADR-0039 `built_note` drops the clause (V8, no revision entry); its README row matched to `cairn adr list --table`.
- **The `cd core` gates are clean and regenerating the binding moves nothing.** See Tests.

## Changes

```yaml
keepclone-document:
  src/document.rs:       Document::write_rank; updated_at's doc
  src/loro/document.rs:  PLACEMENT, is_placement, write_rank, newest_edit (the walk), steps_past
  src/loro/horizon.rs:   cut_before leaves a move at the frontier out, closure checked again; placement_at_frontier
  src/session.rs:        Session::write_rank
  src/model.rs:          Note.updated_at doc
  tests/support/mod.rs, tests/hide_untick_paste_in_one_read.rs: the doubles forward write_rank
  tests/change_of_place.rs: new, 21 tests
keepclone-core:
  src/account/notes.rs:  Placing::write_rank through Session/Document::write_rank, record written only when it wrote; move_between returns on no neighbour; docs of move_note and apply_to_note
  src/application/messages.rs: doc comments of Command::MoveNote and Note.updated_at (V5, V6)
  tests/a_move_is_no_edit.rs: new, 10 tests
generated: mobile/packages/keepclone_core/lib/src/rust/third_party/keepclone_core/application/messages.dart (doc comments only; frb_generated.rs unchanged)
docs: core/doc/architecture/document.md, application-api.md; doc/adr/0039 built_note; doc/adr/README.md row 0039;
  mobile/doc/architecture/editor.md: one heading (the lead widened mobile/** for it)
```

## Tests

```yaml
cargo fmt --check:                                   clean (on 3fc379f0)
cargo clippy --all-targets -- -D warnings:           clean (on 3fc379f0)
cargo test --no-fail-fast:                           2195 passed, 0 failed, 64 ignored on 3fc379f0 (base 53de9053: 2164, 0, 64; +21 change_of_place, +10 a_move_is_no_edit)
a_move_is_no_edit (random note ids), 20 runs:        200 passed, 0 failed (on 3fc379f0)
# the rows below ran on 7dd31f8d; round 1 changed tests and docs only, no source and no messages.rs
cargo build -p keepclone-flutter:                    ok
cargo build --target wasm32-unknown-unknown -p keepclone-wasm:   ok
cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm -- -D warnings:  clean
wasm-pack test --node crates/keepclone-document --test text_changes:  11 passed
wasm-pack build playground --release --target web --out-dir www/pkg:  ok
node core/playground/driver/scenarios.mjs:           15 of 15 passed
flutter_rust_bridge_codegen generate:                messages.dart doc comments only (+10 -2), frb_generated.rs unchanged
  second run, md5sum of the 9 generated files before and after:  identical, 0 lines changed
cd mobile && fvm flutter analyze:                    No issues found
cairn adr check / cairn arch check:                  no findings (also on 3fc379f0)
live suites (own stack keepclone-u023 on :8323, maintenance cron */2 s, removed with down -v):
  live_account 6/6, live_attachments 4/4, live_session 2/2, live_sync 5/5,
  live_convergence 19/20: a_label_deleted_for_good_leaves_no_copy_of_its_name
  fails (Completed != Unreachable at live_convergence.rs:494), red on main already (T123), not fixed here.
  live_session and live_sync ran in a second call: cargo stopped after live_convergence's failure.
```

Mutation runs for every new claim are in `40-log.md`. Not run: the toolbox's three `awk` lines over the sync crate (no sync source changed), the release cost measurements (the walk reads one change when the frontier is an edit, as after every keystroke), and no device run (no shell code changed).

## Documentation

Updated as listed under the criteria. `mobile/doc/architecture/editor.md`'s heading now reads "The more sheet says when the note was last edited, or trashed" (it said "last moved", against the rule; the body was right). `document.md` "The cut, found" says a note only ever moved since its last edit keeps every move since then, bounded by the number of moves, not by time. Left alone: the Dart test group named after the old heading (`note_editor_screen_test.dart:1701`, outside the widened boundary), ADR-0015 (already says a rank write leaves the edited time alone) and ADR-0040 (Boundaries), the sort code in `views.rs`, `map_record.rs`'s own `updated_at` (a map record's, not a note's), the `operations_since` spelling (it spells no commit message, so the T112 move baselines pass unchanged: T11).

**For the maintainer to read at the accept**: ADR-0039 `built_note` now reads "Not built: the browser's shell (F099)." and `built` stays `partial` (V8). D8 in `document.md` is marked `# prep`.

## Follow-up

- None filed. `Account::write_note_field` is `pub` and still takes a `FieldWrite::Rank`, written as an edit; no facade command sends one, and the core tests use it to make twins. Noticed: `doc/adr/README.md` row 0038 lacks the F156 sentence `cairn adr list --table` prints (from before this task, not touched).
