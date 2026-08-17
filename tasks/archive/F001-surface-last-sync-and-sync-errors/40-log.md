# Execution Log

## 2026-08-13 — agent — execution started

**Action.** Read `00-meta.yml`, `10-description.md`, `20-prompt.md`,
`30-plan.md`, `roadmap/schema.yml` and `roadmap/instructions.md`, then the
code the plan names: `SyncModule`, `SyncScheduler`, `SyncOutcome`,
`RecordHandler`, `RecordGateway`, `SyncRepository`, `key_value_table.dart`,
`QuarantineRepository`, `unreadable_record.dart`, `outbox_hold.dart`,
`NotesListScreen` / `Cubit` / `State`, `AccountScreen`, `AppTheme`,
`UpdateRequiredBanner` and `test/support/test_harness.dart`. Re-read
ADR-0024 §6 and ADR-0028 §6–§7 for the severity seam.

**Findings.** The plan matches the code as it stands. All three dependencies
(`T002`, `F039`, `F043`) are `done`. Every read path the plan names exists on
`SyncModule` with the doc comments the description quotes. The three test
stubs implementing `RecordHandler` are exactly the three files listed
(`test/sync/quarantine_test.dart:130`, `test/sync/outbox_gate_test.dart:168`,
`test/sync/record_gateway_test.dart:34`). No plan change needed to start.

**Reasoning.** Executing in the plan's order, because it is a dependency
order: the severity seam breaks the build until every handler answers, so it
goes first while nothing else is half-written; durability and the value
object are pure additions; the tracker needs both; presentation needs the
tracker; removing `pendingSyncCount` needs `build_runner`.

**Next.** Step 2 of the plan — `SyncSeverity`, `RecordHandler.holdSeverity`
and `RecordGateway.severityOf`.

## 2026-08-13 — agent — the plan needed three more facts on `SyncStatus`

**Action.** Added `isStale`, `lastAttemptFailed` and `isOffline` to
`SyncStatus`, beyond the eight fields `30-plan.md` §1 sketches.

**Reasoning.** The plan's own sentence table in §6 cannot be written against
the plan's own field list. Three of its rows are separated by facts the
sketch does not carry: `attention · syncNow · stale`, `attention · syncNow ·
failed`, and `waiting · offline`. Recomputing staleness inside
`sentenceFor` was the alternative and it is worse — the 24-hour window is
the tracker's, injectable, and a second copy of the threshold in a widget is
precisely the two-sources-of-one-fact defect this task exists to close. All
three are already computed inside `SyncStatus.from`; carrying them costs
nothing and makes the value describe why it is what it is.

**Next.** The tracker.

## 2026-08-13 — agent — four smaller departures from the plan

1. **`SyncStatus` has `==` and `hashCode`.** Without them every five-second
   re-read publishes a new instance and `ValueNotifier` notifies, so both
   surfaces rebuild continuously for no change. Not in the plan; required by
   the plan's own choice of `ValueListenable`.
2. **The tracker reads the two detail lists and takes their lengths**, rather
   than the plan's "re-read the three counts". `heldOutboxDepth` and
   `quarantineDepth` would be two more queries answering what
   `heldRowDetails().length` and `details().length` already answer — and the
   severity and the remedy need the details regardless. One source per
   number is the whole point of the task.
3. **`sentenceFor` has a `Checking…` branch.** The plan's `waiting` rows are
   `pending > 0` and `offline`; `SyncStatus.unknown` is neither, so without
   it the seed would render "Offline." for a frame, which is a lie rather
   than a placeholder. Reachable only from the seed: a derived `waiting`
   requires one of the other two.
4. **Two more functions in `sync_status_text.dart`** — `lastSyncedFor` and
   `heldAndQuarantinedFor` — so the account tile's other two lines come from
   the same file as its first one, which was the reason that file exists.

## 2026-08-13 — agent — the notes list keeps a separate account button

**Action.** The app bar now carries `SyncStatusIcon` *and* a plain account
`IconButton`, both opening the account screen.

**Reasoning.** The plan moves the badge off the account icon and says the
sync icon sits "next to the account", which reads as the account icon
staying. Folding the two into one would also have removed the only labelled
way into the account screen, and the sync icon's tooltip is its sentence —
so there would be nothing on screen that says "Account".

## 2026-08-13 — agent — three changes to the widget-test harness

`test/support/test_harness.dart` now: applies `AppTheme.light()` to its
`MaterialApp`, because `StatusColors` is a `ThemeExtension` a bare
`MaterialApp` does not carry and colour is carrying meaning here; exposes the
`QuarantineRepository` it already built, so a presentation test can put a
version in the ledger and see what the shell says about one; and provides
`AuthService`, as `app.dart` does, so the account screen is reachable by
tapping through from the notes list. The signed-out service and its empty
stores are new in `test/support/test_auth.dart`.

The teardown comment was read first, as `20-prompt.md` asks. Nothing added
here owns a timer, and `SyncStatusTracker.dispose` awaits its in-flight read
before releasing its notifier, so `tearDownHarness`'s ordering is unchanged.

## 2026-08-13 — agent — a pre-existing flake, found and not fixed

`test/sync/sync_codec_test.dart:172` ("a tampered ciphertext is refused")
tampers by replacing the first base64 character of `data` with `'A'`. When
the ciphertext's first character already *is* `'A'` — a 1-in-64 chance per
run, since the nonce is fresh each time — nothing is tampered and the decode
succeeds, so the test fails. It failed once across the runs of this task and
passed on every rerun, including three consecutive runs of that file alone.

Left alone: it is not this task's file and not this task's defect. Worth its
own `B` task; the fix is to flip the character to something it is not rather
than to a constant.

## 2026-08-13 — agent — validation

`fvm dart format .` reports 0 changed, `fvm flutter analyze` finds no issues,
`fvm flutter test` is 524 passed / 9 skipped (the skips are
`test/integration/`, which skips itself when no backend is listening).
Documentation updated in the same pass: a new "What sync says about itself"
section in `frontend/doc/architecture.md`, its three forward references to
`F001` rewritten, and the two "What is not built yet" bullets in
`doc/architecture.md` repointed at `F046`. No ADR was edited.

**Next.** `50-result.md`, and `status: review`.
