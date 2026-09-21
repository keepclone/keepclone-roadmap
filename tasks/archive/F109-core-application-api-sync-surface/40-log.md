# Log

## Baseline, before the first edit

Branch `feat/F109-sync-surface` cut from `main` at `64e6030`, in the
harness worktree
`{keepclone}/keepclone/.claude/worktrees/agent-a0a734632016eb8a2`.

```yaml
cd core && cargo fmt --check:                              clean
cd core && cargo clippy --all-targets -- -D warnings:      clean
cd core && cargo test:                                     ok, exit 0
cd core && cargo clippy --target wasm32-unknown-unknown \
    -p keepclone-wasm -- -D warnings:                      clean
cairn arch check:                                          10 notices, no error
```

---

## Handoff after phase 3

Phases 1, 2 and 3 are done and each is a commit of its own on
`feat/F109-sync-surface`:

```text
f02eecf  feat(core): wip F109 phase 1
6e0c128  feat(core): wip F109 phase 2
108c43c  feat(core): wip F109 phase 3
```

The whole gate is green at `108c43c` — `cargo fmt --check`,
`cargo clippy --all-targets -- -D warnings`, `cargo test`, and the wasm32
clippy line. The live run has **not** been taken: it belongs to phase 4.
`du -sh core/target` is 15G.

### What exists

```yaml
core/crates/keepclone-sync/src/status.rs:
  SyncStatus gains queued_records (the distinct record ids of unheld
  outbox rows) and last_pull_at (off the cursor row). New:
  PassMoved { received, sent }
core/crates/keepclone-sync/src/engine.rs:
  meta / set_meta, owes_uploads, owes_edits, last_pass_moved,
  retry_rejected_record(record_id) -> bool. A pass_moved field, carried
  through with_policy
core/crates/keepclone-sync/src/{pass,apply,push}.rs:
  the received and sent counters. apply_pulled now answers a bool —
  "work this device did not write". pass_moved is cleared at the top of
  sync_pass and flush_on_exit
core/crates/keepclone-sync/tests/observations.rs:
  10 tests, one per engine addition; a new file
core/crates/keepclone-core/src/account.rs:
  AccountState, RecordKind, RowKind and HoldReason restated here;
  HeldRow and QuarantinedRow carry them (record_kind / row_kind /
  reason) instead of Strings; AccountStatus gains queued_records,
  last_pull_at and has_undelivered_work. New pass-throughs:
  last_pass_moved, device_meta / set_device_meta, note_ids,
  retry_rejected_record, now_millis
core/crates/keepclone-core/src/application/sync.rs (new):
  SyncState (lifecycle, last_pass_at, last_transfer_at, last_outcome,
  the latched activity, the stated memo, told_of), the schedule rule,
  the lifecycle command, the transfer pass, record_pass, restate()
core/crates/keepclone-core/src/application/status.rs (new):
  health / severity / loudness / the two remedies, the activity latch
  and its floor, stale and stuck, watching_since,
  next_status_change_at, notes_waiting_for_room
core/crates/keepclone-core/src/application/rows.rs (new):
  HeldRows, RetryHeld, Notices, AcknowledgeNotice, raise_notices, and
  the row and notice conversions
core/crates/keepclone-core/src/application/messages.rs:
  +9 Command variants, +5 Reply variants, +2 Failure variants,
  +1 CoreEvent variant (NoticeRaised), and the types: LifecycleEvent,
  Schedule, Transfer, Status, Activity, Health, Loudness, Severity,
  Remedy, AccountState, HeldRow, QuarantinedRow, RecordKind, RowKind,
  HoldReason, Notice, NoticeCause. Nothing existing reshaped
core/crates/keepclone-core/tests/application_sync.rs (new):
  30 tests — phases 1 and 2
core/crates/keepclone-core/tests/application_rows.rs (new):
  8 tests — phase 3. The plan named one test file for phases 1-3; it is
  two, because the sync file was already long
core/crates/keepclone-core/tests/support/two_devices.rs:
  helpers appended: sync, status, schedule, lifecycle, create_note,
  status_events, status_of, checkpoints_of, device_with_a_newer_epoch,
  a_note_behind_the_horizon
```

