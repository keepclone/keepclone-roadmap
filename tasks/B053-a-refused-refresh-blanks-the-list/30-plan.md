# B053 plan — keep the notes on screen when a read is refused

## Open to veto

| # | Default taken | Rejected alternative |
| --- | --- | --- |
| 1 | A refused read of the list or the trash while notes are held shows the notes, with the sentence and Try again in a banner first in the scroll view, in the sync banners' place and look; with no notes held, the panel as today. Every refused read of the list, not only the recovery. Why: the title placed in v2.1 says the notes stay on screen; the banner reuses a slot and a look the screen already has; Keep never hides notes on a failed refresh | (a) Fix the notifier only and keep the panel in place of the notes: nothing changes for the person, since the panel already covers every refused read. (b) A snackbar: it goes, Try again with it, and nothing says the list may be out of date |
| 2 | Drop the reset of `_cards`, `_pinnedCount`, `_archiveStart` in `_recoverFrom`; the recovery's whole-view redraw splices over what is held | Defer it: splice the recovery against an empty list and keep the old cards only for display. Needs a held-list parameter through `_redraw`, `_toFetch`, `_spliced`, and still splices against the old cards on the Try again after a failed recovery; it differs only in the count/window race, which `B054` owns |
| 3 | The pinned and archive section ends stay with the cards they describe | Reset them alone: sections drawn over cards they were not counted for |
| 4 | A recovery that ends with the core gone keeps the cards too | Treat it apart from a refusal: same `_stopWith` path, no reason to differ |
| 5 | No ADR; `notes-list.md` records the behaviour | An ADR on "a screen keeps its content under a failed read": it would bind the labels, editor and devices screens, which keep their panels |
| 6 | `ease` 7 → 5 for the screen half; `impact` stays 5 | Keep 7: AC 2 asks for a screen change the old score did not count |

A veto of row 1 after the frames are seen becomes a follow-up task,
not a reopening of this one.

## Analysis

`OpenNotesView` (`mobile/lib/notes/list/open_notes_view.dart`) holds the
list's cards. Name symbols, not lines: `B052` lands first and moves
them.

- `_recoverFrom` handles `NoSuchView` on a count or a window: re-opens
  under the recorded sort and filter, sets `_viewId`, then resets
  `_cards`, `_pinnedCount`, `_archiveStart`, then
  `_redraw(0.._beyondAnyLength, mayReopen: false)`.
- That redraw's `_toFetch` asks for `0..count` whatever is held, and
  `_spliced` rebuilds to the count with the fetched cards first. Held
  cards fill only positions the window did not answer, which happens
  only when the view shrank between count and window.
- If the redraw is refused or the core is gone, `_stopWith` notifies
  with the empty list. A rebuild of the screen during the redraw's
  awaits also shows the empty-account sentence.
- A refused re-open (`openView` itself refused) already keeps the
  cards: the reset comes after it.
- `notes_list_screen.dart` `_body`: `trouble != null` returns a
  `TroublePanel` before the list or `TrashView` is considered.
  `_sentenceFor` picks the sentence; `_view.retry()` is Try again.
- `_NotesScrollView` starts its slivers with `SyncBanners`, a sliver of
  `MaterialBanner`s (`mobile/lib/sync/widgets/`;
  `systemic_hold_banner.dart` is the look: `errorContainer`, an icon
  with a `semanticLabel`, one `TextButton`). `TrashView` starts with
  its window line.

## Implementation strategy

1. Remove the three resets from `_recoverFrom`. Nothing else in the
   recovery changes.
2. In `_body`, a trouble with cards held draws the list or the trash
   with a banner first in its scroll view: `_sentenceFor`'s sentence
   and a Try again calling `_view.retry()`, in the look of the sync
   banners. A trouble with no cards held keeps the panel. The banner
   is a small widget in the list slice; it does not go into
   `SyncBanners`, which is the sync slice's port. In the list it sits
   above `SyncBanners`.
3. Update the doc comments on `_recoverFrom` and `NotesViewTrouble`,
   and `mobile/doc/architecture/notes-list.md`: the paragraph
   "`NoSuchView` is not shown to anybody" says "redraw from scratch";
   add what a refused read shows while notes are held.
4. Draw frames for the maintainer's veto from a widget test: the list
   and the trash with notes held and the banner up, in light, dark and
   at font scale 2. Write them into `artifacts-<tip>/` in the task
   directory (`<tip>` is the short hash of the branch tip), with a
   `.gitignore` there if the files are not to be committed, and say
   in the result how to make them again.

