# Log — B134

Executed under the v2.1 lead, on `fix/B134-copy-reachable-from-sync-screen`
cut from e0c09c62. The plan's four veto rows are the lead's decision
(2026-10-07), taken as written.

## Assumptions

```yaml
SyncScreen constructed only in sync_status_action.dart,
  systemic_hold_banner.dart and once in sync_screen_test.dart:
  held - grep for "SyncScreen(" finds those three and the constructor
CopyNoticeBanner draws only from the presence and the run it is handed:
  held - its build reads presence.notices, Theme and Navigator.of(context)
  only; CopyReviewScreen is handed the presence too
note_purged_elsewhere_test.dart's _World raises the purge and the
  notice with any route on top: held - raisePass raises on the fake
  core's stream, which SyncRunning under the list hears whatever is
  pushed above it
```

Also checked: the list's run nests. A review pushed from the sync screen
runs inside the run that pushed the sync screen; `OpenNotesView` counts
pauses and `_covered` counts covers, so the inner run's end does not
resume the list while the sync screen is still up.

## The tests fail without the change

```yaml
banner sliver removed: 5 fail - the purge test and 4 of the 5 sync
  screen banner tests; "with no copy kept there is no banner" passes
  either way, as a negative case must
banner handed a bare run instead of the screen's: 2 fail - the purge
  test (runs 1, not 2) and the sync screen's Review run test
```

`note_purged_elsewhere_test.dart`'s `_World` now answers `HeldRows`
with empty lists: the sync screen asks for them, and the fake's default
`Done` is not a held-rows reply.

Lead, review round 1: exit accept, 0 findings, no RFC; the reviewer ran its own mutations and read ADR-0032 (no sentence contradicted). Nits from the review: copy_notice_banner.dart class comment still says "at the top of the notes list" (outside the Boundaries); one short line in the slice page. Rebased by the lead onto main 07a4b0fd (clean): tip a9ad5609; mobile gate re-run by the lead: format 0 changed, analyze clean, fvm flutter test +1782 passed, arch check clean.