### Decisions beyond the plan

```yaml
a seventh engine observation, SyncEngine::owes_edits():
  the plan lists six. Without a seventh the status cannot answer the
  permanent failure it is asked to: an edit typed a moment ago is in no
  outbox row, because a row is made when the cadence seals it, so
  queued == 0 while the newest edit is on this device alone.
  has_undelivered_work is queued > 0 || owes_edits || owes_uploads.
  Additive and observational, like the other six
retry_rejected_record answers a bool:
  the plan gives no return type. The checklist asks that a retry on a
  record holding no rejected row be refused, which needs one
AccountStatus.has_undelivered_work, and no From impl any more:
  From<SyncStatus> for AccountStatus is now a private fn, because the
  flag needs two more engine reads a From cannot make. Nothing outside
  account.rs used the impl
GoingAway does not move the lifecycle state:
  Background sets it and GoingAway does not, so "the schedule is
  unchanged" holds literally — a shell that says it is going away and
  then stays open is not left with no schedule
notices are raised off the ledger, not off the pass's own answer:
  raise_notices reads fork_notices() after a pass and raises one event
  per copy_id it has not told this shell about (SyncState.told_of). A
  notice the engine wrote before a restart still reaches the next shell
a notice whose cause this build does not know is in no list:
  NoticeCause has one variant; an unknown cause is filtered out rather
  than guessed at
```

### What the plan got wrong

```yaml
"tests/application.rs is not edited" cannot hold:
  the plan forbids editing F107's test file AND requires StatusChanged
  after every command that writes. Six of F107's tests assert the exact
  event list a write raises, so the second breaks the first. The file
  is edited, minimally: named_views and named_ranges skip a non-view
  event instead of panicking, a `view_events` helper was added, and
  four assertions read through it. No claim of F107's changed.
  **F108 also grows this file; this is a rebase point.**
the horizon arrangement does not port as it stands:
  keepclone-sync's fork tests give the device ahead an AlwaysCheckpoint
  policy, and Account::open_with takes no policy. The fixture's
  a_note_behind_the_horizon instead has the device ahead type until the
  account actually takes a checkpoint, TWICE — once a day after the
  device behind went quiet and once 99 days later. One checkpoint is
  not enough: with no change of the device ahead's between the note's
  creation and the cut, the cut keeps everything and nothing forks
next_status_change_at could not be filled in phase 1:
  it names boundaries the status owns, so phase 1 left it None and
  phase 2 filled it. The plan puts the field in phase 1's messages.rs
```

### Where phase 4 starts

Nothing of phase 4 is written. Start at `30-plan.md`'s **Phase 4**
checklist and its **Settings, typed all the way down**, **Labels,
without a second fold** and **Devices** sections. Read first:

1. `core/crates/keepclone-core/src/account.rs` — the typed settings
   accessors go beside `settings_get` / `settings_set`, over
   `keepclone_document::Settings`
   (`core/crates/keepclone-document/src/account/settings.rs`, which
   already has every getter and setter and the two defaults).
2. `core/crates/keepclone-core/src/application/notes.rs` — its
   `TRASH_WINDOW_DAYS` string constant and `DEFAULT_TRASH_WINDOW_DAYS`
   go; `trash_window_days` reads the new accessor.
3. `core/crates/keepclone-core/src/account/labels.rs` and
   `account/devices.rs` — what `application/labels.rs` and
   `application/devices.rs` map onto. `create_label` answers `None` for
   an empty name *and* for an in-use one; `rename_label` answers
   `false` for empty, purged and in-use. The application never folds a
   name.
4. `core/crates/keepclone-core/src/application/rows.rs` — the shape the
   two new files should follow: a `Reply` per command, and the
   conversions as free functions at the bottom.
5. `Account::device_meta` / `set_device_meta` already exist and are what
   `DeviceSettings.note_sort` is stored through;
   `application/status.rs`'s `WATCHING_SINCE_KEY` is the other `meta`
   key in use, so the sort needs a different one.

