# F140 — result

## Commit

`19db648 (39d2695 rebased onto b35575d, no conflict; mobile gate re-run green)` on `review/F140`, one commit on cfd1ad4 (B070), rebased and
amended by the fresh review (`40-log.md`, "Review"):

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

A word the keyboard holds open does not hold the lock back: at the
lock every field is put back to the note with its region cleared. The
fields stay locked until a read answers, so a first read that fails
now says so, with Try again, rather than leave them empty and silent.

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

After the review, on 19db648 (39d2695 rebased onto b35575d, no conflict; mobile gate re-run green) (rebased on B070):

```text
fvm dart format .     Formatted 178 files (0 changed)
fvm flutter analyze   No issues found!
fvm flutter test      +1196: All tests passed!   (rebased, before review +1184)
```

The review ran the plan's mutations and its own (40-log.md, "Review"):
two survived, "refresh takes the stamp" and "the flip keeps the strip
open", and each now has a test that goes red under it.

**The phone check** (a release APK of 19db648 (39d2695 rebased onto b35575d, no conflict; mobile gate re-run green) on the phone, SwiftKey;
the emulator as the second device). The maintainer runs it:

1. A plain note open on both. Emulator: trash it. Phone, keyboard up:
   within seconds the keyboard goes, the fields lock, "This note was
   moved to Trash." shows once, and More offers Restore and Delete
   forever.
2. Tap Restore in that snackbar: the editor stays open, the fields
   edit again, the keyboard stays down until a tap.
3. Phone: type `Wond`, stop, no space (SwiftKey's strip offers for it).
   Emulator: trash the note. The lock lands without waiting for the
   word; the word is no longer underlined; the note reads `Wond` on
   both devices.
4. Phone: keep typing fast while the emulator trashes the note. The
   letters that synced before the lock stay; nothing typed after it
   shows up in the field or on the emulator.
5. Checklist: the phone composes in a row, the emulator trashes it:
   as step 3, on the row.
6. Emulator: restore the note while the phone shows it locked: it
   edits again, silently.
7. Open a trashed note from the trash: no flash of the live bar, no
   keyboard; a tap says "Notes in Trash cannot be edited."; its
   Restore keeps the note open; More's Restore leaves to the trash.
8. A new note still raises the keyboard on open.
9. Reference: step 1 in Google Keep (a browser as the second device):
   does the open note lock in place, and does Keep say anything?

## Documentation

Updated as above; the review rewrote the trap section's composition
row and the stamp paragraph for B070. The mis-scoped done-gate line in
`30-plan.md` now greps only the screen and `OpenNoteEditor`.

## Follow-up

- B087: once the core refuses edits to a trashed note, the in-flight
  case is covered by the existing refusal path; its tests should name
  `Failure.noteInTrash` where this task's use `Failure.internal`.
- A first read refused for good (`NoSuchNote`) loops the reconcile with
  no yield (a probe hung); untouched by this task.
- Trouble after the note is drawn is still drawn nowhere.
- Before the first read the More sheet is the live one for a note
  that may be in the trash; a sub-second window.
- A second withholding fake (`_Gate`) now lives in the screen test,
  beside the checklist test's; T063 is the task about duplicates of this
  kind.

## Device check, 2026-09-24, build 044e912

Walked by the maintainer on a Galaxy S23, with the emulator as the second device.

- Step 1: pass. Trashing from the editor's more sheet asks nothing first; filed as B106.
- Step 2: pass.
- Steps 3 and 5: pass. The composing underline is not drawn; that is B042.
- Step 4: pass.
- Steps 6, 7 and 8: pass.
- Step 9: pass. On Keep the open editor locks in place, says nothing and keeps the keyboard. The maintainer prefers the shell's behaviour.
