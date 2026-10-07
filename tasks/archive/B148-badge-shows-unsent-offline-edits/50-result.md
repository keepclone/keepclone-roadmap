# Result — B148

## Commit

Committed on `fix/B148-badge-shows-unsent-offline-edits` as 800f94b6, rebased by the lead onto main f759ff94 as 6107205a,
cut from main 37bf1931, with the permission the v2.1 lead passed on.

```text
fix(sync): mark the sync badge while edits made here have not gone out

Offline with the app in front, no pass seals an edit, so it is in no
outbox row and the badge, which counted rows, stayed empty under the
crossed-out cloud until the app was left. The badge now shows while
the core's has_undelivered_work is set: the row count where rows are
queued, a grey dot with no number otherwise. ADR-0032 gains the
revision, and the sync architecture page says what the badge reads.

Closes B148
```

Steps the lead's brief took over: the status changes (`roady task
start`, `roady task review`), the store commit of this directory, and
the worked repository's commit (made here, under the lead's permission).

## Summary

Option A, as the maintainer answered on 2026-10-06. The sync icon's
badge now reads `Status.hasUndeliveredWork` for whether it is up, and
`queued` only for its label: a number where rows are queued, Material's
small badge (a dot, no number) where none is. It is grey
(`onSurfaceVariant`, D3) whatever the loudness. Glyph, colour, pulse,
sentences and health are untouched. ADR-0032 carries the drafted
revision, dated 2026-10-07; `mobile/doc/architecture/sync.md` says what
the badge reads.

## Acceptance Criteria

- **Maintainer confirmed; ADR-0032 revised; `cairn adr check` clean.**
  The answer (A, grey) is the maintainer's of 2026-10-06; D6 authorised
  the revision as drafted. ADR-0032 now has: `revised:` ending in
  2026-10-07; §1 "and the badge, which marks it and counts it where
  rows are queued"; the "Work owed" note's badge sentence; the
  alternative "The badge on queued rows alone"; the Revisions entry
  "The badge marks work owed, and counts it where rows hold it (task
  `B148`)", naming what it reverses of 2026-09-26.
  `grep -n "task .B148." doc/adr/0032-...` finds line 514 (nothing at
  the base); `cairn adr check`: "no findings".
- **The badge exactly while the flag is set.** In
  `test/sync/sync_status_action_test.dart`, run against the unchanged
  widget first: four claims failed at the base and pass now —
  "an edit not sealed yet shows the arrow, with no number" (healthy
  idle, flag set; was "badge hidden"), "an edit typed offline marks the
  crossed-out cloud, with no number" (blocked, `isOffline`, `queued` 0,
  flag set), "a picture owed alone marks it, with no number", and "the
  mark and the number are grey, whatever the loudness". Three claims
  pin what must not move and so pass on both trees, by nature: "it
  counts what is queued, and hides at nothing" (`queued` 3 shows "3"),
  "nothing owed hides it, whatever the health" (blocked and broken,
  flag clear), "a full account counts the rows it holds back" ("2").
  `grep -n isLabelVisible` in the widget: `status?.hasUndeliveredWork
  ?? false` (line 145); the `(status?.queued ?? 0) > 0` spelling is
  gone.
- **No core or bindings change.**
  `git diff --stat 37bf1931 -- core frontend mobile/lib/core
  mobile/packages` is empty. The core's half,
  `an_edit_typed_offline_is_in_no_row_and_is_still_owed`, is at
  `core/crates/keepclone-core/tests/application_sync.rs:360`; the flag
  is `queued > 0 || owes_edits || owes_uploads` (`account.rs:442-444`).
- **`sync.md` says what the badge reads.** "An edit typed offline is in
  no row" ends with a paragraph "The badge reads the flag, and counts
  only rows"; the picture section says the flag "puts the badge up,
  with no number where no row is queued". The greps for "The badge
  reads `queued` alone" and "It is not on the badge" find nothing (both
  hit at the base). `cairn context` on the widget still lists the trap.
- **Emulator steps run.** See *Device check*: offline in front, the dot;
  after leaving and returning, "1"; online again, the check and no
  badge.
- **Analyze clean, tests green.** `fvm flutter analyze`: "No issues
  found!"; `fvm flutter test`: "+1741: All tests passed!" (base: 1736,
  so five new tests); `fvm dart format .` changed one file (the new test
  file's wrapping) and nothing after.

## Changes

```yaml
mobile/lib/sync/widgets/sync_status_action.dart:
  the Badge moves into _OwedMark: up on hasUndeliveredWork, label the
  row count or null, background onSurfaceVariant, text surface; its
  doc says why the flag and not the rows, and why grey
