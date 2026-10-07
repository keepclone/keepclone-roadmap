# Result: B159

## Commit

```text
fix(editor): keep the More menu shut over the locked editor's message

Tapping More reads the note for the sheet's heading. When that read
found the core not answering, the editor locked and said why, and then
the sheet opened on top of the sentence, offering actions it had just
ruled out. An editor already locked still opened the sheet and sent
the read too.

More is now greyed like the other controls once the drawn note is
locked, and a tap says the lock's sentence without a read. A read that
locks the editor opens no sheet. A read the core refuses still opens
it, headed from the drawn note. Before the first draw More is as it
was.

Closes B159
```

Committed on `fix/B159-no-more-menu-over-the-lock-message` at
e8dc3852, on base d33105ec, with the lead's permission (the lead took over the
commit, the status changes and `roady task review`; this session ran
no roady status command).

## Summary

- `EditorBottomBar` takes `locked`. More is greyed when
  `finishing || locked`; a greyed tap answers `onDisabledTap` only when
  locked, so a held way out stays silent as before.
- `readStamps` answers `NoteStamps?`; null means the read locked the
  editor, and `_openMoreSheet` then opens nothing.
- The screen passes `locked: _lockedAfterTheDraw` (`isOpen &&
  unreadable`, the same arm `_onDisabledTap` uses) and `_readStamps`
  answers null when that holds after `readAgain`. A refused read (null,
  no lock) still falls back on the drawn note.

## Acceptance Criteria

| Criterion | Evidence |
| --- | --- |
| Stamp read answered `CoreUnavailable` after the draw: no sheet, lock's sentence on screen; fails at the base | Test "a More tap whose stamp read meets it opens no sheet over the lock's sentence" (`_Note.stops = _allButClose`). Green now; at the base it failed: `find.byType(BottomSheet)` found 1 |
| `CoreRefused` stamp read still opens the sheet on the drawn note's stamp | Test "a stamp read the core refuses heads the sheet from the drawn note, and locks nothing": the drawn note says 3 hours, the core's now says 0; the sheet says "Edited 3 hours ago", Delete is offered, the body still takes edits, the one refusal was spent. It would fail if a refused read skipped the sheet or locked |
| Already locked after the draw: More greyed, a tap says the sentence, no read sent | Test "More on the locked note is greyed: a tap says the lock, opens no sheet and reads nothing": `onPressed` null, sentence shown, no `BottomSheet` (`skipOffstage: false`), `Command_Note` count unchanged. At the base it failed: `Expected: null`, `Actual: <Closure: () => void>` |
| `editor.md`'s lock section says what More does on a locked editor | `mobile/doc/architecture/editor.md`, lock section: More greyed, a tap says the sentence and sends no read; a locking read opens no sheet. "The more sheet says when the note last moved" says what a refused and a locking read do |
| analyze clean, tests green | `fvm flutter analyze`: "No issues found!"; `fvm flutter test`: "+1789: All tests passed!" |

A trashed, unlocked note's More still opens Restore and Delete forever:
the existing tests "the more sheet's Restore puts the note back and
leaves" and "the more sheet becomes the trash's" stay green.

## Changes

- `mobile/lib/notes/editor/widgets/editor_bottom_bar.dart`: `locked`
  field; More's enablement and disabled tap; `readStamps` nullable and
  `_openMoreSheet` returns on null.
- `mobile/lib/notes/editor/note_editor_screen.dart`:
  `_lockedAfterTheDraw`; passes `locked`; `_readStamps` answers null
  after a locking read.
- `mobile/test/notes/editor/note_editor_screen_test.dart`: the two
  tests through the locked sheet's Delete and Labels became one test of
  the greyed More (those entries are no longer reachable on a locked
  note); two new tests; a `_reads` helper.
- `mobile/doc/architecture/editor.md`: the two paragraphs above.

## Tests

- `cd mobile && fvm dart format .`: two files formatted, then clean.
- `cd mobile && fvm flutter analyze`: No issues found.
- `cd mobile && fvm flutter test`: 1789 passed, none failed.
- `cairn arch check`: no findings.
- Red run: the new tests against the base code, two failed as shown
  above; the refused-read test passed there, as the plan expects.

## Device check

None planned: a core that stops after the draw cannot be produced on a
device by hand (`30-plan.md`).

## Documentation

Updated `mobile/doc/architecture/editor.md` (lock section and the
sheet's heading section). Left alone: the "Before the first draw"
sentence about the sheet's Delete and Labels, which stays true and is
`B140`'s; the "held way out" paragraph, which already says the more
sheet is not offered.

## Follow-up

None.
