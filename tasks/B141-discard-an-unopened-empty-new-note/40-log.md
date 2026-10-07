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