mobile/test/sync/sync_status_action_test.dart:
  the unsealed-edit test asserts a mark with no number; a group "the
  badge marks work owed, and counts it where rows hold it" with six
  tests; helpers _badge and _checkMarkWithNoNumber
mobile/doc/architecture/sync.md:
  the trap's badge paragraph and the picture section's badge clause
doc/adr/0032-what-the-app-says-about-sync.md:
  revised, §1, the table note, one alternative, the 2026-10-07 entry
```

## Tests

```yaml
fvm dart format .:     0 changed at the base; 1 changed on the branch
                       (the test file), then committed formatted
fvm flutter analyze:   No issues found! (base and branch)
fvm flutter test:      base +1736 all passed; branch +1741 all passed
sync_status_action_test.dart against the base widget: 4 failed, 17
                       passed; on the branch 21 passed
cairn adr check:       no findings
cairn arch check:      no findings
cairn context mobile/lib/sync/widgets/sync_status_action.dart:
                       lists "An edit typed offline is in no row"
```

## Device check

Emulator `emulator-5554`, golden-path account, the stack on the host's
`:8080`. The branch's **release** APK (the toolbox's emulator row; there
is no debug-build row), with the x86_64 core library from the main
checkout's `core/target` whose content hash matches the bindings
(main's packed library is stale; `40-log.md`). Frames are in
`artifacts-800f94b6/`.

```yaml
1 online, list settled:      cloud with a check, no badge
                             (step1-online-settled.png)
2 offline (Wi-Fi, data off, reverse removed), after a pass:
                             crossed-out cloud, no badge
                             (step2-offline-nothing-owed.png)
3 typed "x" into note "cf", back to the list, app kept in front:
                             crossed-out cloud with a grey dot, no
                             number (step3-offline-typed-dot.png)
4 home, then back into the app:
                             crossed-out cloud with a grey "1"
                             (step4-offline-returned-count.png)
5 network and reverse back on, ~15 s:
                             cloud with a check, no badge
                             (step5-online-pushed.png)
6 online, typed "y", back:   one second after back, already the check
                             with no badge, fading back from the pulse
                             (step6-online-1s-after-back.png); the
                             online dot lasts under a second here and
                             was not caught
```

Risk "grey too faint": the dot reads clearly against the light app bar
at the top right of the glyph, and the "1" is legible (frames 3, 4).
Not looked at in dark mode on the device; the token pair is the same
one the glyph uses in both brightnesses.

Left behind: network on, `adb reverse tcp:8080 tcp:8080` restored, the
account signed in, the note "cf" edited back to "Bbjj" and synced, and
**the branch's release APK installed** (main's debug build is not
reinstalled).

## Documentation

ADR-0032 (the drafted revision, nothing else; earlier entries, `binds:`
and `detail:` untouched) and `mobile/doc/architecture/sync.md` (the
trap's badge paragraph and the picture section). Left alone: core's
`application-api.md` (the status does not move; its "never through the
badge" line is about a picture refused as too large, which is not owed
and still puts no badge up), ADR-0037, `frontend/`.

## Follow-up

None filed. Noticed: the earlier ADR-0032 entries of 2026-09-14 and
2026-09-16 say "the badge counts edits", which was loose then and is
superseded by the new entry; left as written, since earlier entries are
not edited.
