# B113 result

## Commit

```text
fix(notes): make every undo press take something back

An undo step whose every write was taken over since (a label purged
after it, a register another device cleared) still counted as done in
Loro: the press answered changed, showed nothing, and a second press
was needed for the edit below. One press in the session now steps on
until the note reads differently, the CRDT takes no step, or the
stack is empty, and answers whether the note changed. The account
hands it the purged ids to keep off after every step.

Closes B113
```

Committed on `fix/B113-every-undo-press-takes-something-back`, tip
`b8f1968a`, rebased onto main's `5f247661` with no conflict (the lead
passed on the maintainer's permission). Steps the lead's brief took
over: the status changes, `roady task review`, and the commit.

## Summary

`Session::undo`/`redo` are now one press each: a loop that runs a
step, keeps ticked items whole, strips the ids the caller keeps off,
and stops at the first step after which the note (as `Session::note()`
reads it, `updated_at` left out, D1) differs from before the press.
`undo_keeping_off`/`redo_keeping_off` take those ids; the plain
methods pass none, so the playground and every document test compile
unchanged and get the loop too (D2). `Account::edit_note` reads every
id ending at a purge before the press (D3) and calls the variants; the
post-step strip, `strip_purged_labels`, is gone. A skipped step's
write stays in the document and syncs in the same write (D4). A spent
step at a stack's bottom costs one press that answers unchanged (D5).
No message change (D6), no ADR change (D7).

Where to look: `session.rs` `press`/`drawn`, `notes.rs`
`run_on_session`.

## Acceptance Criteria

- **Type, attach, delete the picture, one Undo takes the typing**:
  `the_first_undo_after_a_picture_delete_takes_the_typing`
  (`tests/application_editor.rs`) passes in the full run.
- **A step that only restored a since-purged label is skipped, the
  step below taken by the same press, which answers changed**:
  `one_undo_skips_a_step_a_purge_spent_and_takes_the_edit_below_it`
  (title "milk", no id, `changed: true`, `can_undo: false`; the clock
  moved before the press). Red on the base: title stayed "oat milk".
  Session level: `an_undo_keeping_ids_off_skips_the_step_that_only_put_them_back`.
- **A step spent by another write is skipped the same way**:
  `an_undo_skips_a_step_another_device_spent_and_takes_the_step_below`
  (pin set on the phone, cleared on the laptop) and
  `an_undo_skips_a_step_the_sessions_own_strip_spent`. Both red on the
  base: the title stayed "shop".
- **A spent step with nothing below answers unchanged; `can_undo` then
  false; same for Redo**:
  `undoing_a_removal_after_a_purge_puts_no_id_back_and_answers_unchanged`,
  `redoing_an_add_after_a_purge_puts_no_id_back_and_answers_unchanged`
  (both red on the base with `changed: true`);
  `a_spent_step_with_nothing_below_answers_unchanged_though_it_wrote`
  (red on the base) asserts the edited time did move, so a comparison
  keeping `updated_at` fails it; `a_redo_keeping_ids_off_that_only_put_them_back_answers_unchanged`.
- **No Redo answers changed without changing the note; no purged label
  back through Redo**:
  `every_redo_after_a_skipped_step_that_answers_changed_changes_the_note`
  presses Redo until it greys: `[(true, "oat milk", {}), (false, "oat
  milk", {})]`. Red on the base: `[(true, "oat milk", {})]`, a Redo
  answering changed with the title the same.
- **A press over a visible step takes that step only**:
  `a_press_over_a_step_that_shows_takes_that_step_and_no_more` (green
  on the base too; it guards the loop, not the bug).
- **Docs say what is true**: `edit_note`'s doc comment, the
  `Session::undo`/`redo` doc comments, `document.md` (new trap "Loro's
  undo answers done for a step that changes nothing" binding
  `session.rs`, `loro/document.rs`, `account/notes.rs`; the picture
  paragraph's last sentence; the strip paragraph), `application-api.md`
  (the purge paragraph). `grep -rn "shows nothing\|answers changed"`
  over `core/doc` and `core/crates` finds only the two new, true uses
  in `document.md`.
- **fmt, clippy, test clean**: see Tests.

## Changes

```yaml
core/crates/keepclone-document/src/session.rs:
  undo/redo as one press (the loop); undo_keeping_off and
  redo_keeping_off; press and drawn, private
core/crates/keepclone-core/src/account/notes.rs:
  edit_note reads purged_label_ids before the press; run_on_session
  presses Undo/Redo with them; strip_purged_labels and the Undo/Redo
  arms of run_title_or_history removed; unused Labels import removed
core/crates/keepclone-core/src/account/labels.rs:
  purged_label_ids's doc names its second reader and carries the
  "keyed on the purge" reason the removed function held
core/crates/keepclone-document/tests/undo.rs: seven session tests
core/crates/keepclone-core/tests/application.rs:
  the three pinned tests rewritten to the new claims; the Redo
  sequence test; a helper taking the account so the clock can move
core/doc/architecture/document.md: the new trap; two paragraphs
core/doc/architecture/application-api.md: the purge paragraph
```

## Tests

```yaml
cd core && cargo fmt --check:                        clean
cd core && cargo clippy --all-targets -- -D warnings: clean (the
  playground builds; it calls Session::undo/redo unchanged)
cd core && cargo test --no-fail-fast: 1504 passed, 0 failed,
  55 ignored (the live-sync and other #[ignore]d tests) on the rebased
  tip b8f1968a; 1478/0/54 before the rebase. The timing test passed
  in both runs
cairn arch check, cairn adr check:                   clean
red on the base: seven of the new or rewritten tests, with their
  output in 40-log.md
```

No message change, so no bindings regeneration and no mobile gate
(D6). Nothing was checked on a device.

## Documentation

Updated as above. Left alone: `application-api.md`'s "The step an
undo would have taken is not spent" (trash section) uses "spent" in
the plain sense and is still true; `messages.rs`'s `Edited` doc
(boundary: untouched), whose "false for an operation the note was
already in the state of" now also holds for Undo/Redo.

## Folded in

- `document.md`'s strip paragraph had one line run past the wrap
  (old line 1386); rewriting the paragraph reflowed it.
- The "keyed on the purge, not on resolving to nothing" reason moved
  from the removed `strip_purged_labels` into `purged_label_ids`'s doc,
  which now also names `edit_note` as a reader.
- The `Labels` import in `account/notes.rs`, unused once the strip
  went, is removed (clippy caught it).

## Follow-up

None filed. The plan's Noticed item stands: a skipped step's write
still moves the note's edited time and its place in an edited-time
sort (U023's area).
