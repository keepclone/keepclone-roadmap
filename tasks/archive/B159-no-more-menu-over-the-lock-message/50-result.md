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
7781abb6 (rebased by the lead onto main 7a9a5061 as b01bcaf4), on base 327f6ab2 (main with `B139`). The lead gave the maintainer's permission
to commit. The lead also took over the status changes and `roady task
review`; this session ran no roady status command.

## Summary

- `EditorBottomBar` takes `locked`. More is greyed when
  `finishing || locked`. A tap on the greyed More calls
  `onDisabledTap` only when locked, so a held way out stays silent as
  before.
- `readStamps` answers `NoteStamps?`. Null means the read locked the
  editor, and `_openMoreSheet` then opens nothing.
- The screen passes `locked: _lockedAfterTheDraw` (`isOpen &&
  unreadable`, the same condition `_onDisabledTap` uses). `_readStamps`
  answers null when that holds after `readAgain`. A refused read gives
  null with no lock, and still falls back on the drawn note.
- The `unreadable` guards in `_trash` and `_openLabels` stay. After the
  first draw no tap reaches them any more: `B139` closes a sheet open
  when the lock lands, More is greyed after it, and a More whose read
  was out when the lock landed opens nothing. Before the first draw
  they are what says the lock, and they are tested there.

## Acceptance Criteria

| Criterion | Evidence |
| --- | --- |
| Stamp read answered `CoreUnavailable` after the draw: no sheet, lock's sentence on screen; fails at the base | Test "a More tap whose stamp read meets it opens no sheet over the lock's sentence" (`_Note.stops = _allButClose`). It passes now. On the base it failed: `find.byType(BottomSheet)` found 1 |
| `CoreRefused` stamp read still opens the sheet on the drawn note's stamp | Test "a stamp read the core refuses heads the sheet from the drawn note, and locks nothing". The drawn note says 3 hours ago and the core now says just now. The sheet says "Edited 3 hours ago", Delete is offered, the body still takes edits, and the one refusal was used up. The test would fail if a refused read skipped the sheet or locked |
| Already locked after the draw: More greyed, a tap says the sentence, no read sent | Test "More on the locked note is greyed: a tap says the lock, opens no sheet and reads nothing". `onPressed` is null, the sentence is shown, there is no `BottomSheet` (`skipOffstage: false`), and the `Command_Note` count does not change. On the base it failed: `Expected: null`, `Actual: <Closure: () => void>` |
| `editor.md`'s lock section says what More does on a locked editor | `mobile/doc/architecture/editor.md`, lock section: More is greyed, a tap says the sentence and sends no read, and a read that locks opens no sheet. "The more sheet says when the note last moved" says what a refused read and a locking read do |
| analyze clean, tests green | `fvm flutter analyze`: "No issues found!". `fvm flutter test`: "+1803: All tests passed!" |

A lock from elsewhere that lands while More's read is out opens no
sheet either. Test "a More tap whose read was out when a lock landed
opens no sheet over the lock's sentence": `_Gate` holds the read. With
the lock check in `_readStamps` removed, it went red, because the sheet
covered the sentence.

The guards on the sheet's Delete and Labels are tested on a note whose
first read was refused:

- "on a note whose first read was refused, the more sheet's Delete
  says the lock and trashes nothing"
- "on a note whose first read was refused, the more sheet's Labels
  says the lock and opens no label sheet"

Each went red with its `unreadable` guard in `_trash` or `_openLabels`
removed: "Delete note?" was found, and "Label note" was found.

A trashed, unlocked note's More still opens Restore and Delete forever.
The existing tests "the more sheet's Restore puts the note back and
leaves" and "the more sheet becomes the trash's" still pass.

## Changes

- `mobile/lib/notes/editor/widgets/editor_bottom_bar.dart`: the
  `locked` field; when More is greyed and what a tap on it says;
  `readStamps` can answer null, and `_openMoreSheet` returns on null.
- `mobile/lib/notes/editor/note_editor_screen.dart`:
  `_lockedAfterTheDraw`; passes `locked`; `_readStamps` answers null
  after a locking read.
- `mobile/lib/notes/editor/open_note_editor.dart`: `readAgain`'s doc
  comment only. It says how the caller tells a refusal from a locking
  read.
- `mobile/test/notes/editor/note_editor_screen_test.dart`: the two
  tests that opened the sheet on a note already locked became one test
  of the greyed More. Three new tests cover the stamp read: a read that
  locks, a read out when a lock lands, and a read the core refuses.
  Two more cover the guards on the sheet's Delete and Labels before
  the first draw. There is a new `_reads` helper.
- `mobile/doc/architecture/editor.md`:
  - The lock paragraph now says: More is greyed; a read that locks, or
    that was out when a lock landed, opens no sheet; Delete and Labels
    check the lock themselves. `B139`'s paragraph on closing popups
    follows it unchanged.
  - The heading section says what a refused read and a locking read
    do.

## Tests

- `cd mobile && fvm dart format .`: clean (0 changed).
- `cd mobile && fvm flutter analyze`: No issues found.
- `cd mobile && fvm flutter test`: 1803 passed, none failed.
- `cairn arch check`: no findings.
- Red runs:
  - The new More tests against the base code: two failed, as shown
    above. The refused-read test passed there, as the plan expects.
  - With the lock check in `_readStamps` removed: both stamp-read
    tests failed.
  - With the guards removed: both guard tests failed, as shown above.

## Device check

None planned: a core that stops after the draw cannot be produced on a
device by hand (`30-plan.md`).

## Documentation

Updated `mobile/doc/architecture/editor.md`: the lock section and the
section on the sheet's heading. Left as they are:

- The "Before the first draw" sentence about the sheet's Delete and
  Labels. It stays true and is `B140`'s.
- The "held way out" paragraph. It already says the more sheet is not
  offered.

## Follow-up

None. If `B140` changes what Delete says before the first read, it
rewrites the Delete guard test.
