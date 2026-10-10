# B053 result — keep the notes on screen when a read of the list is refused

## Commit

Committed on `fix/B053-a-refused-refresh-blanks-the-list` as `eeeeff32`,
accepted as `d0b92e99` (the lead's rebase onto `d212fdda`, no conflict,
one line rewrapped; the suite run again, 2185 passed)
(base `4e846639`), with the lead's permission:

```text
fix(notes): keep the notes on screen when a read of the list is refused

When the core dropped the list's view, the recovery emptied the held
cards before the re-opened view had answered, so a refused or failed
redraw left an empty list. The screen also replaced the notes with the
trouble panel on every refused read, though the view still held them.

The recovery now keeps the cards and section ends until the re-opened
view answers. A refused read over held notes shows them, with the
sentence and Try again in a banner first in the scroll view, in the
sync banners' place and look; with nothing held, the panel stays.

Closes B053
```

Steps the lead's brief took over: the commit (made here), `roady task
start` and `roady task review` (not run; the lead sets the status).

## Summary

Two halves, as the plan drew them:

- **Notifier** (`open_notes_view.dart`): `_recoverFrom` no longer
  resets `_cards`, `_pinnedCount` and `_archiveStart` after re-opening.
  The recovery's whole-view redraw replaces every position it answers
  for; a refused redraw, a second `NoSuchView` or a core that is gone
  leaves the held cards and section ends as they were.
- **Screen** (`notes_list_screen.dart`, `trash_view.dart`, new
  `widgets/read_refused_banner.dart`): a trouble with cards held draws
  the list or the trash with `ReadRefusedBanner` first in its scroll
  view — `_sentenceFor`'s sentence and Try again calling
  `_view.retry()`, a `MaterialBanner` on `errorContainer`. In the list
  it sits above `SyncBanners`; in the trash above the window line. A
  trouble with no cards held still shows `TroublePanel`.

Where to look: `_body` and `_bannerFor` in `notes_list_screen.dart`;
the three removed lines in `_recoverFrom`.

## Acceptance Criteria

| Criterion | Evidence | Result |
| --- | --- | --- |
| Held cards and both section ends are not replaced until the re-opened view answers; a refused or failed recovery leaves them | `open_notes_view_test.dart`, group "a view the core dropped": *keeps its cards and both section ends when the re-opened view is refused* (4 cards, pinned 1, archived 1 kept; trouble `refused`), *keeps its cards when the re-opened view is dropped too*, *keeps its cards when the core is gone during the re-draw*, *holds its cards while the re-opened view is counted* (`WithholdingCore` holds view-2's count; old `v1` cards still held, `v2` after release). All four failed on the base notifier (`Actual: ()` / `Actual: <0>`), pass on the branch | pass |
| A refused read of the list or the trash with notes held shows them with the sentence and Try again above them; with none held, the panel as before | `notes_list_screen_test.dart`, group "a read of the list that is refused": *over notes held shows them, and says so above them*, *and its Try again draws the list and takes the banner down*, *with nothing held shows the panel, and not the empty account*. `trash_view_test.dart`: *a read refused over cards held shows them, and says so above the window line until Try again draws it*, *a read refused with nothing held shows the panel, and not an empty trash*. The "held" tests failed with the base `notes_list_screen.dart` and `trash_view.dart` put back (no `NoteCard`, no Try again button); the "nothing held" tests passed on the base too, as expected (the panel was what showed) | pass |
| A test drives a `NoSuchView` whose recovery is refused and asserts the cards are still there | the first test in the notifier row above | pass |
| `fvm flutter analyze` and `fvm flutter test` clean | analyze: "No issues found!"; test: "+2174: All tests passed!" | pass |

Plan claims beyond the criteria, all in the same files: a successful
recovery shows only what the re-opened view answered (every card
re-read, a view that shrank ends at its new count) and Try again after
a failed recovery draws the re-opened view and clears the trouble —
both pass on base and branch, guarding that dropping the reset changed
nothing else. The banner's Try again is found in the semantics tree as
a button named "Try again" with a tap action, and the list with the
banner up at font scale 2 throws no overflow (*names its Try again for
a screen reader, and fits at font scale 2*; fails on the base, where no
button exists).

## Frames (for the maintainer's veto of row 1)

Drawn from a throwaway widget test at the branch tip `eeeeff32`, with
the app's real light and dark themes, Roboto and the Material icons
loaded, on a 1080 × 2340 phone at 2.625:

- `<store>/tasks/B053-a-refused-refresh-blanks-the-list/artifacts-eeeeff32/list-light.png`
- `…/artifacts-eeeeff32/list-dark.png`
- `…/artifacts-eeeeff32/list-light-font-scale-2.png`
- `…/artifacts-eeeeff32/list-light-with-sync-banner.png` — this banner
  above a systemic-hold sync banner, the "two banners" risk
- `…/artifacts-eeeeff32/trash-light.png`
- `…/artifacts-eeeeff32/trash-dark.png`
- `…/artifacts-eeeeff32/trash-light-font-scale-2.png`

`artifacts-*/` is ignored by a `.gitignore` in the task directory. To
draw them again: copy `artifacts-eeeeff32/b053_frames_test.dart` to
`mobile/test/notes/list/`, run
`cd mobile && fvm flutter test test/notes/list/b053_frames_test.dart --update-goldens`,
then delete the copy. The black ring around the plus button is how the
test renderer draws the button's shadow, not part of this change.

## Changes

| File | What it does now |
| --- | --- |
| `mobile/lib/notes/list/open_notes_view.dart` | `_recoverFrom` keeps the held cards and section ends until the re-opened view's redraw answers; doc comments on it and on `NotesViewTrouble` say so |
| `mobile/lib/notes/list/notes_list_screen.dart` | `_body` shows the panel only for a trouble with no cards held; otherwise hands a `ReadRefusedBanner` to the list's scroll view or the trash |
| `mobile/lib/notes/list/trash_view.dart` | an optional `banner`, first in its scroll view |
| `mobile/lib/notes/list/widgets/read_refused_banner.dart` | new: the banner — sentence, a drawn icon, Try again |
| `mobile/test/notes/list/open_notes_view_test.dart` | the test's own `_Account` gains `refusingCountOf` and `goneOn`; six notifier tests |
| `mobile/test/notes/list/notes_list_screen_test.dart` | `_Account.refusingCount`; four screen tests |
| `mobile/test/notes/list/trash_view_test.dart` | `_Trash.refusingTrashCount`; two trash tests |
| `mobile/doc/architecture/notes-list.md` | the `NoSuchView` claim says the cards are kept; new section "A failed read leaves the notes on screen" |
| `mobile/doc/slices/list/list.md`, `meta.yml` | the banner in `widgets/`; the panel is for a failed read with no notes held |

Fixed in passing: `NotesViewTrouble`'s doc said "Three cases and no
fourth" over an enum of two.

## Tests

```text
cd mobile && fvm dart format .        2 test files reformatted, then clean
cd mobile && fvm flutter analyze      No issues found!
cd mobile && fvm flutter test         +2174: All tests passed!
cairn arch check                      no findings
```

No device step: the plan names none, and a refused read cannot be
provoked on a device without a fault.

## Documentation

Updated: `mobile/doc/architecture/notes-list.md` (the recovery claim,
and the new section on what a failed read shows), the list slice page
and its registry entry. No ADR, per the plan's row 5. Left alone:
`TroublePanel` and the labels, editor and devices screens, which keep
their panels.

## Follow-up

None filed. Noticed:

- While the banner is up, selection, the batch bar, drag and Empty
  trash act on the cards held, which may be out of date. Each action is
  its own command and a refusal says its own sentence; nothing assumes
  a trouble-free view. Recorded in `notes-list.md`.
- The sync banners are not drawn when a view is empty (`B190`); this
  banner has the same shape, since with nothing held the panel shows.
