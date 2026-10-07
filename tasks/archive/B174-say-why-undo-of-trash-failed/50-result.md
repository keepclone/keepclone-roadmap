# Result: B174

## Commit

```text
fix(editor): say why undoing a trash failed, and ask for no retry

An Undo the core refused after the editor's trash said "That note
could not be restored. Try again." for every reason but a note
deleted for good. Once the account has closed under the device the
core refuses a Restore NoAccount or AccountNotOpen, and the Undo is
gone once pressed, so there was nothing to try again. It now says
the list's "This device is no longer signed in to the account." for
those, and "That note could not be restored. It is still in the
trash." for the rest.

Closes B174
```

## Summary

`_undoTheTrash` in `note_editor_screen.dart` switches on the refusal
after its `NoSuchNote` branch: the three account refusals take the
list's signed-out words, anything else the new generic sentence. The
throw arm (`_coreIsGone`) is untouched. The plan's veto rows were
taken as the lead's decision of 2026-10-07.

Steps the lead's brief took over: the branch (cut from d666ebff), the
commit (permission passed on by the lead; d60a1b80 (rebased by the lead onto main b01bcaf4 as 1e4679be) on
`fix/B174-say-why-undo-of-trash-failed`), and every roady status
change — `roady task start` and `roady task review` were not run; the
log and this file are left uncommitted in the store.

## Acceptance Criteria

- **The refusals a `Restore` can meet are read in the core** —
  re-read at d666ebff and listed with file and line in `40-log.md`:
  `NoSuchNote`, `NoAccount`, `AccountNotOpen`, `Internal`; never
  `SignedOut` or `AccountFull`. The plan's list held.
- **`NoAccount`/`AccountNotOpen` say the signed-out sentence;
  `NoSuchNote` keeps "This note was deleted forever."; any other says
  "… It is still in the trash." without "Try again"** — the four
  widget tests below, run at the base and after.
- **A widget test per refusal class, red at the base for `NoAccount`**
  — in the group "the screen beneath says the trash, and offers
  Undo":
  - "Undo on a device whose account closed meanwhile says it is no
    longer signed in" (`closeTheAccount()`: the fake refuses
    `NoAccount` as the phase gate does) — red at the base: found 0
    widgets with the signed-out text.
  - "Undo refused because the account is not open says the device is
    no longer signed in" (`AccountNotOpen`) — red at the base, same.
  - "Undo the core refuses otherwise says the note is still in the
    trash, and asks for nothing to be tried again" (`Internal`) — red
    at the base: found 0 widgets with the new text; it also checks no
    text contains "Try again".
  - "Undo on a note deleted forever meanwhile says so" (`NoSuchNote`)
    — unchanged, green before and after.
- **`editor.md`'s outcome table says each sentence** — the Delete
  section's Undo table has a row for the account refusals with the
  list's words, and the "refused otherwise" row has the new sentence.
- **`fvm flutter analyze` clean, `fvm flutter test` green** — see
  Tests.

## Changes

```yaml
mobile/lib/notes/editor/note_editor_screen.dart:
  _undoTheTrash: the account refusals say the list's signed-out words;
    any other refusal says the note is still in the trash. Two names
    added to the core_bindings import.
mobile/test/notes/editor/note_editor_screen_test.dart:
  two new tests (NoAccount, AccountNotOpen); the "refused otherwise"
  test takes the new words and checks "Try again" is gone; two
  sentence constants.
mobile/doc/architecture/editor.md:
  the Delete section's Undo table: one new row, one row reworded.
```

## Tests

```yaml
cd mobile && fvm dart format .:   0 changed
cd mobile && fvm flutter analyze: No issues found
cd mobile && fvm flutter test:    +1801: All tests passed!
cairn arch check:                 no findings
base run of the editor file:      3 new expectations failed (+87 -3)
```

No device step, as the plan says: a drop by the server inside the
notice's 4 seconds cannot be timed on a device.

## Documentation

`mobile/doc/architecture/editor.md`, the Delete section's Undo table
only. The lock section already says the editor's commands meet
`NoAccount`, never `SignedOut`; left alone.

## Follow-up

None filed. The trash screen's own Restore still says "That note
could not be restored. Try again." for any refusal
(`trash_actions.dart`); its button can be pressed again, so that
sentence is not this bug, and the list's sentences are `T063`'s.
