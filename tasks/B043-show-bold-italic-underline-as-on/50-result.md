# Result — B043

Branch `fix/B043-show-bold-italic-underline-as-on`, tip `1080c0f9`, one
commit on 97c45d62 (rebased from 90313a40 after T044 and B044 landed,
with no conflict).

Taken over by the lead, per its brief: `roady task start` and
`roady task review` (no status command run here), and the commit of
the worked repository, made here with the lead's permission.

## Commit

```
feat(editor): show bold, italic and underline as on when they apply

The strip's mark buttons never showed whether a mark was on. Under a
caret a mark can be a toggle pressed and not yet typed, which only the
core's session knows. A read command, MarksOn, answers the three marks
for a selection in the view the shell drew. The shell asks it only
while the strip is shown, at every caret hold and after every press,
never waits for it, and draws the newest answer with the heading
buttons' fill.

Closes B043
```

## Summary

- Core: `Command::MarksOn { note_id, at, end, view }` answered
  `Reply::MarksOn { bold, italic, underline }` (V1, V2). The handler
  absorbs the unseen changes, checks the view, maps a caret the way a
  typed character maps (`held_offset`) and a range the way `ToggleMark`
  maps (`view_log::over`), then asks `Session::mark_is_on` once per mark
  through `Account::note_mark_is_on` (V3, V4). It writes nothing.
- Binding: both halves regenerated; `api.rs` unchanged.
- Shell: `OpenNoteEditor.markupShown` / `markIsOn`; the ask sits at the
  top of `_holdCaret` and after `_styled`'s refresh, only while the
  strip is shown, unawaited, newest answer only (V5, V6, V8). Failure:
  `CoreUnavailable` locks, anything else draws off and logs once, no
  read (V7). `MarkupToolbar` takes `bold`, `italic`, `underline`;
  `_Character` paints as `_Block` does; Clear formatting passes off
  (V9). No golden path step (V10).

Where to look first: `application/editor.rs` (`marks_on`,
`marked_range`), `open_note_editor.dart` (`_askMarksOn`,
`_marksFailed`).

## Acceptance Criteria

- **Caret after bold shows Bold on with the heading fill; after plain
  text off; same for Italic and Underline.** Core
  `a_caret_answers_the_marks_of_the_character_before_it` (each mark at
  its own caret, plain at both ends). Widget tests `a caret in a bold
  run fills Bold and leaves the others` (isSelected and the
  `secondaryContainer` fill) and `a caret outside it fills none`.
- **A press with nothing selected shows on at once, the next character
  is bold, a second press shows off, a caret move drops it.** Core
  `a_press_under_a_caret_answers_on_before_anything_is_typed`,
  `a_press_under_a_caret_in_bold_text_answers_off`,
  `asking_which_marks_are_on_changes_nothing` (the whole `Note` equal
  before and after the ask, no event raised, the next anchor held takes
  the next token, and the `x` typed after the ask is bold),
  `an_ask_between_two_keystrokes_leaves_them_one_undo_step` (`oa`, ask,
  `t`, one undo leaves ""; the control with a `CaretMoved` between
  leaves `oa`), `a_caret_move_drops_the_press_from_the_answer`. Shell
  `a press with nothing selected is followed by an ask whose answer is
  drawn` (Edit, Note, MarksOn in that order; Bold drawn on).
- **With a selection, on only when every character carries it.** Core
  `a_selection_answers_on_only_when_every_character_carries_the_mark`
  (whole run on, half and none off). Shell `the ask carries the
  selection whole, in scalars, start first, and the view the field
  shows` (a backwards selection over an emoji sent as 1..3, view 3).
- **Follows caret moves, typing, a press, undo, redo, another device's
  edit; typing never waits.** Shell `every caret move and every
  keystroke asks again`, `an undo and a redo each ask again`,
  `another device's edit landing asks again`, `an older ask's answer
  landing after a newer one's is not drawn`, `a keystroke goes to the
  core while every ask is unanswered` (both inserts sent with three
  asks held). Core `a_selection_is_read_in_the_view_the_shell_drew`:
  with another device's `tea ` absorbed and not drawn, the caret and
  the range drawn after `milk` still answer bold.
- **Clear formatting never shows on.** Widget `Clear formatting is
  never drawn on` (all three marks answered on).
- **When the core cannot answer, all off and editable.** Shell `a
  refused ask draws them off, keeps the note editable and asks for no
  read`, `an answer of the wrong kind draws them off and keeps the note
  editable`, `two failed asks are logged once, by the failure's case`,
  and per V7 `a core that stopped locks the editor, as every ask does`.
  Core refusals: `an_ask_against_a_view_the_core_never_issued_is_view_out_of_date`,
  `an_ask_past_the_body_is_offset_out_of_range`,
  `an_ask_of_a_note_no_session_holds_is_note_not_open`.

