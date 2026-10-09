# B183 — result

## Commit

Committed under the lead's passed-on permission, on
`fix/B183-fixed-seven-day-trash-even-offline`, cut from main `4c3c7f6b`.
Tip: `99ebbc06a41adb5d7b591e69286fd9cf7d08c3a5`.

```text
514171ca fix(notes): keep a trashed note seven days everywhere, and empty offline
         (Closes B183: the core, the vocabulary, the bindings, the shell,
         every test)
99ebbc06 doc(adr): say the trash keeps a note seven days and empties on its own clock
         (B183 in the body: ADR-0013 and every page that named the setting)
```

Steps the lead's brief took over: the status changes (`roady task
start` was the lead's; `roady task review` was not run), the commit
(made here, as the brief allows), the store commit (this file and the
log are left uncommitted for the lead), and the device check (written
below for the next APK batch, not run).

## Summary

How long the trash keeps a note is no longer a setting: it is Keep's
seven days, one constant (`account/notes.rs` `TRASH_KEEPS_DAYS`), which
`TrashWindow` answers and the view and the emptying both read. The
setting, `SetTrashWindowDays`, `TrashDueUnder`,
`AccountSettings.trash_window_days`, the settings row and its
shortening prompt are gone; a settings record still carrying the key is
read past.

The trash empties on the core's clock, not at a pass's end. The core
names the next due instant on the schedule
(`Schedule::next_trash_due_at`, in every account state and lifecycle);
the shell's clock sends the new `Command::EmptyDueTrash` at it; `Start`
empties too. The emptying is the old sweep (`Account::sweep_trash`, one
`checked_write`, open and held notes skipped, `delete_record`), so a
restore made elsewhere meanwhile is refused at the server and fetched
back (B182). Where to look first: `application/trash.rs` (the instant,
its marks and floors), `application.rs` (`write_and_follow`, `Start`),
`account/notes.rs` (`sweep_trash`, `oldest_trash_stamp`),
`sync_clock.dart`.

## Veto table

| # | Taken? |
|---|---|
| V1 | As written: `next_trash_due_at` and `EmptyDueTrash`, a write answering `Done`. |
| V2 | As written: not gated by `passes_run`. |
| V3 | As written, with one precision: an instant already past is the moment of the read, and **never at or before the last emptying's millisecond** (the floor the plan asked for, anchored on the emptying rather than on the last instant named, which made same-millisecond reads alternate). A walk that fails floors the next instant a pass's interval out, as an emptying that fails does. |
| V4 | As written: after the editors are closed, before the restate. |
| V5 | As written: `record_ended` no longer sweeps. |
| V6 | As written, lazily: the listed places mark the instant and the next schedule built does the one walk; the exit flush marks it too. |
| V7 | As written: `TrashWindow` stays and answers 7. |
| V8 | As written: `TRASH_KEEPS_DAYS` (a `u32`) and `trash_window_start(now)` in `account/notes.rs`; `Settings` lost every trash key, accessor and replay arm. |
| V9 | As written: `next_trash_due_at`, `EmptyDueTrash`, `DueWork.emptyTrash`. |

## Acceptance Criteria

All test names are in `core/crates/keepclone-core/tests/application_trash_sweep.rs`
unless named otherwise; outputs are in the session scratchpad, prefixed
`B183-`.

- **AC1, a fixed seven days** — `a_settings_record_carrying_a_longer_window_changes_nothing`
  (K1): a record carrying `trash_window_days: 30` written with
  `settings_set`; `TrashWindow` answers 7, a note 8 days in the trash is
  in no view, and `EmptyDueTrash` takes it. `application.rs`
  `the_trash_shows_its_last_seven_days_whatever_the_settings_carry`: the
  same over the views. Can fail: on the base the old test of the same
  file asserted `TrashWindow { days: 30 }` for that record. The
  vocabulary items are gone at the type level (the bindings no longer
  carry them; `fvm flutter analyze` is clean with no reference left).
  Settings screen: `test/settings/settings_screen_test.dart` "Notes
  offers no trash row, and a visit sends only the cadence" — no text
  containing "Trash", the cadence row unchanged, and the only command
  besides `Settings` is the cadence written. Mutation: a `Trash window`
  tile put back on the screen fails it (`B183-mutation-settings.txt`).
- **AC2, emptied with no network** —
  `a_device_with_no_network_empties_its_trash_and_owes_the_delete` (K2):
  the server unreachable, the clock moved to the instant the schedule
  names, `EmptyDueTrash`: no request reached the server, the note is in
  no view and not held, the picture whose only copy is here is still
  answered from the device after a transfer; back online, one `DELETE`,
  a tombstone alone on the account, the uploaded picture deleted. A
  picture another live note shows is B182/B206's rule on
  `delete_record`, which the emptying calls unchanged (B206's
  `deletes.rs` and `application_copies.rs` tests, green in the run).
- **AC3, no pass needed** — `an_account_told_to_upgrade_still_empties_its_trash`
  (K3): every request answered 426, a pass ends `UpgradeRequired`; the
  schedule names no pass and names the trash instant, and the emptying
  takes the note. Mutation: the instant gated by `passes_run` fails it
  (`B183-mutation-gated.txt`). `a_start_empties_a_note_past_its_days`
  (K6): `Start` alone takes it; with `Start`'s emptying removed it fails
  (`B183-mutation-start.txt`). The instant while the app is open:
  `the_instant_named_is_the_millisecond_the_trash_view_stops_showing_it`
  (K4): a millisecond before it the note is shown and an emptying takes
  nothing; at it the view drops it and the emptying takes it. Shell:
  `test/sync/sync_clock_test.dart` "a trash instant that is the earliest
  sends EmptyDueTrash at it, and no pass" and "a trash instant already
  past empties once and does not spin" (S2); with the instant left out
  of `_earliestOn` both fail (`B183-mutation-clock.txt`).
- **AC4, the race** — `application_delete_race.rs`
  `an_offline_emptying_raced_by_a_restore_leaves_the_note_on_both_devices`
  and `..._owed_across_an_exit_flush_...` (K8): the phone, unreachable,
  at its named instant, empties with no request made; the laptop
  restores and pushes; the phone back: one `DELETE`, refused, every row
  live, the note in Notes on both devices with both pictures, the one
  only the phone held included. Mutation: a fake server that takes every
  `DELETE` fails both, with the delete-forever ones
  (`B183-mutation-server.txt`); reverted, `keepclone-sync` unchanged.
- **AC5, open and held notes** — `an_open_note_past_its_days_waits_until_it_is_closed`,
  `an_open_note_closed_after_its_days_is_named_after_the_instant_that_fired`
  (K5, K7): an open note is not taken and not named; `CloseNote` raises
  one `StatusChanged` and the schedule names it after the instant that
  fired in the same millisecond; then it is emptied. Mutations: the close
  not marking the instant (`B183-mutation-close.txt`) and the floor
  removed (`B183-mutation-floor-2.txt`) each fail it.
  `a_note_pulled_past_its_days_is_named_after_the_instant_that_fired`
  (K5): a note trashed 8 days ago elsewhere and pulled after this
  device's instant fired is named later than it, no later than now, and
  emptied; a pass step not marking the instant fails it
  (`B183-mutation-pass-step.txt`).
  `a_restore_this_device_holds_in_the_quarantine_is_not_emptied` (K7):
  no instant named, no `DELETE`, the restore survives on the account and
  on the newer device; the emptying ignoring the quarantine fails it
  (`B183-mutation-quarantine.txt`). F126's tests that go: the window's
  value (`a_window_lengthened_between_passes_...`,
  `a_window_of_no_days_sweeps_nothing`, `a_negative_window_sweeps_nothing`,
  `a_window_this_device_holds_in_the_quarantine_sweeps_nothing`,
  `a_window_stored_as_text_sweeps_nothing`, and the unit test
  `a_settings_record_that_will_not_read_sweeps_nothing`), which passes
  sweep (`a_pass_that_cannot_reach_the_server_sweeps_nothing`,
  `a_pass_the_server_turns_away_sweeps_nothing`,
  `the_exit_flush_sweeps_nothing_and_the_next_pass_does`), and
  `application_account.rs`'s `a_shorter_trash_window_counts_...` and
  `a_trash_window_the_account_chose_...`. K9:
  `two_devices_emptying_one_note_leave_it_gone_with_no_copy`.
- **Cost (K10)** — `an_emptying_that_takes_nothing_decodes_no_note_once_indexed`
  (F126's, moved), and
  `a_keystroke_does_not_read_the_trash_and_another_write_does`: a note
  past its days written under the application is not named after a
  keystroke and is named after a pin. Every write marking the instant
  fails it (`B183-mutation-keystroke-2.txt`).
- **The naming rule (K11)** — `application/trash.rs` unit tests: a
  future due time, a past one, past at the millisecond of the last
  emptying (named one after), after a failure, a failure long ago, none.
- **AC6, ADR-0013** — the body paragraph, three `alternatives:` and the
  Revisions entry dated 2026-10-09, as the plan drafted them;
  `revised:` gains the date. `cairn adr check`: no findings.
- **AC7, docs** — every page the criterion lists says seven days (see
  Documentation). Claim 7: `git grep` for the setting's key, its
  commands, the prompt and "7, 14"/"14 or 30" outside `frontend/` and
  the design notes finds only the key named as read past (the document
  crate, `account-records.md`, `application-api.md`, two tests writing
  it on purpose), ADR-0013's dated 2026-08-13 entry, and two shell test
  fakes whose `TrashWindow` answer is a variable named
  `trashWindowDays` (14, 30), which pin that the shell states what the
  core answers.

## Changes

```yaml
core/crates/keepclone-document/src/account/settings.rs: no trash key,
  accessor or replay arm; the struct says the key is read past
