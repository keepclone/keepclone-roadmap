# B151 log

Branch `fix/B151-a-reset-view-log-restarts-at-zero`, cut from `main` at
`d172a3a5`. Status left at `ready` in `00-meta.yml`: status changes are
the lead's in this run.

## Baseline at d172a3a5

```text
cargo fmt --check                                  clean
cargo clippy --all-targets -- -D warnings          clean (exit 0)
grep -n "ViewLog::default()" editor.rs             75 (open_note), 384 (forget_reset_views)
grep -n "starts again" application_view.rs         906: "the count starts again with the document it counts against"
git diff --stat -- mobile core/crates/keepclone-document core/bindings   empty
cairn arch check                                   10 findings (unused), notices only
cargo test --no-fail-fast                          80 binaries, 1258 passed, 0 failed, 46 ignored
```

## Red at the base

The view-0 arrangement is `a_window_a_fork_will_reset`'s with the note
closed and opened again after the import (the probe's), sharing the
horizon run as `runs_past_the_horizon`. `pulled()` is the other device's
body, which only a reset makes the note's (an import would keep the
local "oat Oat milk" merged in, in another order), so the green run's
body assertions are what prove the reset happened.

`cargo test -p keepclone-core --test application_view reset`, tests
only, `d172a3a5` code:

```text
a_keystroke_drawn_at_view_zero_before_a_reset_is_refused ... FAILED
  the operation was not refused: Edited { changed: true, automatic: false, caret: Some(4), .. }
a_backspace_drawn_at_view_zero_before_a_reset_is_refused ... FAILED
  the operation was not refused: Edited { changed: true, automatic: false, caret: Some(1), .. }
a_read_after_a_reset_answers_a_view_the_next_keystroke_lands_under ... FAILED
  the read reuses a view drawn before the reset
a_note_a_fork_reset_forgets_what_was_counted_against_it ... FAILED
a_note_a_flush_reset_forgets_what_was_counted_against_it ... FAILED
a_note_a_refused_pass_reset_forgets_what_was_counted_against_it ... FAILED
  (all three) the count runs on past every view drawn before the reset
test result: FAILED. 0 passed; 6 failed
```

The three existing tests fail only on the replaced assertion (the
refusal before it holds at the base for a drawn view of 1, as the
description says).

## Green, and the mutation

With `ViewLog::restart` and `forget_reset_views` calling it:
`test result: ok. 6 passed; 0 failed; 0 ignored; 0 measured; 55 filtered out`.

Mutation: `forget_reset_views` put back to
`self.editors.logs.insert(note_id, ViewLog::default())`, the rest of the
change kept. Same six red, same messages as at the base
(`the operation was not refused: Edited { .. caret: Some(4) .. }` and
`Some(1)`, `the read reuses a view drawn before the reset`, and three
`the count runs on past every view drawn before the reset`);
`test result: FAILED. 0 passed; 6 failed`. Restored.

## Done gate at ebeff18e

```text
cargo fmt --check                                  clean
cargo clippy --all-targets -- -D warnings          clean (exit 0)
cargo test --no-fail-fast                          80 binaries, 1261 passed, 0 failed, 46 ignored (base 1258 + 3 new)
cargo test -p keepclone-core --test application_view reset
  a_keystroke_drawn_at_view_zero_before_a_reset_is_refused ... ok
  a_backspace_drawn_at_view_zero_before_a_reset_is_refused ... ok
  a_read_after_a_reset_answers_a_view_the_next_keystroke_lands_under ... ok
  a_note_a_fork_reset_forgets_what_was_counted_against_it ... ok
  a_note_a_flush_reset_forgets_what_was_counted_against_it ... ok
  a_note_a_refused_pass_reset_forgets_what_was_counted_against_it ... ok
  test result: ok. 6 passed; 0 failed
grep -n "ViewLog::default()" editor.rs             75: (open_note) only
grep -n "starts again" application_view.rs         nothing
git diff --stat -- mobile core/crates/keepclone-document core/bindings   empty
cairn arch check                                   10 findings (unused), notices only, as at the base
```

## Lead, before accept
- The lead rebased onto 417cf6b (B132, mobile only) and amended one clause in application-api.md ("while the note stayed open") in agent1: 31f45de -> ebeff18e. Core files unchanged by the rebase, so the gate stands.
