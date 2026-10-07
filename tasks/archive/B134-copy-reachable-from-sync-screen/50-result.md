# Result — B134

## Commit

Tip 4120dd56 on e0c09c62; rebased by the lead onto main 07a4b0fd as a9ad5609.

```text
fix(sync): lead from the sync screen to the copy of a note deleted elsewhere

An editor opened from a card on the sync screen closes back onto that
screen when its note is deleted for good on another device. The sync
screen drew no copy banner, so the person read that the note was
deleted and saw no way to the copy of what they had typed; the way was
on the notes list, one back press away, unannounced.

The sync screen now draws the list's copy banner at its top whenever a
notice stands, and runs the review through the run of the host that
pushed it, so the list stays paused beneath both. The editor still
knows nothing of sync.

Closes B134
```

Committed on `fix/B134-copy-reachable-from-sync-screen` by this session,
with the maintainer's permission passed on by the v2.1 lead.

## Summary

`SyncScreen` takes a required `runCovered` from whoever pushes it (the
indicator, the systemic-hold banner) and draws `CopyNoticeBanner` as its
first sliver. The banner is reused unchanged: it shows the first
notice, Review pushes the copy review through the run it is handed, Not
now hides it for this run and tells the core nothing. The screen
already redraws on every presence change, so a notice raised while it
is up shows at once.

Under the lead, these steps of the skill were taken over: no
`roady task start` or `roady task review` (the task is in-progress on
the board and the lead moves it); the log and this result are left
uncommitted in the store; the code is committed by this session.

## Acceptance Criteria

```yaml
editor opened from "Open note", closed by a purge keeping a
  DeletedElsewhere copy, lands on a sync screen with the copy banner,
  and Review opens the copy review:
    test: note_purged_elsewhere_test "a pass that purged a note opened
      from the sync screen closes the editor onto that screen, which
      leads to the copy through the list's run" - drives the list's
      real SyncStatusAction, the real SyncScreen, its "Open note", the
      real editor; the notice is raised after the screen is open
    fails without the change: yes, with the banner sliver removed
sync screen shows the banner whenever a notice stands, none when none
  does; Not now hides it for this run:
    tests: sync_screen_test group "the copy banner the list draws" -
      shown at the top above the summary; none without a notice;
      raised while the screen is up; Not now hides it and sends no
      AcknowledgeNotice; Review goes through the run the screen was
      handed and the run lasts while the review is up
    fails without the change: 4 of 5 fail with the sliver removed; the
      "no banner" case passes either way, as a negative case must
    run wiring: both run tests fail when the banner is handed a bare
      run instead of the screen's (purge test counts 2 runs: the sync
      screen, then the review)
the editor still reaches nothing of sync:
    grep for imports of sync/ under mobile/lib/notes/editor finds none;
    git diff e0c09c62 on mobile/lib/notes is empty; cairn arch check:
    no findings
the two docs say the sync screen draws the copy banner and runs the
  review through the host's run:
    mobile/doc/architecture/sync.md - tree gains the banner under
      SyncScreen; one paragraph after the RunCovered one
    mobile/doc/slices/sync/sync.md - one sentence in its edges section
mobile gate clean: see Tests
```

## Changes

```yaml
mobile/lib/sync/sync_screen.dart: required runCovered; first sliver is
  CopyNoticeBanner; class comment says why the banner is here
mobile/lib/sync/widgets/sync_status_action.dart: hands its run on
mobile/lib/sync/widgets/systemic_hold_banner.dart: hands its run on
mobile/test/sync/sync_screen_test.dart: _World answers Notices and
  takes a run; five banner tests
mobile/test/notes/editor/note_purged_elsewhere_test.dart: _World takes
  a status and answers HeldRows; _List has the indicator and a run;
  the sync-screen purge test
mobile/doc/architecture/sync.md: tree line and one paragraph
mobile/doc/slices/sync/sync.md: one sentence
```

## Tests

```yaml
fvm dart format .:     0 changed
fvm flutter analyze:   No issues found
fvm flutter test:      +1766, All tests passed!
cairn arch check:      no findings
```

## Device check

None required by the plan: the widget test drives the real sync screen
and editor. Optional for the maintainer's phone batch, open: as `B119`'s
"1_copy", with note N opened from its card on the sync screen.

## Documentation

Updated the two docs above, kept small so `B125`'s edits to
`mobile/doc/architecture/sync.md` rebase cleanly. Left alone:
`mobile/doc/architecture/editor.md` ("says ... over what is
underneath" stays true).

## Noticed

- `CopyNoticeBanner`'s class comment opens "What explains the duplicate
  at the top of the notes list"; it is now drawn on the sync screen as
  well. The file is outside this task's Boundaries.

## Follow-up

None.
