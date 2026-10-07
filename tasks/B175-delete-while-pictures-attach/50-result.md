# Result: B175

## Commit

```text
fix(editor): let a delete wait for the pictures being attached

The editor's Delete, answered while a pick was still attaching,
closed the note's session at once. The pictures not yet sent were
dropped without a word, and a sentence about the one in flight could
land after "Note moved to trash" and take its Undo away. Back has
waited for the pick since B132; the trash and a delete forever now
wait the same way, so every picture goes on and is trashed with the
note, and the notice with Undo is the last thing said.

Closes B175
```

Committed as 289bb364 on `fix/B175-delete-while-pictures-attach`,
with the maintainer's permission passed on by the lead (the brief took
over the commit, the status changes and `roady task review`).

## Summary

`OpenNoteEditor._leaving` (behind `trashIt` and `deleteForever`) takes
`leave()`'s shape: it sets `finishing` and notifies, waits for a held
pick (`_picksAnswered`) unless the note is gone, then closes the
session and sends the act. `_trash` in the screen is unchanged: it pops
and says the notice after `trashIt` answers, which is now after the
pick. Shape taken: the plan's default (the Trash waits, as back does),
read by the lead on 2026-10-07.

## Acceptance Criteria

| Criterion | Evidence |
| --- | --- |
| The plan says which shape was taken and why | `30-plan.md`, "Open to veto": the Trash waits as back does; greying More and a silent pick rejected, with reasons. Taken as written. |
| Widget test: held attach, trash from the more sheet, notice with Undo after the pick answered, including a too-large refusal; red at base | `note_pictures_test.dart`, group "a Trash while a pick is out waits for the pick". At b01bcaf4 five of its six tests fail on the picture count (`Expected: length <3>, Actual: <1>`; too large `<2>`/`<0>`; undecodable `<2>`/`<1>`); with the change all pass. |
| No picture dropped without landing or being said (said before the notice) | Same group: three of three on the note before `CloseNote`, then one `Trash` (`_closedAfterTheAttaches`, `_trashedAfterTheClose`). With the Trash held at the core, "That picture is too large to attach." / "That picture is in a format this app cannot show." is on screen while it waits; released, the notice with Undo replaces it, two pictures on the note. |
| `editor.md` says what a Trash during a pick does | "Back waits for the pick the person made": a bullet for the more sheet's Delete and a line for a picker that never answers; "The more sheet's Delete asks first": a row "a pick out when Delete is answered". |
| analyze clean, test green | `fvm flutter analyze`: "No issues found!". `fvm flutter test`: "+1809: All tests passed!". |

What the base does not show: with this fake, the notice was not
replaced at the base (the fake answers the Trash after the pick's
sentence); the base is red on the dropped pictures only. See
`40-log.md`.

## Changes

```yaml
mobile/lib/notes/editor/open_note_editor.dart: _leaving waits for a
  held pick before CloseNote and the act, and notifies so the screen
  locks; doc comments on finishing, holdLeaveFor, trashIt and
  deleteForever say so
mobile/test/notes/editor/note_pictures_test.dart: the _Note fake answers
  TrashWindow, trashes and restores, and refuses an Edit on a trashed
  note (NoteInTrash) as the core does; _InOrder can hold the Trash; a
  new group of six tests
mobile/doc/architecture/editor.md: the pick's section and the Delete
  section say what a Trash during a pick does
```

## Tests

```yaml
claims:
  - "Trash with the first of three attaches held: three on the note
     before CloseNote, one Trash after it, notice with Undo beneath"
  - "first attach refused too large: said while the Trash waits, then
     replaced by the notice with Undo; two on the note"
  - "an undecodable picture: the same"
  - "while it waits: the fields are read-only, typing is neither shown
     nor sent, the more sheet is not offered (green at the base, which
     has no wait; fails with finishing set after the wait)"
  - "back while it waits: pops once, the host is beneath, one
     CloseNote, the notice with Undo follows; three on the note"
  - "Undo after it: one Restore, the note out of the trash, three
     pictures"
checks:
  fvm dart format .: no change beyond the test file
  fvm flutter analyze: No issues found
  fvm flutter test: 1809 passed, none failed
  cairn arch check: no findings
device: none; the plan names none required
```

## Documentation

`mobile/doc/architecture/editor.md`, both sections the plan named; the
heading "Back waits for the pick the person made" kept (`pictures.md`
links to it). No toolbox row: no new command.

## Follow-up

None filed. Delete forever waits the same way, but no pick can be held
on a trashed note (`holdLeaveFor` refuses one), so it has no test of
its own.
