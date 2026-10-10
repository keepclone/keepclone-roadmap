# Result — U015

## Commit

Committed on `fix/U015-sync-failure-escalation` in the slot
`{keepclone}/agent2`, rebased onto main `17dc452d` with
no conflict, tip `a97739c6`, with the maintainer's permission passed on
by the lead. Two commits: `59f91f90` (was `38768846`) carries the
change and the `Closes U015` footer; `a97739c6` (was `0beadb7b`, with
the reviewer's noticed pronoun fix folded in) answers review round 1
and names the task in its body without a keyword. The gates below were
run at the round 1 tip; all were run once more at `a97739c6`, after the
rebase (40-log.md, the last executor line):

```text
fix(sync): let a sync that keeps failing climb, and say what is at risk

The ladder counted from the last pull that drained, and a pass pulls
before it pushes. A push the server refused on every pass, a fault on
this phone after the pull, or a picture refused on every pass left the
icon grey for good over "The last sync failed", so edits sat on one
phone unnoticed.

The windows now count from the last successful sync, kept on disk:
when a record pass and a transfer both last completed. Past a day,
online, the core names what is at risk and the shell words it, with
"report it" where the person cannot fix the cause. A full phone is told
apart from a damaged database and gets its own remedy. Under the
headline a failing phone shows its last successful sync and last try;
"Nothing is waiting to go out" is gone, and the inbound line shows only
when the download failed. ADR-0032 carries the 2026-10-10 revision
(RFC013, option a).

Closes U015
```

```text
fix(sync): count only a sync that reached the server as successful

An exit flush that skipped its pull and had nothing to send ended
completed without a request, and that moved the last successful sync.
So every trip to the background cleared amber and red for a phone with
nothing owed: an offline phone, or one whose download kept failing.

Such a flush now leaves the record pass's ending as it was, and a
transfer's end never moves the instant, since one with nothing to send
asks the server nothing. ADR-0032's revision keeps to RFC013's words;
the lead's defaults stay in the component docs.

Part of U015.
```

Steps the lead's brief took over: the status changes (`roady task
start`, `roady task review`) and the store commit are the lead's; the
commit in keepclone was made here.

## Summary

The core gains one instant, `last_successful_sync_at` (a device `meta`
row). It moves only on a pass that reached the server (V1 as the lead
amended it): a record pass, or an exit flush whose pull drained or that
sent rows the server took, ends completed while the transfer's last
ending is completed with no upload refused. A flush that skipped its
pull and sent nothing leaves the record pass's ending as it was; a
transfer's end never stamps. `is_stale`, `is_stuck` and `next_status_change_at` count
from it, else from `watching_since`. A failed ending now keeps its
cause: the server, this device, or this device's storage full
(`StorageError::DeviceFull`, read from SQLite's `SQLITE_FULL` before the
error becomes text). From that the status derives `at_risk`
(`Outbound | Inbound | ThisDevice`, only past a day, online, failed, with
`SyncNow` the remedy), `Remedy::FreeDeviceStorage` (ranked after
`UpdateTheApp` and `FreeSpace`, before `Report`; V6) and
`last_pull_failed` (from the engine's new `PassMoved::drained`). The
schedule gains `last_tried_at` (V4). The shell words `at_risk`, says
"This phone is out of storage…" for the new remedy, counts "Not synced
since" from the same instant (V3), says "yet" where there is none (V7),
and below the headline shows "Last synced" on a healthy phone and "Last
successful sync" and "Last tried" on any other; the outbound line says
nothing when nothing is owed, and the inbound line shows only when the
download failed and the headline is not the inbound one.

Where to look first: `application/status.rs` (`ladder_since`,
`at_risk_of`, `remedy_of`), `application/sync.rs` (`Cause`, `synced`,
`stamp_a_successful_sync`), `mobile/lib/sync/sync_words.dart`.

## Acceptance Criteria

```yaml
1 push answered 5xx, 429, unread status; calm, warn, alarm; back to calm:
  pass. application_sync.rs
  a_push_the_server_keeps_refusing_climbs_the_ladder_from_the_last_success
  (500, 429, 418 in turn: Calm with at_risk none before a day, Warn and
  Outbound after a day while last_synced_at is that pass's drained pull
  and last_pull_failed false, Alarm and Outbound after a week) and
  a_push_that_works_again_brings_the_ladder_back_to_calm. Can fail: with
  the ladder counted from last_pull_at again (a temporary edit, reverted),
  these two and the picture test fail; the rest pass.
2 a picture refused on every pass climbs the same ladder, same headline:
  pass. a_picture_refused_on_every_pass_climbs_the_same_ladder (record
  passes Completed, every upload answered 400): Calm, Warn+Outbound,
  Alarm+Outbound. Fails under the same mutation.
3 nothing owed: failing pull says inbound; fault here says this phone:
  pass. a_pull_that_keeps_failing_with_nothing_owed_says_nothing_comes_in
  (every request 500: Warn, Inbound, last_pull_failed) and
  a_fault_on_this_phone_with_nothing_owed_says_sync_has_not_finished_here
  (the storage-fault trigger on sync_cursor: Warn, ThisDevice, SyncNow).
  The words: sync_words_test "each headline at risk says what, since
  when, and to report it". Through a trip to the background too:
  a_download_failing_for_two_days_stays_amber_through_a_background
  (Warn and Inbound before the flush, after it, and after the next
  pass). Can fail: with a flush counted as an ending whatever it asked
  the server (the round 1 tip's behaviour, a temporary edit, reverted)
  it and the offline test below fail, 123 others pass.
4 full disk says out of storage from that pass, by the ladder; other
  faults here say "report it":
  pass, in pieces (a full disk cannot be made through the application
  in a host test, 40-log.md says why). storage.rs
  sqlites_full_disk_reads_as_the_device_being_full fills a real SQLite
  file with max_page_count and converts the SQLITE_FULL error;
  any_other_refusal_of_the_database_stays_a_database_refusal. sync.rs
  a_full_disk_is_its_own_cause_in_either_slot,
  a_damaged_database_is_a_fault_here_and_not_a_full_disk. status.rs
  a_full_device_ranks_after_the_app_and_the_account_and_before_a_report,
  a_full_device_is_calm_before_a_day_and_warns_after, and
  no_headline_is_at_risk_outside_a_failing_online_stale_sync. Words:
  "a full phone names its own fix from the first pass, with no report".
  The other fault: AC 3's ThisDevice test (remedy SyncNow, so its
  sentence carries "report it").
5 offline and a slow link keep "Not synced since …", never "report it":
  pass. an_unreachable_server_names_no_headline_at_risk (Alarm,
  at_risk none, is_offline); sync_words_test "offline never asks for a
  report, however long it lasts". A slow link ends Unreachable in the
  engine, so it takes the same path. Offline with nothing owed stays
  red through a background:
  an_offline_phone_with_nothing_owed_stays_red_through_a_background
  (Blocked, Alarm, at_risk none and is_offline before the flush, after
  it and after the next pass; fails under the mutation above). A
  transfer that asks nothing moves nothing:
  a_transfer_alone_does_not_move_the_last_successful_sync.
6 the last successful sync survives a restart of the core:
  pass. the_last_successful_sync_survives_reopening_the_account (stale at
  once a day later, schedule names the week);
  a_record_pass_alone_after_a_start_is_not_a_successful_sync.
7 the core names the headline; the shell derives none:
  pass. at_risk is on Status; sync_words.dart switches on remedy,
  at_risk, isStale and isOffline and compares no two instants
  (grep for lastSuccessfulSyncTime in mobile/lib: read only to word a
  time).
8 screen lines: healthy "Last synced" alone, never "Nothing is waiting
  to go out"; failing "Last successful sync" and "Last tried"; inbound
  line rule:
  pass. sync_screen_test group "the times under the headline (RFC013)"
  (four tests); sync_words_test "the times under the headline" and the
  inbound tests ("a failing device whose download worked is told
  nothing…", "the headline that already says nothing comes in is not
  said twice"). Frames below.
9 ADR-0032 revision; application-api.md and mobile sync.md say what the
  code does:
  pass. ADR-0032 revised: adds 2026-10-10; §1 names the full phone's
  remedy; §2's staleness sentence counts from the last successful sync;
  the blocked row of "What the user sees"; a dated revision entry in
  RFC013's words only (no rank of the full phone, no schedule, no
  "counted from the same instant", no V1 detail). The lead's defaults
  are in the component docs as what the code does. application-api.md:
  the schedule's last_tried_at, the status facts, the cause on a
  refusal, last_pull_failed, the ladder's instant (only a pass that
  reached the server moves it; a flush that asked nothing is no
  ending; a transfer never stamps), at_risk, "Last synced" read for the
  healthy line and the inbound line's time, and the trap "The pull
  runs before the push, so the pull's time cannot measure an outbound
  failure". mobile sync.md: a section with the sentences, their order
  and the lines. cairn arch check and cairn adr check: no findings.
