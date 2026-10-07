# B113 log

Run under the v2.1 lead. Branch `fix/B113-every-undo-press-takes-something-back`,
cut from `d33105ec` (main's tip; B111 and B157 landed after the plan).
The lead took over the status changes, `roady task review` and the
commit; D1-D7 are the lead's decision (read 2026-10-07).

## Assumptions, checked at d33105ec

- `Session::undo`/`redo` callers: held. `account/notes.rs:186-187`,
  `playground/src/lib.rs:328-332`, and tests. The playground keeps
  its call unchanged: the public signatures stay.
- `Note` derives `PartialEq`; `updated_at` is the field a spent step
  moves: held (`model.rs:720-733`). The session test
  `a_spent_step_with_nothing_below_answers_unchanged_though_it_wrote`
  asserts the edited time moved and nothing else did.
- The three pinned tests: held, still at `tests/application.rs:3131,
  3180, 3201` (B111/B157 did not move them).
- `strip_purged_labels` had no caller but `edit_note`: held; removed.
- The shell's `_rewind` does not read `changed`: held
  (`open_note_editor.dart:2100-2120` reads `canUndo`/`canRedo` only).
- B111 changed `application/editor.rs`: `rewind` still passes
  `changed` through `edited()` untouched; nothing there changed here.

## Red on the base

Tests written first, run at d33105ec with only the tests changed:

```text
an_undo_skips_a_step_another_device_spent_and_takes_the_step_below
  the title edit stayed  left: "shop"  right: ""
an_undo_skips_a_step_the_sessions_own_strip_spent
  the title edit stayed  left: "shop"  right: ""
a_spent_step_with_nothing_below_answers_unchanged_though_it_wrote
  panicked at the `!undone` assert (the press answered changed)
one_undo_skips_a_step_a_purge_spent_and_takes_the_edit_below_it
  left: "oat milk"  right: "milk"
undoing_a_removal_after_a_purge_puts_no_id_back_and_answers_unchanged
  Edited { changed: true, .., can_undo: false, can_redo: true }
redoing_an_add_after_a_purge_puts_no_id_back_and_answers_unchanged
  Edited { changed: true, .., can_undo: true, can_redo: false }
every_redo_after_a_skipped_step_that_answers_changed_changes_the_note
  left: [(true, "oat milk", {})]   (a Redo answering changed, title same)
```

`a_press_over_a_step_that_shows_takes_that_step_and_no_more` was green
on the base, as it should be: it guards the loop from reaching past a
visible step. The two `_keeping_off` session tests use the new methods
and do not compile on the base; the application tests above are their
red counterparts.

## Claim 4: which write spends a step

The plan's example holds on Loro 1.16: a register set on the phone
from nothing and cleared on the laptop spends the phone's step (red on
the base as above). A second test covers the session's own write
outside undo (`strip_labels` over a label the step added).

## Shape

- `run_title_or_history` lost its Undo/Redo arms; `run_on_session`
  presses them with the purged ids, since `NoteOperation::run` has no
  way to pass the set without threading it through three matches. The
  catch-all arm's comment names where Undo and Redo go.
- The purged ids are now the whole set ending at a purge
  (`purged_label_ids`), not those among the note's ids: the strip takes
  off only ids the note carries, so the result is the same. The
  "keyed on the purge" reason moved to `purged_label_ids`'s doc.
- clippy caught the `Labels` import left unused once the strip went.

Lead, review round 1: exit accept, 0 findings, no RFC; the reviewer ran four mutations and the core gate (1478/0/54). Nit: the result does not name the two folded findings in one line each; the executor adds them. Rebase onto main 5f247661 ordered before the accept; the executor re-runs the core gate.

Rebased onto main `5f247661` (B182, B150): no conflict, new tip `b8f1968a`. Gate on the tip: fmt, clippy, `cairn arch check`, `cairn adr check` clean; `cargo test --no-fail-fast` 1504 passed, 0 failed, 55 ignored.
Lead: rebased tip b8f1968a on main 5f247661, no conflict; core gate re-run by the executor (1504/0/55, fmt, clippy, arch and adr checks clean); the result now names the three folded findings.
