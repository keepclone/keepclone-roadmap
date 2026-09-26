# Log

## Decisions

- The plan's defaults stand, confirmed by the lead: a process-wide view
  floor on the facade, no reference count, one number for the process
  rather than one per note, B151's restart folded into the floor. No
  message change, no binding regeneration, mobile untouched, no ADR
  change.
- `ViewLog` keeps `#[derive(Default)]`: its module tests build logs with
  it, and `ViewLog::starting_at(view)` is what the facade uses.

## Baseline (base 2ad2b39b)

The base run compiled `tests/application_view.rs` with the four new
reopen tests already in it (written while the build was starting), so
it doubles as the red-at-base evidence:

```yaml
cargo test --no-fail-fast:  1297 passed + 4 failed, 49 ignored
  (without the new tests: 1297 passed, 0 failed)
red at base, all in application_view:
  a_keystroke_drawn_before_a_reopen_is_refused:
    "not refused: Edited { changed: true, .. caret: Some(9) }"
  a_backspace_drawn_before_a_reopen_is_refused:
    "not refused: Edited { .. caret: Some(7) }"
  a_view_drawn_before_a_reopen_is_refused_whatever_its_number:
    "not refused: Edited { .. caret: Some(13) }"
  a_read_after_a_reopen_answers_a_view_the_next_keystroke_lands_under:
    "the read reuses view 0, drawn before"
grep ViewLog::default()|or_default() in editor.rs:  75, 370, 396
grep fn restart in view_log.rs:                     140
grep "the shell draws view 0" in application_view:  990
git diff --stat (mobile, document, bindings, messages.rs): empty
```

fmt and clippy were not run separately at the base; both are clean at
the tip.

## The view-0 reset arrangement

Re-founded without a close and reopen: the other device writes
"Oat milk", pushes, writes "oat ", pushes; the shell pulls and opens
the note for the first time in the process, so it draws 0. The reset
still happens (every reset test asserts the note reads `pulled()`), so
the Risk that no arrangement reaches 0 under a reset did not occur.

## Other tests naming 0 after a close

None went red: no test outside `application_view.rs` needed changing.

## The load-bearing claim, mutated (step 7)

`open_note` making its log at 0 again, and `forget_reset_views`
remaking the log at the floor without retiring the old one (no raise):
all ten reopen and reset tests red.

```text
reopen x4: "not refused: Edited {..}" / "the read reuses view 0"
reset, drawn at 1 (x3): "the count runs on past every view drawn
  before the reset"
reset, view 0 (x2): "not refused: Edited {..}"
a_read_after_a_reset_..: "the read reuses a view drawn before the reset"
test result: FAILED. 0 passed; 10 failed
```

Restored; green again.

## Deviation

- The new reopen test at view 0 first asserted with the message "the
  shell draws view 0", which the gate's grep for that phrase would have
  hit although it is not a close-and-reopen arrangement; the message
  reads "a first open with nothing unseen" instead, so the gate line
  keeps meaning what it says.

## Tip

9602d0cc on fix/B155-a-reopened-note-keeps-its-view-count.

## Review round 1 (lead, on 9602d0cc)

- `Start`'s floor raise was pinned by no test: `close_every_editor`
  clearing the logs instead of retiring them left keepclone-core green.
  Added `a_keystroke_drawn_before_a_start_and_a_reopen_is_refused`
  (draw 0, `Start`, a pull lands, `OpenNote`, edit at 0). With that
  mutation applied it is the one test red in the package ("not
  refused: Edited { .. caret: Some(9) }"); reverted, green.
- "No view number is issued twice in a process" was false as written:
  two notes each answer 0 on a first open. Reworded to "for a note in
  a process" in editor.rs, view_log.rs and application-api.md, and in
  the commit subject.
- The backspace reopen test now asserts it drew view 0, as its sibling
  does.
- Definition of done rerun: fmt and clippy clean; 1302 passed, 0
  failed, 49 ignored; reopen 5, reset 6; greps and the diff stat empty.
- Amended into one commit; tip c3a66d67.
- Review round 2 (c3a66d67): accept. The lead rewrapped one line of
  application-api.md over 80 columns and amended it in; tip d4517683.