```

## Changes

```yaml
core/crates/keepclone-sync/src/status.rs, pass.rs: PassMoved::drained,
  set where the pull writes last_pull_at
core/crates/keepclone-core/src/storage.rs: StorageError::DeviceFull from
  SQLITE_FULL; two unit tests
core/crates/keepclone-core/src/account.rs: PassMoved::drained restated
core/crates/keepclone-core/src/application/messages.rs: Status
  last_successful_sync_at, last_pull_failed, at_risk; AtRisk;
  Remedy::FreeDeviceStorage; Schedule::last_tried_at
core/crates/keepclone-core/src/application/sync.rs: Cause on a refused
  ending, synced(), device_full(), failed_on_this_device(),
  last_tried_at and last_pull_failed state, the stamp, the flush
core/crates/keepclone-core/src/application/record.rs, transfer.rs: the
  try's start, the pull's end, the stamp after a record pass's ending
  (a transfer's end never stamps)
core/crates/keepclone-core/src/application/status.rs: the ladder's
  instant, the full-device rung, at_risk_of; unit tests
core/crates/keepclone-core/src/application.rs: re-exports AtRisk
core/crates/keepclone-core/tests/application_sync.rs: thirteen host
  tests
core/bindings/flutter/src/api.rs: DeviceFull folds into Database on
  opening; third_party stub for AtRisk; generated code on both sides
mobile/lib/core/core_times.dart: lastSuccessfulSyncTime, lastTriedTime
mobile/lib/sync/sync_words.dart: the sentences, the lines' words, the
  outbound and inbound rules
mobile/lib/sync/sync_screen.dart: one schedule reader for the countdown
  and "Last tried"; the lines under the headline
mobile/test: status_fixture, core_times_test, sync_words_test,
  sync_screen_test
docs: ADR-0032, core application-api.md and sync.md, mobile sync.md
  and slices/core/core.md
store (uncommitted, for the lead): RFC013 becomes_artifact: [ADR-0032]
```

## Tests

```yaml
cd core && cargo fmt --check:                    clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test --no-fail-fast:            1813 passed, 0 failed,
                                                 59 ignored (23 new:
                                                 13 host, 10 unit), at
                                                 0beadb7b
flutter_rust_bridge_codegen generate:            at 0beadb7b run twice,
                                                 equal by md5 (a Dart
                                                 doc comment moved);
                                                 "randomly pick one"
                                                 check prints nothing
cd core && cargo build -p keepclone-flutter:     built (at 0beadb7b too)
cd mobile/packages/keepclone_core && fvm flutter test: 20 passed (at
                                                 38768846; round 1
                                                 changed no type)
cd mobile && fvm dart format .:                  0 changed
cd mobile && fvm flutter analyze:                no issues
cd mobile && fvm flutter test:                   2156 passed (2140 on
                                                 the base: 6 failed on
                                                 the first run, each
                                                 an old sentence, now
                                                 updated; 16 new)
cairn arch check, cairn adr check:               no findings
(format, analyze and flutter test: the same at 0beadb7b)
not run (plan): backend suite, wasm build, tool/measure, a device
```

## Device check

Not run here (no emulator held). On a phone against a stack whose push
answers 500: the sync screen reads "The last sync failed. Trying again
shortly." with "Last successful sync …" and "Last tried just now"; with
the phone's clock moved past a day, the glyph turns amber and the
headline is the "Changes made here…" sentence; a push that works
again brings it back to "Everything is synced" and "Last synced just
now".

## Frames for the maintainer

Round 1 changed no screen word, so these stand. Drawn at `38768846` by
a throwaway widget test over the real
`SyncScreen` on the fake core (`artifacts-38768846/U015-frames_test.dart`,
never committed), `AppTheme` light and dark, Roboto and Material Icons
from the pinned SDK's cache, 412 logical wide at 2x. Four panels: a
healthy phone, a push refused for two days, nothing coming in for
eight days, this phone full. Nothing clips at font scale 2.

```yaml
light:               {keepclone}/roadmap/tasks/U015-sync-failure-escalation/artifacts-38768846/sync-screen-light.png
dark:                {keepclone}/roadmap/tasks/U015-sync-failure-escalation/artifacts-38768846/sync-screen-dark.png
light, font scale 2: {keepclone}/roadmap/tasks/U015-sync-failure-escalation/artifacts-38768846/sync-screen-light-font-2x.png
dark, font scale 2:  {keepclone}/roadmap/tasks/U015-sync-failure-escalation/artifacts-38768846/sync-screen-dark-font-2x.png
```

The folder is ignored by this directory's new `.gitignore`
(`artifacts-*/`). The colour is the app bar glyph's on the notes list,
which these frames do not show; `loudness` drives it as before.

## Documentation

Updated as listed under Changes. Left alone: `frontend/` (frozen);
ADR-0032's r3, the two windows' lengths and the Unreachable path,
which the answer does not move; the "Cost accepted" bullets, all of
which still hold.

## Follow-up

- `F154` (the log on the phone): until it lands, "report it" has no
  details to give; the sentence names no log (accepted by RFC013).
- An exit flush that pulled and failed leaves `last_pull_failed` as the
  pass before it left it, because the engine's `drained` cannot tell a
  skipped pull from a failed one. A third state on `PassMoved` would
  close it; it touches only the inbound line, never the headline.

## Noticed

- `relativeTime` says "8 days ago" in the at-risk and stale sentences;
  `B221` already covers turning old times into dates.
