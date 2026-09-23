# B070 — result

## Commit

`cfd1ad4` on `fix/B070-remote-edit-waits-for-the-caret`, one commit on
09c7c8f (rebased by the fresh review; `40-log.md` names the seams):

```text
fix(editor): draw the note while the keyboard holds a word open

The editor wrote nothing into any field while one held a composing
region, and SwiftKey keeps the last word composing until the caret
moves, so another device's edit and a row's new level after an indent
waited for a tap.

Every write carries the region where its characters still stand, which
is the engine's own condition for not restarting the input method. A
change to the word itself, letters left touching it, or a row moved to
another line clears it: the keyboard loses its state for the word,
never a character.

Closes B070
```

## Summary

The hold is gone: the reconcile runs whether or not a field composes,
and the re-ask after its awaits went with it (V5). What keeps the
keyboard's word alive is the write itself: every value written carries
the open region through the one change `diffTexts` finds — shifted when
the change ends at or before it, kept when it starts at or after its
end, cleared when it reaches into it (V1, V2). A change against either
end of the word that leaves a letter touching it is a change to the word
and clears it too (`Wond` to `Wonder`), so a later suggestion cannot
double letters — the lead's rule as V2's consequence, open to the
maintainer's veto. A checklist row's region
is carried through the whole body and kept only on its own line, so a
line added or removed above a composing row clears it (V3). The title
carries its region and its caret the same way (V6), and so does every
fallback caret — body, row, title — when no anchor answered. An indent needs
nothing of its own: no row's text differs, no field is written, and the
note is taken and drawn. No logging was added (V7).

Where to look: `input/composing_region.dart` (the rule, pure),
`NoteBodyController.writeValue` (every write path gets it),
`OpenNoteEditor._writeRow` / `_writeTitle` / `_reconcileWhenReady`.

Deviations, in `40-log.md`: the plan's character backstop is not
written, because an exact diff makes it unreachable (swept, fired 0
times); the property is a unit test instead and L3's mutation is "keep
the region on overlap". The fallback carets are mapped through the
change, so no write pushes a caret outside a shifted region; the
anchor's section of `editor.md` says so. The review's findings (M8-M12,
the adjacent-letter rule) each have a test seen red, listed in the log.

## Changes

```yaml
lib:
  mobile/lib/notes/editor/input/composing_region.dart: >-
    new; carriedRegion (a field's own change), carriedRowRegion (a row,
    through the body, on its line), carriedOffset (a caret)
  mobile/lib/notes/editor/note_body_controller.dart: >-
    writeValue carries the region, or takes the row's from the caller
  mobile/lib/notes/editor/open_note_editor.dart: >-
    the hold and the re-ask removed; _writeRow carries the row's region
    and caret and writes when either the text or the region differs;
    _writeTitle carries region and caret; the body's fallback caret is
    carried too; class doc states the rule
  mobile/lib/notes/editor/checklist_fields.dart: anyComposing removed
test:
  mobile/test/notes/editor/input/composing_region_test.dart: >-
    new; before/after/inside the word, letters against either end, rows
    through the body, the caret, and an exhaustive sweep that a carried
    region names the same text
  mobile/test/notes/editor/note_editor_screen_test.dart: >-
    L1, L2, and L1 with the anchor refused
  mobile/test/notes/editor/checklist_editor_test.dart: >-
    L4 (restated); a line moved under a composing row, its caret
  mobile/test/notes/editor/note_checklist_body_test.dart: L5
  mobile/test/notes/editor/open_note_editor_test.dart: >-
    the hold's tests restated to the rule; the title's region and caret;
    the no-anchor caret restated to follow the change
docs:
  mobile/doc/architecture/editor.md: >-
    "A write keeps the keyboard's composition where its characters
    stand" and "A row's composition is carried through the body, on its
    line" replace the two hold traps, with the adjacent-letter rule and
    both-sides-clear; the view section's premise and the no-anchor caret
    follow
  mobile/doc/architecture.md: the index row for editor.md
```

## Tests

```yaml
fvm dart format .:    0 changed
fvm flutter analyze:  No issues found
fvm flutter test:     1168 passed on 09c7c8f (995 on d9e5509, baseline 961)
grep '\.text = ' mobile/lib/notes:           0
grep anyComposing mobile/lib:                0
grep -c "Composition holds every row" editor.md: 0
L1-L5 and the review's tests: each red first, under the mutation
  40-log.md names
cairn arch check: the ten pre-existing core notices, nothing new
```

**The phone check** (a Galaxy S23 with SwiftKey, a release APK of the
change, the emulator as the second device; SwiftKey's suggestion strip
is what shows a live composition, `B042`), run by the maintainer on
2026-09-23; the results follow the steps:

1. A plain note open on both. Phone: type `Wond`, stop, no space.
   Emulator: insert `REMOTE ` at the start. The phone shows it within
   seconds and the strip still offers for `Wond`. Finish the word from
   the strip; the note reads `REMOTE Wonder`.
2. The same with the emulator's insert at the note's end.
3. The emulator edits the word the phone is composing. The phone shows
   the emulator's result, nothing typed is lost, and typing carries on.
4. Checklist: the phone composes in row 3, the emulator edits row 1.
5. The indent repro, then an outdent, a sideways drag: each at once.
6. Reference: step 1 in Google Keep (a browser as the second device).
   Does the edit land, and does the strip survive?
7. If Gboard is on the phone: repeat steps 1 and 5.
8. Phone: type `Wond`, stop. Emulator: type letters straight onto the
   end of that word (`er`, no space). Phone: accept a suggestion from
   the strip. Expect no doubled letters: the word is the suggestion,
   once.

```yaml
1: pass
2: >-
  FAIL. The emulator inserted REMOTE at the note's end while the phone
  composed `Wond|`. The phone showed `WondREMOTE|`, the caret after
  REMOTE, SwiftKey suggesting "Wonder Mote" and "WondREMOTE". Expected
  by the maintainer: `Wond|REMOTE`, still suggesting "Wonder". Not
  fixed in B070; filed as its own bug (diagnosis in 40-log.md: the
  core's anchor names the character at the caret)
3: pass
4: pass
5: pass — the indent on the phone and the next row on the emulator,
   both synced and drawn indented
6: pass — matches Keep, `REMOTE Wond|` with Wond underlined
7: skipped; risk accepted
8: >-
  pass — the suggestion tapped after `er` synced gives `Wonder |`;
  tapped before it synced gives `Wonder er|` on both devices, an order
  the step did not cover
```

## Documentation

`editor.md`'s two hold traps are rewritten to the rule, with trap
blocks binding the editor, the controller and the new input file; the
cost of a restart is stated as the keyboard's state for the word, not
its characters. The anchor's section says a caret with no anchor is
carried through the change; the generation guard's is unchanged. No ADR: the rule is the engine's, within F113's decision
that `.text` is never assigned.

## Follow-up

- Step 2's failure, as its own bug: the core's caret anchor takes the
  character before the caret, so an insert at the caret stays after it;
  the glue rule then decides whether letters landing at the caret's
  side still clear the word (`40-log.md`).

- Key checklist fields and row widgets by row identity rather than by
  line (V3's alternative), so a line added above a composing row keeps
  its word. Needs a line identity from the core and touches the drag's
  keys.
