# Plan — B134

## Open to veto

| Default | Why | Alternative |
| --- | --- | --- |
| The sync screen draws `CopyNoticeBanner`, whenever a notice stands | Leaves the editor ignorant of sync (`B119`'s line); a kept copy is a sync outcome, so the screen about sync is a natural place to say it; one widget, already tested on the list | (b) an editor opened there closes to the list: the editor or the button must learn why it closed, and the person loses their place. (c) a sentence naming the list: the editor does not know whether a copy was kept |
| At the top, above the summary, as the list's first sliver | Same place as on the list; the copy is the one thing on the screen the person can act on at once | Below the summary, or inside "What is set aside": quieter, but under the fold on a long screen |
| `SyncScreen` takes a required `RunCovered` from whoever pushes it (the indicator, the systemic-hold banner) and hands it to the banner | The banner already requires one; the host then says a review that could not open, and the list stays paused under the review as under the sync screen | A pass-through run inside the sync screen: a review that could not open says nothing |
| Tests extend `note_purged_elsewhere_test.dart` (the purge) and `sync_screen_test.dart` (the banner alone) | Both have the fakes; `T063` is merging holding fakes, not multiplying them | A new test file with its own purging fake |

## Analysis

```yaml
mobile/lib/sync/sync_screen.dart (e0c09c62): a pushed route handed
  the presence; listens to it and redraws; slivers: summary, pictures
  waiting, set aside. No banner, no RunCovered.
mobile/lib/sync/widgets/copy_notice_banner.dart: draws the first
  presence.notices entry; Review pushes CopyReviewScreen through the
  RunCovered it is handed; Not now is presence.hide, this run only
mobile/lib/sync/widgets/sync_banners.dart: the list's sliver; reads
  the presence from context (absent on a pushed route) and holds the
  systemic-hold banner, which pushes a sync screen - so not reusable
  on the sync screen itself
mobile/lib/sync/widgets/sync_status_action.dart:73-79 and
  systemic_hold_banner.dart:66-72: the two pushes of SyncScreen, each
  through its own runCovered
mobile/lib/sync/widgets/row_card.dart:44-74 OpenNoteButton: the
  sync screen's way into the editor (too-large and not-uploaded cards)
mobile/lib/notes/editor/note_editor_screen.dart:270-284 _closeOnceGone:
  pops to the route under the editor and says the sentence on the
  root messenger
presence.notices stays current while the sync screen is up:
  SyncRunning, under the list, still hears NoticeRaised
```

## Implementation Strategy

`SyncScreen` gains a required `runCovered`. Its scroll view gets a
first sliver holding `CopyNoticeBanner(presence:, runCovered:)`. The
two places that push `SyncScreen` hand their own run on. The screen
already redraws on every presence change, so the banner appears when
the notice is raised and goes when it ends or is hidden.

Rejected on the way: `SyncBanners` on the sync screen (see Analysis);
a banner only after an editor close (the screen would need to know
why the editor closed); a change to `OpenNoteButton` (it is not where
the gap is).

## Files to Modify

```yaml
mobile/lib/sync/sync_screen.dart: runCovered field; the banner sliver;
  the class comment names the copy banner
mobile/lib/sync/widgets/sync_status_action.dart: hands its run on
mobile/lib/sync/widgets/systemic_hold_banner.dart: hands its run on
mobile/test/sync/sync_screen_test.dart: the one construction site;
  banner tests
mobile/test/notes/editor/note_purged_elsewhere_test.dart: the editor
  opened from the sync screen, closed by the purge
mobile/doc/architecture/sync.md: the tree (252-264) and the
  RunCovered paragraph (280-288) - the sync screen hosts the copy
  banner and runs the review through the run it was handed
mobile/doc/slices/sync/sync.md: the same, where it lists the pushes
  that go through the host's run
```

## Task Checklist

1. Check the assumptions under Definition of done.
2. Wire `runCovered` through, then add the banner sliver.
3. Tests, each a claim to prove:
   - an editor opened from the sync screen's "Open note", closed by a
     purge that kept a `DeletedElsewhere` copy, leaves the sync
     screen on top with "This note was deleted forever." and the
     copy banner; Review opens `CopyReviewScreen`.
   - a sync screen with a notice standing shows the banner; with none
     it shows none.
   - Not now on the sync screen hides the banner and tells the core
     nothing.
   - the review is pushed through the run the sync screen was handed.
   - each fails with the banner sliver removed (say so in the log).
4. The two docs.
5. The gate.

## Boundaries

- Do not touch the editor: `note_editor_screen.dart`,
  `open_note_editor.dart`, `say_why_disabled.dart`. It must still
  import nothing under `lib/sync/` (`mobile/doc/slices/editor/`).
- Do not touch `OpenNoteButton`, `CopyNoticeBanner`, `SyncPresence`,
  `SyncRunning` or `SyncBanners`: the banner is reused as it is, and
  a change there changes the list too.
- Do not touch `copy_review_screen.dart` or `copy_words.dart`:
  `B123`, `B124`, `B125` and `B150` change them.
- Do not touch `_Summary`, the picture lines, `_SyncNowButton` or
  `sync_words.dart`: `F153` (and `B114`) own them. Keep this task's
  edit to `sync_screen.dart` to the constructor and one sliver, so
  whichever of `F153` and this lands second has a small rebase.
- Nothing on the sync screen acknowledges a notice (`ADR-0027`:
  dismissing must not destroy the record that the copy is a copy).
- Mobile only: no core, message or bindings change is needed.

## Definition of done

Product checks (`doc/toolbox.md`), from `mobile/`:

```bash
fvm dart format .
fvm flutter analyze
fvm flutter test
```

and `cairn arch check` from the root. No device step is required: the
widget test drives the real sync screen and editor. For the
maintainer's phone batch, optionally: as `B119`'s "1_copy", but with
note N opened from a card on the sync screen.

Assumptions about the tree, to check before the first edit:

- `SyncScreen` is constructed in `sync_status_action.dart`,
  `systemic_hold_banner.dart` and once in `sync_screen_test.dart`,
  and nowhere else.
- `CopyNoticeBanner` draws only from the presence and the run it is
  handed; nothing in it reads the context for sync.
- `note_purged_elsewhere_test.dart`'s `_World` can raise the purge
  and the notice with any route on top.

## Risks

- The banner drawn but not redrawn when the notice arrives while the
  sync screen is up; the purge test, where the notice is raised after
  the screen is open, is what shows it.
- `F153` lands first and reshapes `sync_screen.dart`; the banner
  sliver goes on top of whatever it built.