Then: the pages (`application-api.md`, `architecture.md`'s index row,
`core/doc/slices/application/application.md` — it must list the four new
source files and the three new test files —, `core/doc/architecture/sync.md`,
the three `binds:` additions to ADR-0032/0028/0024, and ADR-0038's
`built_note` and port line), the whole done gate, the live run, and
`50-result.md`.

`Command::Status`, `Schedule`, `Lifecycle`, `TransferPass`, `HeldRows`,
`RetryHeld`, `Notices` and `AcknowledgeNotice` are wired in
`application.rs`; phase 4's commands go in the same two arm groups
(`dispatch`'s read half, and `write` plus `moves_the_account` for the
ones that write; `Devices` and `RevokeDevice` are async and go beside
`SyncPass` in `dispatch`).

### Follow-ups

- `apply_pulled` counts a tombstone as work received only when this
  device still held the record. A delete this device made and had
  already forgotten is rightly not counted, but a delete arriving for a
  record this device never held is not counted either — harmless today,
  worth a line on the sync page if it ever matters.
- `notes_waiting_for_room` filters `queued_records` against
  `Account::note_ids()`, a `SELECT` per status read while the account is
  full. Fine at this size; it would want the engine to report the kind
  beside the id if the list grew.

---

## Rebased onto F108, before phase 4

`feat/F109-sync-surface` rebased from `64e6030` onto `a27ef6e` (F108).
The three WIP commits replayed as `2518129`, `c38e90e`, `d894a89`, in
the harness worktree
`{keepclone}/keepclone/.claude/worktrees/agent-a013b46987c854b4a`.

Every conflict was textual — two tasks appending to the same enums and
the same match arms. Nothing of F108's was renamed, reshaped or
reordered, and nothing of F109's was dropped.

```yaml
application/messages.rs:
  Command   F108's OpenNote..AttachmentBytes, then F109's Status,
            Schedule, Lifecycle, TransferPass
  Reply     F108's block kept in place (Refused, NoteRead, Edited,
            CaretHeld, CaretAt, Bytes); F109's Status, Schedule,
            TransferFinished, HeldRows, Notices appended after it.
            main's rustfmt wrapping taken for the variants F108
            re-wrapped
application.rs:
  the module doc list, the `pub use`, the struct fields and `new()`
  carry both. dispatch: F108's AttachmentBytes arm and F109's
  TransferPass/Lifecycle arms both sit above the moves_the_account
  guard; the read arms and the write arms are both arm groups.
  moves_the_account gains F108's Edit/Undo/Redo and F109's
  RetryHeld/AcknowledgeNotice
tests/application.rs:
  F108's two comments and F109's view_events helper both kept
tests/support/two_devices.rs:
  F108's attach change and F109's appended helpers both kept
keepclone-sync engine.rs / pass.rs:
  F108's seal_open_records / bring_due_forward and its step 7, and
  F109's counters and observations, merged without a clash
```

### The order of the events, fixed here

A command that writes, and a pass, answer in one order and the API page
says so: the views first (`ViewChanged`), then the open note
(`NoteChanged`), then the notices a pass raised (`NoticeRaised`), then
`StatusChanged` last. The status is the summary of where the account
stands once everything else has moved, so it is stated after what moved
and never before it.

### F108's and F107's assertions

**None of F108's needed touching.** `tests/application_editor.rs` reads
events through its own `note_events()` filter and asserts a
`ViewChanged` with `any`, so a `StatusChanged` beside them breaks no
assertion; `cargo test --test application_editor` is 27 passed on the
rebased tree without an edit. F107's `tests/application.rs` keeps the
minimal edit phase 1 made (the `view_events` helper and the two
skipping helpers), which the earlier handoff records.

### owes_edits against F108's seal

`SyncEngine::owes_edits()` reads `store::records_owing(db, None)`, which
is `due_at IS NOT NULL` with no time bound. F108's `bring_due_forward`
only moves a due date earlier; it never clears one. So an open note's
owed edit still answers `true` between the edit and the seal, the pass
that seals it clears `due_at` and the answer goes false, and the status
cannot say "everything is synced" while an edit is owed. No change
needed.

