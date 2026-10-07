# Log: B159

Executed under the v2.1 lead, at base d33105ec, on branch
`fix/B159-no-more-menu-over-the-lock-message`. The plan's veto rows
were read by the lead on 2026-10-07 and are taken as the lead's
decision.

## Assumptions

- `_openMoreSheet` is the only caller of `readStamps`: held (grep of
  `readStamps` over `mobile/lib` and `mobile/test` finds the field,
  the one call in `_openMoreSheet` and the screen's `_readStamps`).
- `EditorBottomBar` is built only in `note_editor_screen.dart`
  `_strip`: held (one `EditorBottomBar(` outside its own file).
- Only the two tests named in step 3 open the more sheet on a note
  locked by `unreadable`: held. The other More taps are on a trashed
  note, a note not read yet, a note being left (`note_pictures_test`)
  or a purged note (`note_purged_elsewhere_test`); all stayed green.

## Notes

- Both the greying and the skip after a locking read need the same
  predicate as `_onDisabledTap`'s lock arm (`isOpen && unreadable`), not
  `unreadable` alone: before the first draw `unreadable` is true for a
  failed first read, and skipping the sheet there would change More
  before the first draw, which the Boundaries leave to `B140`. One
  getter, `_lockedAfterTheDraw`, feeds both the bar's `locked` and
  `_readStamps`. `_onDisabledTap` was left as it is, so the rebases of
  the other editor tasks stay textual.
- Red run at the base code (new tests, old code): "More on the locked
  note is greyed…" failed on `onPressed` (`Expected: null`, `Actual:
  <Closure: () => void>`), and "a More tap whose stamp read meets it…"
  failed on `find.byType(BottomSheet)` (found 1). The refused-read test
  passed at the base, as the plan expects ("as today").
- The two lock tests through the sheet's Delete and Labels became one
  test: with More greyed, neither entry is reachable, so "trashes
  nothing" and "writes nothing" have no path left to cover; "reads
  nothing" is the new claim.
