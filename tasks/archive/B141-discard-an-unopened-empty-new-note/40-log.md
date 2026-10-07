# Log: B141

## Execution, 2026-10-07 (under the v2.1 lead)

Branch `fix/B141-discard-an-unopened-empty-new-note`, cut from
d666ebff (main's tip, B139 landed).

Assumptions from `30-plan.md`, checked at d666ebff:

- `_note` is set only by `_show`: **does not hold as written.**
  `refresh()` (`open_note_editor.dart:1949`) sets it too. It holds in
  substance: `refresh` is reached only from `_styled`, `_picture` and
  `_changed`, whose controls the screen greys while `acceptsEdits` is
  false (`_editable`, `note_editor_screen.dart:328`; the formatting
  strip is drawn only while editable), and `_picture` is gated on
  `acceptsEdits` itself. `readAgain` returns its note and sets nothing.
  So `isOpen` is false for a note whose first read failed or is still
  out, as the plan needs.
- `holdLeaveFor` refuses while `acceptsEdits` is false: holds
  (`open_note_editor.dart:413`).
- No current test expects "Empty note discarded" after a refused
  trash: holds (the screen test's two hits, and no editor test refusing
  `Trash`).

The three veto rows were taken as the lead's decision (read
2026-10-07).

The real core refuses `CloseNote` with `NoAccount` too once the account
has closed (`application/session.rs:209-212`), so the editor test of
that case refuses both; the screen fake's `closeTheAccount` lets
`CloseNote` through, and its test refuses reads and `Trash` directly.

Doc: the first wording said a never-drawn note's first read "met a core
that did not answer"; that case throws out of `leave` at `CloseNote`
until `B153`, so the sentence now says "brought no note, or has not
answered yet", and names the gone note as only closed.

Lead, review round 1: exit back, 1 finding (no test pins "no pick starts before the first draw", which the unread discard rests on), no RFC; the reviewer ran three mutations. Also: after the rebase B141 Delete test nearly duplicates B159 one; fold them keeping the TrashWindow check.

## Review round 1

- Finding 1 (no test pins "no pick starts before the first draw"):
  fixed. New editor test "while the first read is out, no pick is held
  and no picture is taken, so nothing can have put content into it":
  the `Note` read held back, `holdLeaveFor` answers false,
  `attachPicture` throws `NoteTakesNoPictures`, no `Edit` sent. Under
  the reviewer's mutation (`holdLeaveFor` and `_takesPictures` checking
  `!_trashed && !_gone && !unreadable` in place of `acceptsEdits`) the
  suite went 1812 passed, 1 failed: this test, `Expected: false /
  Actual: <true>` on `holdLeaveFor`. Mutation reverted.
- Rebased onto 1e4679be (D029, D035, B159, B174): no conflict.
- Fold: B159's "on a note whose first read was refused, the more
  sheet's Delete…" (lock group) now also checks no `TrashWindow` is
  sent, and is named "…Delete says the lock, and asks and trashes
  nothing"; B141's near-copy in "backing out of a note this screen
  made" is removed.
Lead, review round 2: exit accept, 0 findings, no RFC; main 1e4679be is in the branch.