### The gate on the rebased tree, before phase 4

```yaml
cd core && cargo fmt --check:                              clean
cd core && cargo clippy --all-targets -- -D warnings:      clean
cd core && cargo test:                                     all green
                                                           (application 38,
                                                           application_editor 27,
                                                           application_sync 30,
                                                           application_rows 8)
cd core && cargo clippy --target wasm32-unknown-unknown \
    -p keepclone-wasm -- -D warnings:                      clean
cairn arch check:                                          10 notices, no error
du -sh core/target:                                        12G
```

---

## Phase 4, and the rebase onto T026

Phase 4 was written on the F108 base and then rebased onto `ac445e2`
(T026). To keep that a single conflict pass rather than four, the four
WIP commits were squashed onto `a27ef6e` first and the one commit
rebased; the branch is one commit, `89c78be`, on `ac445e2`.

### What phase 4 built

```yaml
core/crates/keepclone-core/src/account.rs:
  typed settings accessors over keepclone_document::Settings —
  trash_window_days / set_trash_window_days,
  snapshot_cadence_seconds / set_snapshot_cadence_seconds — and a
  private write_settings. recovery_kit_saved and
  mark_recovery_kit_saved already existed in account/keys.rs and are
  reused rather than restated
core/crates/keepclone-core/src/application/settings.rs (new):
  Settings, SetTrashWindowDays, SetSnapshotCadenceSeconds,
  MarkRecoveryKitSaved, SetNoteSort, TrashDueUnder; the bounds and the
  note_sort meta row
core/crates/keepclone-core/src/application/labels.rs (new):
  Labels, CreateLabel, RenameLabel, TrashLabel, RestoreLabel,
  PurgeLabel. No fold here at all
core/crates/keepclone-core/src/application/devices.rs (new):
  Devices, RenameDevice, RevokeDevice
core/crates/keepclone-core/src/application/notes.rs:
  trash_window_days reads the typed accessor; the string key and the
  duplicated default are gone
core/crates/keepclone-core/src/application/messages.rs:
  +14 Command, +5 Reply, +5 Failure variants, and Settings,
  AccountSettings, DeviceSettings, Label, Device
core/crates/keepclone-core/tests/application_account.rs (new):
  20 tests — the settings, the labels, the devices, and what a
  restarted shell is told
```

### Decisions beyond the plan, phase 4

```yaml
what a second Start re-announces:
  Start forgets what the last shell was told — SyncState.stated and
  SyncState.told_of — and states it again: one StatusChanged, and one
  NoticeRaised per copy nobody has acknowledged. An acknowledged notice
  is off the engine's ledger, so nothing already dealt with comes back.
  Start does NOT move the schedule: being in front of the user is what
  Lifecycle { Foreground } says, and a Start that quietly made a pass
  due would leave two commands claiming the same thing. Pinned by
  a_restarted_shell_is_told_the_status_without_waiting_for_a_change,
  a_restarted_shell_hears_a_notice_it_never_acknowledged and
  a_restarted_shell_hears_no_notice_it_already_acknowledged
the event order, and it is on the API page:
  ViewChanged, then NoteChanged, then NoticeRaised, then StatusChanged.
  The status is the summary of where the account stands once everything
  else has moved
the bounds are 1..=365 days and 1..=3600 seconds:
  the plan says "bounded, not a closed set" and names no numbers. A
  window of 0 days is not a trash; past a year nothing would act on it.
  A cadence of 0 seals on every keystroke; an hour is longer than an
  edit may sit on one device while the app is open
the note sort is stored as the vocabulary's own JSON:
  under the meta key `note_sort`, beside status.rs's `watching_since`.
  A value this build cannot read falls back to the shipped default
  (LastEdited, newest first) rather than refusing — the trash window's
  rule
a revoke reads the device list before it sends anything:
  the row id is the server's and `current` is only on the listing, so
  refusing this device and refusing an unknown row both need the list.
  The cost is one GET before the DELETE; the gain is that neither
  mistake revokes anything on the way to being answered
TrashDueUnder counts against the window in force:
  a note already outside it is in no view, so shortening the window
  takes nothing further from it. A window at least as long as the
  current one counts zero
Application::lifecycle renamed to shell_lifecycle:
  T026 landed Application::lifecycle for the account's lifecycle
  commands. Two different things called lifecycle on one type; mine is
  about the process in front of the core, T026's about the account
  behind it, and the names now say so
```

