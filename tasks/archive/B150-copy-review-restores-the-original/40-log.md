# Log

## Execution, 2026-10-07

Branch `fix/B150-copy-review-restores-the-original`, cut from `a9ad5609`
(main's tip, B125 and B134 landed) on the lead's brief, not from `main`.

Assumptions checked against the tree before the first edit:

```yaml
CoreNotes.restore is the only Restore sender this screen needs:
  held. mobile/lib/core/core_notes.dart:38; the screen already sends it
  for the copy's undo
analysis line numbers (read at 484bc7cb):
  held, shifted by a line or two after B125. _onEvent 99-107,
  _finish 285-312, _aloneBecause 390-395, Got it 419-425
_World answers Restore with Done or refusingRestore, changing no note:
  held; changed by this task (below)
core Restore = write TrashedAt None, NoSuchNote for a note not held:
  held. application.rs:379-381 calls write_meta
  (application/notes.rs:37), which answers the account's
  set_note_meta; a Restore of a note out of the trash is Done
```

The plan's V4 says "after back, as B124's V3". B124's plan has the
after-back rule at V6 ("a refusal after back is said on the page
beneath"); its V3 is about the core module. Took V6's rule: the
restore's handler reads the messenger before the await and says a
refusal there when the screen has gone.

The fake now restores: `Restore` of a held note clears its `trashedAt`,
and of a note not held answers `NoSuchNote`, as the core does. The
purged-note test relies on that refusal rather than on `refusingRestore`,
so the fake refuses what the core refuses there.

The restore handler is its own method, not `_finish`: `_finish` pops on
success and is where B123 and B124 change things, so keeping out of it
keeps the merge with them textual.

## Rebase onto B123 (08302a20), on the lead's request

`git rebase 08302a20` applied cleanly: no textual conflict in
`copy_review_screen.dart`, `copy_notice_test.dart` or `sync.md`. Both
stand: B123's `NoSuchNotice` close lives in `_finish` and
`_acknowledgeUnlessGone`, which the restore handler does not use. B123's
`sync.md` paragraph says `NoSuchNotice` "from any way out" closes the
review; `Restore` does not touch the notice and never answers that, so
one sentence saying so was added to this task's restore paragraph.

The plan's V4 cited "B124's V3"; corrected to V6 at the lead's request.

Lead, review round 1: exit back, 1 finding (the "never beside a live note" claim cannot fail: find.text skips offstage widgets, so a button below the fold passes findsNothing), no RFC; the reviewer ran its own mutations and checked the fake against the core. Nit: sync.md:432 is 87 columns.

## Review round 1

- Finding 1, fixed. Every claim that the Restore button is not drawn
  now uses `find.text(restoreTheNoteLabel, skipOffstage: false)`: the
  after-restore test, the purged-note test, the gone-note test and the
  live-note test (four places, one claim). The reviewer's mutation, the
  button drawn under the three outcomes, now fails two tests ("+1792
  -2: Some tests failed."): the after-restore test and the live-note
  test, each with "Found 1 widget with text "Restore the note"".
  Reverted.
- Nit, fixed. The line at sync.md:432 was long because of this task's
  own rewrap; that paragraph, and the one beginning "The screen closes
  on each of the first four", which had the same fault, are rewrapped
  to 72 columns.
- Rebased onto `d33105ec` with no conflict; tip `d3be564d`.

Lead, review round 2: exit accept, 0 findings, no RFC. Rebased by the lead onto main 32f04583 (clean, no mobile file on main since): tip 5f247661; mobile gate re-run by the lead: format 0 changed, analyze clean, fvm flutter test +1794 passed.
