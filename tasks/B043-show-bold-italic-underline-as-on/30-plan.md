# Plan — B043

Written against `main` at 630c580d, after F134 (checklists) landed.

## Open to veto

Closed by the preparer under a lead, with the best-grounded default.
Each stands unless the maintainer says otherwise.

| # | Question | Default | Why |
| --- | --- | --- | --- |
| V1 | Where does the answer ride? | A read command of its own: `Command::MarksOn { note_id, at, end, view }`, answered `Reply::MarksOn { bold, italic, underline }` | The edit's answer (`Reply::Edited`) is sent without the selection. A caret move is `Operation::CaretMoved`, which carries no position; another device's edit reaches the screen as a fresh `Note` read with no edit answer; `SetHeading`, undo and redo do not know the selection either. A field on `Edited` would need `CaretMoved` to carry the selection (a second message change) and would still miss the remote edit. The command is one message change, read-only, shaped like `LabelsCarried` |
| V2 | The reply's shape | Three `bool`s on the variant, named as `Span`'s fields. No new struct or enum | Matches `Span`. No new enum means no new third-party stub for the binding generator |
| V3 | How `at` and `end` are read | In the named view, as `HoldCaret`'s are. A collapsed `at..at` maps the way a typed character's position maps (the caret tie, `held_offset`). A range maps the way `ToggleMark`'s range maps. Refusals: `ViewOutOfDate`, `OffsetOutOfRange`, `NoteNotOpen`, as for the commands beside it | The answer is then about the place a keystroke or a press would act on (ADR-0043) |
| V4 | Which rule answers | `Session::mark_is_on` as it stands, once per mark, through one new accessor in `account/notes.rs` beside `note_anchor` | The rule exists and is tested in the document crate; the facade only has to reach it |
| V5 | When the app asks | Only while the formatting strip is shown: once when it opens, then at every point the editor holds the caret (a body report, a caret move, the redraw after a press, undo, redo or a remote edit, a row's report or focus). Typing never awaits it | Keeps typing with the strip closed at today's messages. The caret-hold call sites are already the list of "caret or text under it may have changed" |
| V6 | An answer arriving late | Only the newest ask's answer is drawn (a request counter, as `_anchorRequest` does for holds) | An older answer is about a selection that is gone |
| V7 | A failed ask | As a failed caret hold: `CoreUnavailable` locks, as every ask does. Anything else draws all three off, is logged once, and asks for no read | A read does not cure an offset this shell counted wrong; asking for one would loop (B203). "Off" claims nothing, which the toolbar's current comment argues for |
| V8 | Which selection is sent | `_bodySelection` (the one field's, or the caret row's with its line start added), start before end, in scalars | The strip already acts on that selection for `toggleMark` |
| V9 | How the toolbar takes it | `MarkupToolbar` takes the three flags; `_Character` takes `on` and paints as `_Block` does (`isSelected`, `secondaryContainer`). Clear formatting passes off | Same look as the heading buttons; Keep draws both groups alike |
| V10 | Golden path fixture | No new step | The path never opens the strip |

No row changes an ADR.

## Boundaries

- The document crate's rules stay as they are: `mark_is_on`,
  `toggle_mark`, `insert_text` and the pending toggle in
  `core/crates/keepclone-document/src/session.rs`. A rule that looks
  wrong is a finding, not a change here.
- `Reply::Edited`, `Operation::CaretMoved` and `Command::HoldCaret` keep
  their shape (V1). `core/bindings/flutter/src/api.rs` gains nothing.
- The ask writes nothing: it must not forget the pending toggle, end
  the typing step, advance the view, hold an anchor or raise an event.
- No Dart decides a mark from the text: nothing under `mobile/lib/`
  reads `Span.bold`, `italic` or `underline` to set a button.
- The typing path does not wait: `_bodyReported`, `_rowReported` and
  `_sendEdit` keep their order and never await the ask.
- The heading buttons keep their behaviour. Nothing under `frontend/`
  changes. Generated files change only by regenerating.

## Definition of done

Product checks (`doc/toolbox.md`): `cargo fmt --check`, `cargo clippy
--all-targets -- -D warnings`, `cargo test` in `core/`; the binding
regeneration row and its hash check; `fvm dart format .`, `fvm flutter
analyze`, `fvm flutter test` in `mobile/`.

Assumptions about the tree, to check before the first edit:

- `mark_is_on` has no caller outside `keepclone-document` (its
  `session.rs` and tests).
- `Command::HoldCaret` is routed only at `application.rs:209`, and a new
  read routed beside it needs no phase or lifecycle table entry.
- `messages.rs` is in the generator's `rust_input`, so the two new
  variants regenerate both halves; `api.rs` does not change.
- `_holdCaret` is called at `open_note_editor.dart` 682, 780, 1241,
  1269, 1681, 1792, 1836 and 1902, and these cover every caret move and
  every redraw.
- `_formatting` is written in `note_editor_screen.dart` at 205, 292,
  339, 374, 893 and 912.
- `FakeCoreClient` answers an unscripted command `Done`, so existing
  strip tests will see their ask answered `Done`; V7 keeps them editable.

## Phases

### 1. Core: the command

Files: `core/crates/keepclone-core/src/application/messages.rs` (the two
variants, documented), `application.rs` (route beside `HoldCaret`),
`application/editor.rs` (the handler, after `absorb_unseen` and the view
check, as `hold_caret`), `account/notes.rs` (the accessor),
`tests/application_editor.rs`.

Claims the tests must prove:

- C1: a caret right after bold text answers bold on and the other two
  off; a caret after plain text answers all off.
- C2: a bold press under a caret answers bold on before anything is
  typed; a second press answers off; a press under a caret in bold text
  answers off.
- C3: asking changes nothing: a character typed after an ask still
  carries the press, and `can_undo` is what it was.
- C4: a caret move drops the press: after `CaretMoved` the answer is the
  text's own.
- C5: a selection answers on only when every character carries the
  mark; a half-bold selection answers off.
- C6: offsets are read in the named view: with another device's
  insertion absorbed and not drawn, the answer is for the place the
  shell drew; a view no longer held is `ViewOutOfDate`; an offset past
  the end is `OffsetOutOfRange`; a closed note is `NoteNotOpen`.

### 2. Bindings

Regenerate both halves (`doc/toolbox.md`, the
`flutter_rust_bridge_codegen generate` row) after the last edit to
`messages.rs`, doc comments included: they are copied into the Dart
(D040). Commit what it wrote.

### 3. Shell

Files: `mobile/lib/core/core_editor.dart` (`marksOn`, returning the
reply), `mobile/lib/notes/editor/open_note_editor.dart` (the state, the
asks of V5, V6 and V7), `note_editor_screen.dart` (tells the editor when
the strip opens and closes; passes the flags on),
`widgets/markup_toolbar.dart` (V9, and its class comment),
`mobile/test/notes/editor/` tests.

Claims the tests must prove:

- S1: with the strip open, a caret in a bold run draws Bold with the
  fill and Italic and Underline without; a caret outside draws none.
- S2: the ask carries the selection in scalars and the view the field
  shows; a selection is sent whole.
- S3: nothing is asked while the strip is closed; opening it asks once.
- S4: an older ask's answer arriving after a newer one's is not drawn.
- S5: a press with nothing selected is followed by an ask whose answer
  is drawn.
- S6: a refused or failed ask draws all three off; the editor stays
  editable and asks for no read.
- S7: Clear formatting is never drawn on.

### 4. Docs

- `mobile/doc/architecture/editor.md`, "What the markup strip can show,
  and what it cannot": rewrite to say the core answers, when it is
  asked, and why only while the strip is shown. Add "which marks are on
  at the caret" to *Where the rules are not*.
- `core/doc/architecture/application-api.md`, "The editor session": the
  command in the SD and one line in the yaml saying why it is a command
  and not a field on `Edited` (V1).

## Risks

- With the strip open, each keystroke costs one more message and a body
  read in the core. Typing lag on a long note in the hand check on a
  device would show it.
- A `ToggleMark` under a caret against a stale view maps its position
  forward, while a typed character maps by the caret tie. Where the two
  part, the press is lost before the character. This exists today; the
  answer then reports what typing will do. Not fixed here.
- Existing screen tests that count commands with the strip open will
  see a new `MarksOn`.