### The rebase onto T026

```yaml
messages.rs:
  five conflicts, all two tasks appending to the same list: Command,
  Reply, Failure, CoreEvent and the types at the tail. T026's set
  first, F109's after. Nothing renamed or reshaped
application.rs:
  the mod lines, the pub use, and dispatch. T026's
  `other if lifecycle::owns(&other)` arm stays first and F109's async
  arms (TransferPass, Lifecycle, Devices, RevokeDevice) follow it
application-api.md, architecture.md, the slice page, ADR-0038:
  both tasks' sections kept; the built_note and the index rows name
  F107, F108, F109 and T026
```

### Two interactions with T026 that a merge would not have found

**`Session::start` swallowed what the application announced.** It ran
`application.dispatch(Start)` for the refusal and then answered
`(Reply::Started, self.moved_to(settled))`, dropping the events. So the
status and the unacknowledged notices reached nothing: the `Session` is
the entry point a shell holds. `session.rs` now carries them out behind
its own `PhaseChanged`. Pinned by
`a_restart_over_an_open_account_carries_the_status_it_announces`.

**`says_signed_out` saw only one of the two passes.** A transfer pass
answers `TransferFinished { transfer }` and not `PassFinished`, so a
401 on a picture upload left the session holding a token the server had
stopped honouring. One match arm added. Pinned by
`a_transfer_pass_that_ends_signed_out_reaches_the_same_place`.

The devices and revoke commands need no such arm: a 401 becomes
`AccountError::SignedOut`, which `refusal()` already maps to
`Failure::SignedOut`. `Status.account_state = SignedOut` is a read and
is not a shape the session watches — correctly, since the pass that
learns it answers `PassFinished { SignedOut }` in the same breath.

### Test assertions touched, and whose

```yaml
tests/application.rs (F107's, edited in phase 1 already):
  a_view_dropped_by_a_start_is_refused_and_follows_nothing —
  `assert!(on_start.is_empty())` became
  `assert!(view_events(&on_start).is_empty())`. The claim is about the
  views a Start drops; Start now also announces the status
tests/application_editor.rs (F108's):
  NOT edited. It reads events through its own note_events() filter and
  asserts a ViewChanged with `any`, so a StatusChanged beside them
  breaks nothing; 27 passed unedited
tests/session.rs (T026's):
  the sanctioned additive edit — account_commands() gains Status,
  Schedule, Lifecycle, HeldRows, Notices, Settings, Labels and Devices,
  one per group, so the routing rule is asked about them too. Beyond
  that: a_restart_drops_the_editor_sessions_and_keeps_the_account_open
  reads its vector through a new phase_events() filter instead of
  asserting it empty — the claim is "the account did not move phase" and
  is unchanged — and two tests were added for the two interactions
  above, with one arrangement helper
```

### The whole gate, on the final tree

```yaml
cd core && cargo fmt --check:                              clean
cd core && cargo clippy --all-targets -- -D warnings:      clean
cd core && cargo test:                                     all green
cd core && cargo clippy --target wasm32-unknown-unknown \
    -p keepclone-wasm -- -D warnings:                      clean
cairn arch check:                                          10 notices, no error
```

### The live run

Taken, against a stack of this branch's own — `-p keepclone-f109`,
`WEB_PORT=9091 BACKEND_PORT=8091`, backend and database only — and
taken down with `down -v`. All four files, 31 tests, passed.

**The three known-red tests are green on a clean stack.**
`a_label_deleted_for_good_leaves_no_copy_of_its_name` and both horizon
tests pass here. They fail identically against the machine-wide stack
with and without F108, so what they report is that stack's state and
not a defect in `main` — nothing for this task to fix, and nothing to
file against the code.