**Each can fail.** On ae32cfc7 none of these tests compiles: there is
no `MarksOn` and no `markIsOn`. Mutations, each run and reverted:

- the core's mapping replaced by the raw range:
  `a_selection_is_read_in_the_view_the_shell_drew` fails (78 passed, 1
  failed in `application_editor`, before round 2's test);
- `marks_on` holds an anchor: `asking_which_marks_are_on_changes_nothing`
  fails (79 passed, 1 failed). The typing-step test passes there, as
  it should: holding an anchor does not end a typing step;
- `marks_on` runs `CaretMoved` first: both
  `asking_which_marks_are_on_changes_nothing` and
  `an_ask_between_two_keystrokes_leaves_them_one_undo_step` fail, with
  the two press tests (76 passed, 4 failed);
- the shell's newest-answer check removed: `an older ask's answer
  landing after a newer one's is not drawn` fails alone;
- the strip-shown guard removed: 6 tests fail in `marks_on_test.dart`,
  the closed-strip one among them, and 9 across `test/notes/editor`
  (the reviewer's count; 3 more in `open_note_editor_test.dart` and
  `note_pictures_test.dart` count log lines or commands).

## Changes

```yaml
core/crates/keepclone-core/src/application/messages.rs:
  Command::MarksOn and Reply::MarksOn, documented (D040's comments go
  into the Dart with the regeneration)
core/crates/keepclone-core/src/application.rs: routes MarksOn beside HoldCaret
core/crates/keepclone-core/src/application/editor.rs:
  marks_on, marked_range, marks_over
core/crates/keepclone-core/src/application/view_log.rs:
  `over` is pub(super), so the ask reads a range as ToggleMark does
core/crates/keepclone-core/src/account/notes.rs: note_mark_is_on
core/crates/keepclone-core/tests/application_editor.rs: C1-C6, 11 tests
core/crates/keepclone-core/tests/session.rs:
  MarksOn added to the account commands a device with no account refuses
core/bindings/flutter/src/frb_generated.rs, mobile/packages/keepclone_core/lib/src/rust/:
  regenerated, not edited
mobile/lib/core/core_editor.dart: marksOn, returning Reply_MarksOn
mobile/lib/notes/editor/open_note_editor.dart:
  markupShown, markIsOn, _askMarksOn, _drawMarks, _marksFailed; the ask
  in _holdCaret and _styled
mobile/lib/notes/editor/note_editor_screen.dart:
  _formatting is a getter and setter that tells the editor; the strip
  gets the three flags
mobile/lib/notes/editor/widgets/markup_toolbar.dart:
  three flags, _Character's on-state, the class comment
mobile/test/notes/editor/marks_on_test.dart: S1-S7, 16 tests
core/doc/architecture/application-api.md, mobile/doc/architecture/editor.md: see Documentation
```

## Tests

```yaml
core:
  cargo fmt --check: clean
  cargo clippy --all-targets -- -D warnings: clean
  cargo test --no-fail-fast: 1747 passed, 0 failed, 57 ignored (on 97c45d62)
binding:
  flutter_rust_bridge_codegen generate: run after the last messages.rs edit
  regeneration check: md5 of frb_generated.rs and lib/src/rust/ identical
    before and after a fresh run, in round 1, at 90313a40 and again at
    1080c0f9; neither round 2 nor the rebase needed a regeneration
  'randomly pick one' check: prints nothing
  cargo build -p keepclone-flutter, then packages/keepclone_core fvm flutter test: 19 passed
mobile:
  fvm dart format .: 0 changed
  fvm flutter analyze: no issues
  fvm flutter test: 2072 passed (on 97c45d62)
cairn arch check: no findings
by hand or on a device: nothing (the brief says no device)
```

## Documentation

- `mobile/doc/architecture/editor.md`: "What the markup strip can show,
  and what it cannot" is now "The markup strip's marks are the core's
  answer, asked while it is shown": what is asked, when, why only while
  shown, newest answer, failure. *Where the rules are not* adds which
  marks are on. No link pointed at the old heading.
- `core/doc/architecture/application-api.md`: the command in the editor
  list, a press and an ask in the editor session's SD, and a yaml entry
  saying why it is a command and not a field on `Edited`.
- No ADR changed (the plan says none does).

## Follow-up

- The plan's second risk stands, as the plan says: a `ToggleMark` under
  a caret against a stale view maps its two ends opposite ways, so the
  press is lost before the character. The ask reports what typing then
  does.
- Typing lag on a long note with the strip open (one more read per
  keystroke) is for the device hand check; not run here.
