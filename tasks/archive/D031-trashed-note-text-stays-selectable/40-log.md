# Log: D031

## Preparation, 2026-10-10

- Read at 9436ff80. The task's line numbers (from 0607bb0f and
  845a04b4) had drifted; `10-description.md` now cites main.
- `editor.md` already says a locked note stays selectable for the read
  and write locks (943, 1011); only the trash section is silent. The
  differences page links the page with no anchor.
- Prepared under a lead: seven defaults are open to veto at the top of
  `30-plan.md`. The criterion on the test now names a person's gesture
  and the checklist row, since the three fields are built in three
  files.

## Execution, 2026-10-10

Under a lead: branch `doc/D031-trashed-note-text-stays-selectable`,
cut from 9436ff80 as the lead's brief says, not from `main`'s tip. The
lead runs the status commands and commits the store.

Assumptions, checked at 9436ff80:

- No file under `mobile/lib/` sets `enableInteractiveSelection`: held
  (grep over `mobile/lib/` finds none).
- The three field files are the only text fields a trashed note shows:
  held. The other `TextField`s under `mobile/lib/` are in the label
  sheet, the label rows and the auth screens.
- No existing test selects text on a locked note: held. The one Copy in
  `note_editor_screen_test.dart` is the "could not be placed"
  snackbar's, on a live note.
- `editor.md`'s trash section at 755-816, silent on selection: held.

- The test went into a file of its own,
  `note_editor_trash_selection_test.dart`, with a small fake core like
  `note_editor_copy_notice_test.dart`'s, rather than into the
  2400-line screen test, whose `_Note` fake has no checklist.
- The long press is aimed at a character inside a word through the
  field's `RenderEditable`, not at the field's centre: the body field
  is wider than its text, and a press past the text's end would pick
  whatever word Flutter takes nearest.
- Mutation: `enableInteractiveSelection: !readOnly` on each field.
  With all three mutated, all three tests fail at `tap(find.text
  ('Copy'))` (no toolbar). With one field mutated at a time, only that
  field's test fails, so each pins its own file. The typing half was
  checked too: the body's `readOnly: false` fails the body test at
  `hasAnyClients` (`Expected: false, Actual: <true>`). Every mutation
  reverted; `git status` shows only the new test under `mobile/`.
- `differences-from-keep.md`: the heading's "frozen" became "locked"
  as well as the body's, since the plan's fold-in is about the word and
  no file links the old heading's anchor (grep). ADR-0024 still says
  "a frozen note" for a quarantined one; it is a record and out of
  this task's lines, left alone.
- Gate clean (format, analyze, 2138 tests, `cairn arch check`).
  Committed as 9ad8bd1b, the branch tip.

## Review findings, round 1 (reviewer, 2026-10-10, at 9ad8bd1b)

Exit: back. The executor's mutations reproduce: each field's
`enableInteractiveSelection: !readOnly` fails only that field's test
('Found 0 widgets with text "Copy"'); the body's `readOnly: false`
fails "in the body" at `hasAnyClients` (test file :88). Docs, trap,
anchor and gate hold. One finding:

1. Three of the four "nothing can be typed" checks cannot fail
   (`note_editor_trash_selection_test.dart:89-91`, its comment :85-86,
   and `50-result.md`'s "no Cut or Paste is offered and no Edit
   reached the core").
   - Probe: body field `readOnly: false` and line 88 removed. All three
     tests pass. Cut, Paste and the Edit check do not catch a writable
     field.
   - Why: tapping Copy closes the toolbar, so Cut and Paste are looked
     for after it is gone. The clipboard stub answers
     `Clipboard.hasStrings` with null, so Paste is not offered even on
     a writable field: with the Paste check moved before the Copy tap
     and the body writable, the tests still pass. Nothing types, so no
     Edit is sent either way.
   - With `expect(find.text('Cut'), findsNothing)` moved before the
     Copy tap and the body writable, "in the body" fails: 'Found 1
     widget with text "Cut"'.
   - Asked: check Cut (and Paste, with a stub that says the clipboard
     holds text) while the toolbar is open, or drop the checks that
     cannot fail. Make the comment and the result claim only what is
     checked. `hasAnyClients` alone already meets the criterion; this
     is about the test claiming checks it does not make.

- 2026-10-10 lead: review round 1 at 9ad8bd1b, exit back, 1 finding (three of the four "nothing can be typed" checks cannot fail: Cut and Paste are looked for after the toolbar closed and the clipboard stub never offers Paste), no RFC; the reviewer ran every probe itself. Round 2 goes to the same executor.

## Review round 2

Finding 1, fixed:

- The Cut and Paste checks now run while the toolbar is open, before
  the Copy tap. The clipboard stub answers `Clipboard.hasStrings` with
  true, so a writable field offers Paste.
- The Edit check is dropped: nothing types in the test, so it could not
  fail. The keyboard check (`hasAnyClients`) stays, after the copy.
- The test file's comment and `50-result.md` name these three checks
  and no others.
- Probes with the body field `readOnly: false`: the keyboard check
  removed fails at Cut ('Found 1 widget with text "Cut"'); the Cut
  check removed too fails at Paste ('Found 1 widget with text
  "Paste"'). The body's `enableInteractiveSelection: !readOnly` still
  fails at Copy. Every probe reverted.
- Gate clean (format, analyze, 2138 tests, `cairn arch check`).
  Amended into the one commit: tip 73030dee.

### Reviewer, round 2 re-check (2026-10-10, at 73030dee)

Exit: accept. Finding 1 is closed by the commands that showed it.

- I re-ran the probes with the body field set `readOnly: false`. With
  the keyboard check removed, "in the body" fails at
  `_checkTheToolbarOffersNoCutOrPaste` (test file :99): 'Found 1
  widget with text "Cut"'. With the Cut check removed as well, it fails
  at Paste: 'Found 1 widget with text "Paste"'. Both probes reverted.
- `git diff --stat 9436ff80..73030dee` touches only the test file,
  `doc/differences-from-keep.md` and `mobile/doc/architecture/editor.md`.
  The doc pages are the same as at 9ad8bd1b.
- Gate: `fvm dart format .` 248 files, 0 changed; `fvm flutter analyze`
  "No issues found!"; `fvm flutter test` +2138 "All tests passed!";
  `cairn arch check` "no findings".
- Noticed: the comment on `_Trashed` (test file :147) still says "and
  the commands it took". No check reads those commands now.

- 2026-10-10 lead: review round 2 at 73030dee, exit accept, 0 blocking findings, 1 nit (in the result's Noticed), no RFC; the reviewer ran every probe itself. Then rebased by the lead onto a84dd2ea (D015, list files only) with no conflict; the tip is fee5867e. The lead reran format, analyze, the mobile suite (2139 passed) and the architecture check from agent1; no new review. Accepted at fee5867e.