## Files to modify

| File | Why |
| --- | --- |
| `mobile/lib/notes/list/open_notes_view.dart` | drop the reset; doc comments |
| `mobile/test/notes/list/open_notes_view_test.dart` | the notifier claims |
| `mobile/lib/notes/list/notes_list_screen.dart` | `_body`, and the banner |
| `mobile/lib/notes/list/trash_view.dart` | room for the banner first in its scroll view |
| `mobile/test/notes/list/notes_list_screen_test.dart`, `trash_view_test.dart` | the screen claims |
| `mobile/doc/architecture/notes-list.md` | the recovery paragraph; the banner |

## Task checklist

1. Check the assumptions below against the tree, after `B052`.
2. Write the tests; see the notifier and screen ones fail on the
   current code.
3. Change `open_notes_view.dart`.
4. Change the screen and the trash view.
5. Update the doc comments and `notes-list.md`.
6. Draw the frames.
7. Run the product checks.

Claims each test must prove:

- A `NoSuchView` whose recovery redraw is refused leaves the cards,
  `pinnedCount` and `archivedCount` as they were, and `trouble` is
  `refused`.
- While the re-opened view's count is in flight, `cards` still holds
  the dropped view's cards.
- A recovery that succeeds shows only what the re-opened view
  answered: every card re-read, and a view that shrank across the drop
  ends at its new count.
- Try again after a failed recovery draws the re-opened view and
  clears the trouble.
- A refused read with notes held shows the notes and the sentence with
  Try again; Try again redraws and the banner goes.
- A refused read with nothing held shows the panel, as today, and not
  the empty-account sentence.
- The same two in the trash, with the trash's sentence.
- The banner's Try again is reachable by its name in the accessibility
  tree, and the banner does not overflow at font scale 2.

## Boundaries

- `_spliced`, its short-list `break` and its comment belong to
  `B054`. After this task a recovery's short window is filled from the
  held cards, like every other draw's; making a short splice draw
  again is `B054`'s.
- `B052`'s gate stays as it lands: `open`, `_drain`, `_followed`,
  `resume`, `retry`, pause semantics. `_redraw`, `_toFetch` and the
  generation check keep their behaviour.
- `showAnother` keeps clearing the cards: another view's cards must
  not stand under the new one's title.
- `_recoverFrom` keeps its order: re-open, generation check, set the
  id, redraw with `mayReopen: false`.
- `SyncBanners` and everything under `mobile/lib/sync/` stay as they
  are. `TroublePanel` (`mobile/lib/shared/`) stays as it is; the
  labels, editor and devices screens are not touched.
- The sentences stay `_sentenceFor`'s; no new wording for a refusal.
- `test/support/` (`FakeCoreClient`, `WithholdingCore`) is shared;
  extend a test's own `_Account` instead.
- No new dependency.

## Definition of done

Product checks (`doc/toolbox.md`):

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

No phone step: a refused read cannot be provoked on a device without a
fault. Widget tests carry the claims; the frames carry the look.

Assumptions about the tree:

- `B052` has landed; `_recoverFrom` and its reset are as on main
  `17dc452d`.
- The reset in `_recoverFrom` is the only place outside `showAnother`
  that empties `_cards`.
- The `_Account` fake in `open_notes_view_test.dart` can refuse the
  re-opened view's count (`refusingEverythingBut`,
  `refusingCountWith`); a held answer needs `WithholdingCore`.
- Nothing in `mobile/test/` asserts that a refused list read with
  notes held shows `TroublePanel`.
- `U015` and `F154` do not touch these files.

## Risks

- **Old cards in a recovery's short window.** If the view shrank
  between the re-opened count and window, positions past the window
  show the cards the person already saw until the core's range for
  that move is drawn. Same as any other draw; `B054`'s to improve.
- **A selection under the banner.** The screen prunes the selection to
  the held cards on every notify, so a selection now survives a
  refused read, and its actions go to a core that may refuse them.
  Each says its own sentence; check no action assumes a trouble-free
  view.
- **The banner and the empty sentence.** A trouble with zero cards
  must still reach the panel, not "no notes" with a banner.
- **Two banners at once.** A sync banner and this one can stand
  together; the frames should show whether the order reads.
