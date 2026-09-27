# T071 — result

## Commit

Committed on `refactor/T071-pause-list-under-sync-screen` (base
`44dc3fab`), three commits:

```text
9f520d6a refactor(sync): push the sync screen and the copy review through the host's run
ca6cc0c6 test(notes): hold the list paused under every route its sync surfaces push
4910e699 doc(notes): say the list is paused under the routes its sync surfaces push

         Closes T071
```

## Summary

The three pushes that escaped the list's pause — the indicator and the
systemic-hold banner opening the sync screen, the copy notice opening
the copy review — now go through a run the host hands them. The sync
slice declares the type (`RunCovered`, its own file); the list passes
`_runCovered`, which is `_covered` plus the list's "could not be
opened" sentence, and `_pushAndDrainOnReturn` now delegates to it. So
under those routes, and under an editor opened from the sync screen,
the list asks the core nothing on `ViewChanged`, holds back
`LabelsChanged`, and drains once on return. The run is a required
argument, so a host cannot silently lose the pause. Every default of
the plan's veto table was taken as written.

## Changes

```yaml
mobile/lib/sync/widgets/run_covered.dart:   new; the typedef and its contract
mobile/lib/sync/widgets/sync_status_action.dart: required runCovered; _open pushes through it
mobile/lib/sync/widgets/sync_banners.dart:  required runCovered, handed to the two banners that push
mobile/lib/sync/widgets/systemic_hold_banner.dart: required runCovered; "See what is held" pushes through it
mobile/lib/sync/widgets/copy_notice_banner.dart: required runCovered; "Review" pushes through it
mobile/lib/notes/list/notes_list_screen.dart: _runCovered; _pushAndDrainOnReturn delegates; handed to _ListAppBar, TrashAppBar, _NotesScrollView
mobile/lib/notes/list/trash_view.dart:      TrashAppBar takes and passes runCovered
mobile/test/notes/list/notes_list_under_sync_test.dart: new; the list's seven claims over a fake that refuses unopened views and notes
mobile/test/sync/covering_run.dart:         new; CoveringRun and justRun, shared by the sync tests and the editor test
mobile/test/sync/{sync_status_action,sync_banners,copy_notice,sync_running}_test.dart: construct with a run; three new claims that each push lasts as long as the run
mobile/test/notes/editor/note_purged_elsewhere_test.dart: its SyncBanners gets justRun
mobile/doc/slices/list/meta.yml:            run_covered.dart in the sync edge's via; why reworded
```

Untouched, per the Boundaries: `OpenNotesView`, `row_card.dart`,
`sync_screen.dart`, the app slice, core, messages, bindings, the drag's
and batch's pauses, `_covered`'s counting.

## Tests

- `fvm flutter test`: 1666 at the base, 1676 after, all green.
- The seven list claims fail with the pause taken out of `_runCovered`
  (the base's behaviour; counts in `40-log.md`) and pass with it.
- `fvm flutter analyze` clean; `fvm dart format .` clean; `cairn arch
  check` unchanged from the base (10 core `unused` notices).
- Device (`emulator-5554`, debug x86_64 APK of the branch): offline note
  with an un-uploaded picture, sync screen from the indicator, Open
  note, typed a line, back, back — the card showed the line the moment
  the list was visible; no flutter exception in logcat. Frames under
  `screenshots/T071-ca6cc0c6/`. Emulator restored to the dcb097b APK.
- Not walked on the device: the systemic-hold banner and the copy
  notice (neither state was present on the account); both are covered
  by the widget tests.

## Documentation

- `mobile/doc/architecture/notes-list.md`: a paragraph under "The list
  pauses while another route is on top" on the sync surfaces' routes;
  the `LabelsChanged` paragraph names them among the covered routes.
- `mobile/doc/architecture/sync.md`: "Where each surface is" says the
  surfaces take the host's run and why it is required; the "not paused"
  sentence under the too-large section now says the list stays paused
  and why the editor needs nothing of its own.
- `mobile/doc/slices/list/list.md`, `meta.yml`, `mobile/doc/slices/sync/sync.md`:
  the `const` claims gone; the run named as part of the edge.

## Follow-up

- **The plan's last gate line cannot fail**: the sentence it greps for
  is wrapped across two lines in `sync.md`, so it answered nothing at
  the base too (`40-log.md`).
- Device "offline" for this stack needs the `adb reverse` removed as
  well as wifi and data; the plan's device step did not say so.
