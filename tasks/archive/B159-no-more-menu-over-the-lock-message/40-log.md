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

Lead, review round 1: exit back, 1 finding (the two replaced tests guarded Delete and Labels on a sheet left open when the lock lands; nothing guards them now: both guards removed, the suite stayed green), no RFC; the reviewer ran its own mutations and probes. Noticed: readAgain doc comment still says the caller falls back on [note].

## Review round 1

- Finding 1 (the replaced tests' claims are lost): accepted. The
  round-0 note above was wrong: a sheet opened before the lock lands
  still reaches Delete and Labels. Two tests added in the lock group:
  "Delete on a sheet opened before the lock says the lock and trashes
  nothing" and "Labels on a sheet opened before the lock says the lock
  and writes nothing". Green with the guards. With the `unreadable`
  guards in `_trash` and `_openLabels` replaced by `if (false)`, both
  went red: "Delete note?" found, and "Label note" found. The guards
  were restored. The tests check the guard, not that the sheet stays
  open: once `B139` closes such sheets when the lock lands, these two
  tests have to reach the entries another way, and whoever lands
  second rebases them.
- Nit (`readAgain`'s doc comment): reworded in
  `open_note_editor.dart`. It now says a refusal leaves the editor as
  it was, no answer locks it, and the caller tells the two apart by
  `unreadable`. This is a comment only; `readAgain`'s code is not
  touched (Boundaries).
- Amended into the one commit and rebased onto 5f247661 with no
  conflict.

Lead, review round 2: exit accept, 0 findings, no RFC. B139 then landed on main (327f6ab2) and closes the sheets when the lock lands, so the two sheet tests and the editor.md sentence must be adjusted on a rebase; sent back for that, round 3 follows.

## Review round 2: the rebase onto B139

- Rebased onto 327f6ab2. The conflict was `editor.md`'s lock
  paragraph. B139 kept "and so do the more sheet's Delete and Labels"
  and added its paragraph "The lock closes every popup…". This branch
  had replaced that clause and also carried a sentence about a colour
  from a sheet left open, which B139 had rewritten. The resolution
  keeps B139's paragraph whole. In front of it go this task's More
  sentences, a sentence about a read still out when a lock lands, and
  a sentence that Delete and Labels check the lock themselves: after
  the first draw no sheet is left to reach them, and before it they
  are what says the lock. `note_editor_screen.dart` and the tests
  merged without conflict.
- After the first draw, no tap can reach the guards in `_trash` and
  `_openLabels`. B139 pops a sheet open when the lock lands, More is
  greyed after it, and the label chips are read-only. One window was
  left: a More whose read is out when a lock lands. This task already
  closes it, because `_readStamps` checks the lock after the read. So
  the two guard tests now take the one path that still reaches the
  guards: a note whose first read was refused (`_CouldNotOpen`). There
  More is live, and the sheet's Delete and Labels are what say the
  lock (`editor.md`, "Before the first draw").
  - "on a note whose first read was refused, the more sheet's Delete
    says the lock and trashes nothing"
  - "on a note whose first read was refused, the more sheet's Labels
    says the lock and opens no label sheet"

  With both guards replaced by `if (false)`, both went red: "Delete
  note?" was found, and "Label note" was found. The guards were
  restored. `B140` owns what Delete says before the first read; if it
  changes that, it rewrites the Delete test.
- New test for the window B139's reviewer found: "a More tap whose
  read was out when a lock landed opens no sheet over the lock's
  sentence". `_Gate` holds More's read, the lock lands elsewhere, then
  the gate is released. With the `_lockedAfterTheDraw` check in
  `_readStamps` replaced by `if (false)`, it went red: the sentence was
  not hit-testable, so the sheet covered it. "a More tap whose stamp
  read meets it…" went red with that mutation too. The check was
  restored.

Lead, review round 3: exit accept, 0 findings, no RFC; the reviewer re-ran the three mutations after the B139 rebase.
Lead: rebased onto main 7a9a5061 (clean, docs only since 327f6ab2): tip b01bcaf4; mobile gate re-run by the lead: format 0 changed, analyze clean, fvm flutter test +1803 passed.
