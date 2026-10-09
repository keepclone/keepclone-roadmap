# B183 — log

Executed under a lead, in a worktree, on
`fix/B183-fixed-seven-day-trash-even-offline` cut from main `4c3c7f6b`.

## The lead's decisions

- V1 to V9 of the plan's veto table stand as written.
- This task holds the message slot: bindings regenerated as the plan's
  gate says (twice, md5 compared, the "randomly pick one" row); no
  generated file merged by hand.
- The ADR-0013 revision is written as drafted, last in its Revisions;
  every earlier entry stands. ADR-0027, ADR-0014 and ADR-0038 not
  edited.
- The device check is not run on the emulator: both claims are pinned
  by widget tests, and the two device steps are written under "Device
  check" in the result for the next APK batch.
- Commit permission passed on for the task branch only; no `roady task`
  status command, nothing committed in the store.

## The plan's assumptions, at 4c3c7f6b

```yaml
sweep_trash's one caller is record.rs:213:      held; at :225 (B114 moved it)
trash_window_start called in application.rs, settings.rs, account/notes.rs:
                                                 held (:595, :190, :866)
Settings::trash_window_days read only in account.rs, account/notes.rs,
  application/notes.rs and the document tests:  held (account/notes.rs
                                                 reads stored_trash_window_days)
restate() after every write, Edit included; CloseNote raises nothing:
                                                 held (application.rs:263,
                                                 dispatch answers Vec::new())
sync_clock.dart's _earliestOn lists the instants in one place: held
B114, B124, B187 landed first:                  held (all on 4c3c7f6b)
B206's note (from the lead): blob_deletes.waits_on is now the
  blob_delete_waits table:                       read; nothing here touches
                                                 picture deletes
```

## How the plan was followed, and where it moved

- **The instant lives in a module of its own**, `application/trash.rs`,
  which `schedule_over` asks. The plan put it "in `schedule_over`"; the
  state (the named instant, the mark, two floors) and the naming rule
  were too much for `sync.rs`. ADR-0013 already binds
  `application/**`.
- **V6 is lazy.** The listed places mark the instant; the next schedule
  built — a restate, or a `Schedule` read — does the one walk. Marked
  as the plan lists, plus the exit flush (`pulled()`), which pulls too.
  An `Application` starts marked.
- **V3's floor is the last emptying, not the last instant named.** The
  first build floored on the last instant named. A pass marks the
  instant at every step, so two reads in one millisecond named `now`
  and then `now + 1`, and would have kept alternating, each one a
  `StatusChanged`. Found by `a_note_pulled_past_its_days_...`, which
  asserts the instant is not later than now. The shell skips an instant
  no later than the one it last fired, and the one it fired is no later
  than the moment its `EmptyDueTrash` arrived, so the floor is that
  moment plus one millisecond. A walk that fails also floors the next
  instant a pass's interval out, as an emptying that fails does.
- **K5's open-note test first could not fail** with the floor removed:
  the instant it fired was named before the clock moved, so the next one
  was later anyway. It now makes a write after the clock moves, so the
  instant named, fired and emptied at is one millisecond; with the floor
  removed it fails (`B183-mutation-floor-2.txt`).
- **K10's keystroke test first could not fail**: a note written by a
  second account over the same file is already in the index, so a walk
  on a keystroke decoded nothing more. It now asks the schedule: a note
  past its days written under the application is not named after a
  keystroke and is named after a pin; with every write marking, it fails
  (`B183-mutation-keystroke-2.txt`).
- **The sync clock logs a refusal** (`Logger('SyncClock')`). It caught
  every failure silently; an emptying the core refuses now says so in
  logcat, and the core's schedule names the next try.
- **`TRASH_KEEPS_DAYS` is a `u32`**, the type `Reply::TrashWindow`
  carries; the seconds constant widens it.
- Code comments that said "the account's window" (`confirm_trash.dart`,
  `trash_actions.dart`, `trash_view.dart`, `note_editor_screen.dart`,
  `views.rs`) were made true; not in the plan's file list.

## Dead ends

- `cargo test` of the keystroke cost first read 2, then 1 decodes: the
  first keystroke of a session and a write by a second account under it
  each read the open note's row once. That is the session, not the
  trash, and the decode count could not tell a walk apart anyway (see
  above).

## Review round 1, 2026-10-09

Reviewer under the lead, fresh context, own worktree detached at
`99ebbc06`; base `4c3c7f6b`. Outputs in the reviewer's scratchpad,
prefixed `B183-review-`.