core/crates/keepclone-document/tests/account_records.rs: the merge
  tests take the cadence as their scalar
core/crates/keepclone-core/src/account.rs: the two trash methods go
core/crates/keepclone-core/src/account/notes.rs: TRASH_KEEPS_DAYS,
  trash_window_start(now), trash_due_at; sweep_trash reads the constant;
  oldest_trash_stamp; unit tests
core/crates/keepclone-core/src/application/trash.rs: new — the instant,
  its mark, the two floors, EmptyDueTrash's emptying, the naming rule
  and its unit tests
core/crates/keepclone-core/src/application.rs: the field, Start's
  emptying, EmptyDueTrash on the write half, a write marks the instant,
  CloseNote restates, TrashWindow answers the constant
core/crates/keepclone-core/src/application/{editor,record,sync,settings,
  notes,views,messages}.rs: CloseNote's restate; no sweep at a pass's
  end, a step marks; the schedule's fourth instant; the setting's
  commands go; the vocabulary
core/crates/keepclone-core/tests/: application_trash_sweep.rs rewritten
  (19 tests), application_delete_race.rs (the offline emptying),
  application_account.rs and application.rs (the setting's tests go
  or move to the cadence)
core/bindings/flutter/src/frb_generated.rs, mobile/packages/
  keepclone_core/lib/src/rust/**: regenerated
mobile/lib/sync/sync_clock.dart: DueWork.emptyTrash armed and sent; a
  refusal logged
mobile/lib/core/core_notes.dart: emptyDueTrash; core_sync.dart: the two
  setting calls go
mobile/lib/settings/settings_screen.dart: the row, the sheet and the
  prompt go
mobile/lib/notes/**: comments say seven days
mobile/test/: settings_screen_test.dart, sync_clock_test.dart,
  trash_view_test.dart (the banner says 7 days), and every fake building
  AccountSettings
doc/adr/0013-*.md, doc/architecture/{deletion,account-records}.md,
  doc/security.md, doc/prototype.md, core/doc/architecture.md,
  core/doc/architecture/{application-api,sync}.md,
  core/doc/slices/application/application.md, mobile/doc/architecture.md,
  mobile/doc/architecture/{settings,sync,notes-list,editor}.md,
  mobile/doc/slices/{settings,sync}/*
```

## Tests

```yaml
core:
  cargo fmt --check:        clean (B183-fmt.txt)
  cargo clippy --all-targets -D warnings: clean (B183-clippy.txt)
  cargo test --no-fail-fast: 1552 passed, 0 failed, 55 ignored
                            (B183-cargo-test.txt); main 1548/55: the
                            trash file 20 -> 19, notes.rs unit tests
                            2 -> 3, trash.rs +6, application_account.rs
                            -2
bindings:
  flutter_rust_bridge_codegen generate, twice: md5 lists identical
    (B183-md5-1.txt, B183-md5-2.txt); mobile/.fvmrc unchanged
  'randomly pick one': the four known names (Account, Storage,
    Enrolment, SecureStore); the perl filter prints nothing
    (B183-codegen-3.txt, B183-pick-one.txt)
mobile:
  fvm dart format .:        0 changed (B183-format.txt)
  fvm flutter analyze:      no issues (B183-analyze.txt)
  fvm flutter test:         1871 passed, all (B183-flutter-test.txt);
                            main 1870: 3 trash-window tests out, the
                            settings test, 2 clock tests and the banner
                            test in
cairn adr check, cairn arch check: no findings
mutations, each reverted: B183-mutation-{start,gated,floor-2,close,
  keystroke-2,pass-step,quarantine,server,clock,settings}.txt
not run: the wasm build (not in the plan's gate); the device check
```

`a_tick_costs_the_same_late_in_a_session` (T088) passed in the full
run. The gate ran on the working tree that became `514171ca` +
`99ebbc06`; the second commit changes no code.

## Device check

For the next APK batch:

1. Open Settings: the Notes section shows "Version snapshots" and no
   trash row; nothing asks about shortening anything.
2. Open Trash: the banner reads "Notes in Trash are deleted after 7
   days."

The emptying itself is the facade tests' to prove: on a device it needs
a week of clock.

## Documentation

Updated as listed. A new trap, "The trash's instant is named after the
last emptying", in `application-api.md`, binds `application/trash.rs`
and `sync_clock.dart`; `cairn context` hands it to both. The mobile
trap "The trash window asks the core before every write" went with its
subject; "The schedule is three instants, not a period" is now "The
schedule is instants, not a period". Left alone, per the Boundaries:
ADR-0013's earlier entries (the 2026-08-13 one included), ADR-0027,
ADR-0014, ADR-0038, the design notes, `frontend/`.

## Follow-up

- **The lead names ADR-0013's new body paragraph and Revisions entry to
  the maintainer at the accept.** The drafted paragraph drops the old
  one's last sentence, which linked ADR-0023 ("sync asks each domain
  what it has finished with"); `cairn adr check` finds no edge that
  rested on it.
- None filed.
