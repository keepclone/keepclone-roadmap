# Plan: D031

## Open to veto

Defaults taken under the lead, without the maintainer.

| # | Question | Default | Why |
| --- | --- | --- | --- |
| 1 | What the test claims | In a trashed note the body text, the title and a checklist row's text can be selected and copied by a person's gesture, and nothing can be typed. The executor picks the mutation that shows it red | The three fields are built in three files (`note_body_field.dart`, `note_title_field.dart`, `checklist_row.dart`), so each can lose selection on its own |
| 2 | Which lock the test covers | The trash only, not the read and write locks ("frozen") | All locks share `readOnly` and the same `Listener` branch (`note_editor_screen.dart:751, 841`); the trash is the case the differences page names first |
| 3 | Which page carries the sentence | `mobile/doc/architecture/editor.md`, a `###` heading inside "A note in the trash is locked by the read that says so", stating the claim for every lock and pointing to the two lock sections that already say it (943, 1011) | The differences page already points to `editor.md`; the trash section is the one place that is silent |
| 4 | Where the differences link lands | `doc/differences-from-keep.md:110` gains that heading's anchor | Today it lands on the page's top, 755 lines above the claim |
| 5 | Fold-ins on `differences-from-keep.md:103-110` | "The current client" becomes "This app"; "frozen" is said in plain words (a note the app could not read or store) | Transition wording and an undefined term, in the lines the task already edits |
| 6 | Whether a `trap:` block is warranted | Yes: the new heading carries one binding the three field files and `note_editor_screen.dart` | Selection holds only through Flutter's default (`enableInteractiveSelection` unset), which nothing in the code names; a reader of a field file would not know `readOnly` must leave it on. The section's own trap binds neither field file |
| 7 | The sentence's reason | A kept copy's text, or text the core never stored, may be worth copying off the device; Keep has neither | ADR-0027 for kept copies; `editor.md:943, 1011` for unstored text |

## Analysis

Selection on a trashed note works at 9436ff80, by two things:

- the three fields set `readOnly` and leave `enableInteractiveSelection`
  at Flutter's default, which is on:
  `note_body_field.dart:37`, `note_title_field.dart:79`,
  `widgets/checklist_row.dart:217`
- `_takingTaps` (`note_editor_screen.dart:840-857`) answers a tap on a
  locked note with a `Listener`, which never takes a gesture from the
  field

Nothing pins either. The tests at `note_editor_screen_test.dart:141-195`
check `readOnly` and the tap's sentence only.

Google Keep: a trashed note cannot be edited, and its text cannot be
selected. This app differs on purpose (Context, `10-description.md`).

`F124` adds the kept-copy line under the title (`copy_notice_line.dart`),
no text field, kept out of the `Listener`. `B202` works in
`open_note_editor.dart` and the read-lock section. Neither changes
selection.

## Files to modify

- `mobile/test/notes/editor/` — the test; which file is the executor's
- `mobile/doc/architecture/editor.md` — the `###` heading, its trap
  block and the sentence
- `doc/differences-from-keep.md` — the anchor and the two fold-ins

## Phases

1. Check the assumptions below against the tree.
2. Write the test; show it red under a mutation of your choosing that
   takes selection away, then green. Revert the mutation.
3. Write the `editor.md` heading, trap block and sentence.
4. Point the differences link at it; make the two fold-ins.
5. Run the gate.

## Boundaries

- No change under `mobile/lib/`: the behaviour is shipped and correct.
  This includes the `Listener` and the sentence a tap on a locked note
  answers with, even right after a long press.
- Do not touch `open_note_editor.dart` or the read and write lock
  sections of `editor.md` (`B202`'s), nor the kept-copy section
  (`F124`'s, done).

## Definition of done

Product checks, from `mobile/`: `fvm dart format .`,
`fvm flutter analyze`, `fvm flutter test`. `cairn arch check` for the
new trap block.

Assumptions about the tree:

- No file under `mobile/lib/` sets `enableInteractiveSelection`.
- The three field files above are the only text fields a trashed note
  shows.
- No existing test selects text on a locked note.
- `editor.md`'s trash section is at 755-816 and says nothing on
  selection.

## Risks

- A test that sets the controller's selection by hand passes with
  selection off. The claim is a person's gesture.
- A checklist row's text may sit under the row's other gestures; the
  row test can fail for a reason other than selection.