```yaml
criteria:
  - criterion: AC1, a fixed seven days; the old key changes nothing
    shown: yes
    by: K1 green; Settings has no trash key, accessor or replay arm
      (replay's `_ => {}` reads the key past); git grep trash_window
      finds only the constant's helpers, the two tests writing the key
      on purpose and the "read past" docs; settings screen test green
  - criterion: AC2, emptied with no network, DELETE owed
    shown: yes
    by: a_device_with_no_network_... green; no request, only copy kept
  - criterion: AC3, no pass needed, at start and at the instant
    shown: yes
    by: Start's emptying removed -> only a_start_empties_a_note_past_its_days
      fails across keepclone-core; K3, K4 green
  - criterion: AC4, the two-device race
    shown: yes
    by: re-derived on paper (DELETE ?applied_seq=n, restore at n+1,
      409, fetch back); fake server taking every DELETE -> both
      offline-emptying race tests fail, with the delete-forever ones,
      B182's copies test and a_restore_made_elsewhere_while_away_...
  - criterion: AC5, open and quarantined notes left alone
    shown: yes
    by: quarantine skip removed from the sweep -> only
      a_restore_this_device_holds_in_the_quarantine_is_not_emptied
      fails (DELETE count 1, expected 0); open-note skip removed from
      oldest_trash_stamp -> only the unit test and
      an_open_note_closed_after_its_days_... fail
  - criterion: AC6, ADR-0013 revision
    shown: yes
    by: body paragraph, three alternatives and the entry are the plan's
      draft word for word, appended last, revised gains 2026-10-09;
      no earlier entry touched; ADR-0013 has no frontmatter edges and
      ADR-0023 never names it, so the dropped link breaks no edge;
      cairn adr check: no findings
  - criterion: AC7, docs say seven days
    shown: yes
    by: every listed page read; three stale test wordings (finding 2)
mutations:
  - Start no longer empties: a_start_empties_a_note_past_its_days only
  - emptying ignores the quarantine: the quarantine test only
  - fake server accepts every DELETE: 5 race tests, B182's copies test,
    the restore-while-away test
  - clock does not arm the trash instant: the two new sync_clock tests
    only
  - every write re-reads, keystrokes included:
    a_keystroke_does_not_read_the_trash_and_another_write_does; the two
    keystroke_over_a_session timing tests also failed under load and
    pass alone with the mutation in place (load, not the mutation)
  - instant ignores an open note (own): the unit test and the K5 close
    test only
findings:
  - severity: minor
    what: a doc comment line of 92 characters (80-character rule)
    where: mobile/lib/sync/sync_clock.dart:52
  - severity: minor
    what: test names and a fake's comment still say "the account's
      window"
    where: mobile/test/notes/editor/note_editor_screen_test.dart:1568,
      :2319; mobile/test/notes/list/notes_list_selection_test.dart:654
  - severity: minor
    what: history narration, "no setting any more"
    where: mobile/test/notes/list/trash_view_test.dart:391
judged:
  V3 clarification: holds. The shell records the instant it fired, the
    command lands no earlier, so naming past emptied_at + 1 is always
    later than the fired instant; a failure floors a pass interval out
  V6 lazy: equivalent to the plan; every mark is consumed by the same
    write's restate; Edit, Undo and Redo do not mark (read and mutated)
  ADR-0021: the core names, the shell arms nothing in the background
  fired-once guard: per kind (`_fired[due.what]`); the refusal is a
    logger warning, not a user message
  the 14/30 fakes: right to keep a value other than 7; only their
    wording is stale
bindings: regenerated twice, md5 lists identical, tree clean; 'randomly
  pick one' 4 known names, perl filter prints nothing
boundaries: keepclone-sync, backend, frontend, design notes, ADR-0014,
  ADR-0027, ADR-0038 untouched against 4c3c7f6b; B187's gate, cadence,
  kit, device settings, passes_run untouched; merge-tree onto 3835d23d
  has no conflict
gate:
  cargo fmt --check: clean
  cargo clippy --all-targets -D warnings: clean
  cargo test --no-fail-fast: 1552 passed, 0 failed, 55 ignored
  fvm dart format .: 221 files, 0 changed
  fvm flutter analyze: no issues
  fvm flutter test: 1871 passed
  cairn adr check, cairn arch check: no findings
  T115's three awk checks: 2, 15, 15 hits at this tip, which predates
    T115; keepclone-sync is byte-identical to the base, so after the
    rebase they read main's crate
exit: back (three text fixes, minor)
```
- 2026-10-09 lead: review round 1, exit back, 3 findings (text only: an over-long doc line, three stale "account's window" phrases, one history-narration comment), no signal; the reviewer ran every probe but the device check and the wasm build. The lead made the three fixes in agent1 (commit 40764c99) and rebased onto 3835d23d; round 2 re-checks the rebased tip with every gate.

## Review round 2, 2026-10-09

Reviewer, same worktree, detached at `40764c99`. Outputs prefixed
`B183-review-r2-`.

```yaml
finding_1_long_line: closed
  by: sync_clock.dart paragraph rewrapped; awk finds no line over 80
    in the four touched files
finding_2_account_window: closed
  by: the three places say "the days the core answers" or "the days
    TrashWindow answers"; git grep "account's window" under mobile/
    finds nothing
finding_3_narration: closed
  by: trash_view_test.dart:391 reads "the seven days are the core's,
    not a setting"
scope: >-
  git diff b0abf223..40764c99 touches those five lines and nothing
  else. git range-diff 4c3c7f6b..99ebbc06 3835d23d..b0abf223: both
  commits "=", so the rebase changed nothing in the task's diff;
  --stat identical; keepclone-sync has no diff against 3835d23d
gate:
  cargo fmt --check: clean
  cargo clippy --all-targets -D warnings: clean
  cargo test --no-fail-fast: 1571 passed, 0 failed, 55 ignored
  bindings: generated twice, md5 lists identical, tree clean;
    'randomly pick one' 4 known names, perl filter prints nothing
  fvm dart format .: 221 files, 0 changed
  fvm flutter analyze: no issues
  fvm flutter test: 1871 passed
  cairn adr check, cairn arch check: no findings
  T115's three awk checks: print nothing
not run: the device check, the wasm build
exit: accept
```
- 2026-10-09 lead: review round 2, exit accept, 0 findings, no signal; every gate run by the reviewer on the rebased tip 40764c99 (core 1571 passed, 0 failed, 55 ignored; flutter 1871 passed; bindings 0 lines changed). Named for the maintainer at the accept: ADR-0013's new body paragraph and its 2026-10-09 entry; the settings row removed from the product; the device check steps in 50-result.md.
