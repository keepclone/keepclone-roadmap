# F140 — result

## Commit

```text
feat(editor): lock an open note in place when another device trashes it

The editor refused edits only when the trash screen told it to, so a
note trashed on another device while it was open stayed editable after
the core re-read it, and every keystroke landed in the trashed note.

The editor reads the note's trash stamp instead of a parameter. It is
taken where a reconcile lands, so the lock follows the last answered
keystroke. The fields lock and drop the keyboard, the trash's bar and
sheet appear, and the move is said once, with a Restore that keeps the
note open; a restore anywhere unlocks it. Nothing is taken before the
first read, and a value that crosses the lock is written back.

Closes F140
```

## Summary

`OpenNoteEditor` and `NoteEditorScreen` lose `readOnly`. The editor
exposes `trashed` (the stamp of the note last drawn by `_show`) and
`acceptsEdits` (read, and not trashed); every send gate reads
`acceptsEdits`, and the screen hands its negation to the fields, pills,
chips, checklist and strip, and `trashed` to the trash's bar, more
sheet, the say-why taps and the tap `Listener`. On a live-to-trashed
flip the screen unfocuses, closes the formatting strip (the `#` picker
closes with `acceptsEdits`) and shows "This note was moved to Trash."
with Restore. Where to look first: `_show` and `restore()` in
`open_note_editor.dart`, and `_followTheTrash` in the screen.

Defaults taken: lock in place (V1); the parameter goes, locked silently
until the first read (V2); one snackbar at the flip (V3); a remote
restore unlocks silently, keyboard down (V4); V5 as the lead flipped it —
a snackbar's Restore (both the flip's and "Notes in Trash cannot be
edited.") restores in place, the more sheet's restores and leaves;
"Deleted X ago" left to F141 (V6). V7 is superseded by the lead's
rewording: a keystroke in flight when the trash lands is answered by the
core as it is today; once B087 refuses it, the existing refusal path
drops it and redraws the field from the note, which a test pins.

## Changes

```yaml
lib/notes/editor/open_note_editor.dart: no readOnly; trashed and
  acceptsEdits; the stamp set in _show only; every gate reads
  acceptsEdits; a value reported while locked is written back to _shown
  (body, title, rows); restore() asks for a reconcile so the unlock lands
  through _show
lib/notes/editor/note_editor_screen.dart: no readOnly; reads the two
  readings; _followTheTrash (unfocus, strip closed, the sentence once);
  a snackbar's Restore restores in place
lib/notes/editor/widgets/editor_bottom_bar.dart: `trashed` picks the
  more sheet; `readOnly` only greys
lib/notes/editor/widgets/say_why_disabled.dart: sayItWasMovedToTrash
lib/notes/list/notes_list_screen.dart: the argument and its comment go
test/notes/editor/note_fixture.dart: noteSaying and checklistOf take
  trashedAt
test/notes/editor/open_note_editor_test.dart: group "a note in the trash
  takes no edit" (8 tests); the fake answers trashedAt and restores
test/notes/editor/note_editor_screen_test.dart: groups "a note trashed on
  another device locks in place" (7) and "before the note is read" (2);
  readOnly: true became a fixture with trashedAt
test/notes/editor/note_checklist_body_test.dart: the same move
test/notes/list/trash_view_test.dart: the tap test checks the fields
  are locked, not the argument
doc/architecture/editor.md: new trap section "A note in the trash is
  locked by the read that says so"; the "not derived" row goes
doc/slices/editor/editor.md, doc/architecture/notes-list.md: the
  parameter sentences replaced
```

## Tests

```text
fvm dart format .     Formatted 176 files (0 changed)
fvm flutter analyze   No issues found!
fvm flutter test      +1147: All tests passed!   (baseline +1131)
```

Every row of the plan's load-bearing table was applied as a mutation to
the finished code, and each went red (40-log.md lists them). The risk
the plan named — a just-created note focusing a field still read-only in
the tree — is pinned by "a note this screen made raises the keyboard
once read" (Flutter opens the connection post-frame when `readOnly`
flips with the focus held); it goes red when the focus is not asked.

By hand on a phone, not done here:

- trash the open note on a second device: the keyboard goes, the fields
  lock, the sentence shows once; Restore in it keeps the editor open
  and a tap raises the keyboard again
- the same while a word is composing: the lock waits for the word to
  close (pre-B070), and the characters typed meanwhile stay
- open a trashed note from the trash: no flash of the live bar, no
  keyboard, a tap says "Notes in Trash cannot be edited."
- a new note still raises the keyboard on open

## Documentation

Updated as above. The done-gate grep `grep -n "this.readOnly"
mobile/lib/notes/editor/*.dart` still answers the three field widgets'
own `required this.readOnly`, which were never in scope; see 40-log.md.

## Follow-up

- The `this.readOnly` gate line is mis-scoped (preparation defect).
- B087: once the core refuses edits to a trashed note, the in-flight
  case is covered by the existing refusal path; its tests should name
  `Failure.noteInTrash` where this task's use `Failure.internal`.
- B070: when it lands, the lock no longer waits for a composition and
  the carried region has to be dropped at the lock, as the plan says.
- A failed first read leaves the fields locked and says nothing: the
  screen never draws `OpenNoteEditor.trouble`.
- A second withholding fake (`_Gate`) now lives in the screen test,
  beside the checklist test's; T063 is the task about duplicates of this
  kind.
