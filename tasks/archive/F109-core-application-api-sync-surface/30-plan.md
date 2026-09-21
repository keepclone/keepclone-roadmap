# Plan

> **How this task is worked.** It is executed in an isolated harness
> worktree that does **not** sit beside the store, so `.cairn/roady.yml`'s
> `store: ../roadmap` resolves to nothing. Every read runs as
> `roady task path F109 --roadmap {keepclone}/roadmap`.
> The executor runs **no** status-writing roady command (`task start`,
> `task review`, `task accept`) and commits **nothing** in the store —
> the lead does both from the checkout beside it. The task branch is the
> executor's: `git switch -c feat/F109-core-sync-surface main`.
> **If the permission system refuses a git command, stop and report it**
> rather than finding another route.
>
> **Disk is what limits this machine, not CPU.** Build one `core/target`,
> never a second, and report `du -sh core/target` in `50-result.md`.
> Bring the compose stack up **only** with `-p` and moved ports (below);
> never `docker compose up --build` without `-p`, which replaces the
> machine-wide stack every other worktree runs against.

---

# Open to veto

The choices preparation made that a maintainer might overturn. Each is
argued where it belongs below; this list is the index.

```yaml
lifecycle is a command and not a trait:
  so ADR-0038's port list goes from five to three (F108 drops Image,
  this drops Lifecycle) and the old criterion "a Lifecycle port exists
  with a hand-written fake" is gone. A trait would be a callback into a
  shell, which is the shape F108 removed for Image
connectivity is not fed at all:
  no port, no command. Offline is derived from the pass. The Dart
  client never had a reachability API, and a shell that knows the
  network returned asks for a pass
the activity axis is reported after the pass, not during it:
  a serialized command API cannot say what a pass is doing while it
  runs. Cost: on a slow link the pulse is seen after the pass where the
  Dart client saw it during. ADR-0032 r5's one-second floor is what
  makes it visible either way
the note sort order is the core's, theme and columns are the shell's:
  sort feeds a projection, the other two draw nothing the core owns.
  Cost: one small `meta` pass-through on the engine
"last synced" is the last pull that drained, not the last whole pass:
  the Dart tracker stamped it on a completed pass. ADR-0032 §6 asks the
  inbound question — "since when may this device not be seeing other
  devices' changes" — and `sync_cursor.last_pull_at` already answers it
  durably, so no column is added
a settings value is bounded, not a closed set:
  the core refuses 0 and anything past a sanity bound; the three trash
  windows and four cadences stay the shell's menu. Enforcing the closed
  set in the core would make adding a fourth choice a core change
`error_type` stays a `String`:
  it is an open set the server also writes, and the shell never
  branches on it — the core derives the remedy. The shell displays it
  and puts it in a bug report
a device's timestamps stay `String`:
  the server sends RFC 3339 and nothing in the core parses one. Making
  them millis means a date dependency this task is told not to add
revoking the device that is asking is refused:
  signing this device out is a different act with different
  consequences, and it is F111's path. Keep's list offers both and
  words them differently
held rows stay on the status surface; only the horizon copy is a notice:
  the description's "a held row" as a notice would say the same thing
  twice, and the engine's notices table holds copies only
a failed reprojection is NOT carried here:
  F107's reviewer found that a view whose projection fails keeps its
  old cards and tells nobody. ADR-0032's axes have no cell for "this
  device's database would not read", and putting one there would make
  the sync screen report a storage defect under "what is set aside". It
  becomes a follow-up (see Risks)
a rank that will not compute stays `Failure::Internal`:
  F107 left this for this task to unpick. It is reachable only by a
  shell naming two neighbours that are not in that order — a shell
  defect, not a state a list branches on. Unpicked, and left as it is
```

---

# Analysis

## What the facade and the engine have today

```yaml
core/crates/keepclone-core/src/account.rs (591):
  bootstrap, sync_pass, flush_on_exit, status -> AccountStatus
  { account_state: String, queued: usize, held: Vec<HeldRow>,
    quarantined: Vec<QuarantinedRow>, last_completed_pass: Option<i64> }
  HeldRow.reason / .kind and QuarantinedRow.kind are Strings restated
  from the engine's enums. settings_get/settings_set take a string key
core/crates/keepclone-core/src/account/attachments.rs (213):
  transfer_pass -> TransferOutcome { uploaded, downloaded, freed, ended },
  retry_refused_attachments, attachments_not_on_device
core/crates/keepclone-core/src/account/labels.rs (285):
  labels() -> BTreeMap<id, LabelEntry>, resolve_label, create/rename/
  trash/restore/purge, device_names, rename_device, fork_notices,
  acknowledge_fork_notice
core/crates/keepclone-core/src/account/devices.rs (140):
  devices() and revoke_device(row_id) — both async, both hit the server;
  api_keys, mint_api_key, revoke_api_key
core/crates/keepclone-sync/src/status.rs (162):
  PassOutcome, AccountState { Ok, Full, UpgradeRequired, SignedOut },
  HoldReason { FrozenByQuarantine, RejectedPermanently,
  NeedsANewerWriter }, HoldDetail, QuarantineDetail, SyncStatus,
  ForkNotice { note_id, copy_id, cause }, error_types (10 constants)
core/crates/keepclone-sync/src/engine.rs (724):
  retry_rejected() — releases every rejected-permanently row, of every
  record; set_keyring / set_token retry the quarantine; status()
core/crates/keepclone-sync/src/pass.rs (280):
  stopped() — UpgradeRequired and SignedOut stop a pass; the cursor row
  carries account_state and last_pull_at, both durable
```

**Nothing anywhere under `core/` knows the two axes.** There is no
`Activity`, no `Health`, no `Loudness`, no `Severity`, no `Remedy`, and
no schedule of any kind. `Account::status()` is the raw ledger.

**Three things the engine knows and does not say.** A pass's
`PassOutcome` does not say whether the pull delivered rows this device
did not write or whether a batch went out — which is what ADR-0032 §4's
rule of work needs. `SyncStatus` carries a `queued` count but not the
record ids behind it — which is what the marker slot needs while an
account is full. And nothing above the engine can read a `meta` row,
because `SyncEngine` takes the `Storage` by value and keeps it
`pub(crate)`.

## The Dart schedule, read as the specification

From `frontend/lib/sync/domain/sync_scheduler.dart` and
`frontend/doc/architecture/sync-scheduler.md`:

```yaml
the loop:         Timer.periodic, 5 s, started when the activation
                  becomes Active, cancelled on suspension, on dispose
                  and on a 426
next attempt at:  tickedAt + 5 s; null with no timer. Arithmetic, and
                  deliberately not on the status, because the status is
                  compared by value (ADR-0032 §7)
one tick, two passes:
                  the transfer pass starts first and is not awaited; the
                  record flush follows. Each has its own in-flight
                  guard, so a tick during a 10 MB upload still pushes
                  the edit typed meanwhile
the skip reasons: suspended (no session or no keyring), alreadyRunning,
                  disposed, updateRequired, timedOut (the exit window)
the API floor:    a 426 cancels the timer and raises a standing
                  updateRequired flag; every later attempt is skipped.
                  Cleared by the next activation
the exit:         makeBufferedEditsDurable() THEN flushNow(), the order
                  load-bearing — the flush makes rows and the push
                  carries them. Bounded at 2 s where the platform asks
                  (desktop), started and not awaited where it tells
                  (hidden). No transfer pass on the way out
no retry cap:     nothing counts attempts. Records retry every tick;
                  the only back-offs are per-blob (5 s doubling to
                  5 min) and the full-account re-read (1 min), and both
                  are already inside the engine
offline:          derived. Every transport failure becomes a refusal
                  with no status, which classifies as unreachable. There
                  is no reachability API anywhere in the tree
```

Of that list, `alreadyRunning`, `disposed` and the two in-flight guards
are **the binding's**, not the core's: `dispatch` is serialized by the
actor that owns it, so a second pass cannot start while one is running.
The exit's 2 s bound is the shell's too — the core seals and sends, and
how long a close button waits is the platform's question (ADR-0021's
2026-08-10 revision).

## The Dart status, read as the specification

From `frontend/lib/sync/domain/sync_status.dart` (`SyncStatus.from`,
`_healthOf`, `_systemicRows`, `_loudnessOf`, `_remedyOf`) and
`sync_status_tracker.dart`. This is the derivation, and it ports
verbatim:

```yaml
since    = last_synced_at ?? watching_since
stale    = now - since > 24 h
stuck    = now - since > 7 d

health, worst first:
  broken  if update_required or account_full or held.any or quarantined.any
  blocked if last_attempt_failed or is_offline or stale
  healthy otherwise

a row is systemic if its record kind is settings or devices, or if the
  kind is not known at all — a row that never opened far enough to say
severity = systemic if update_required or any systemic row, else local

loudness = alarm            if account_full         (overrides the ladder)
           calm             if healthy
           warn             if broken and local
           alarm            if broken and systemic
           alarm            if blocked and stuck
           warn             if blocked and stale
           calm             if blocked

remedy, first match wins:
  1 update_required                                    -> UpdateTheApp
  2 a hold needs-a-newer-writer, or an error type is
    newer-payload-generation or unknown-type           -> UpdateTheApp
  3 account_full                                       -> FreeSpace
  4 a hold rejected-permanently, or an error type is
    malformed-envelope / malformed-payload             -> Report
  5 anything else                                      -> SyncNow
  and Remedy::None when health is healthy
systemic_remedy = the same ladder over the systemic rows alone, with
  account_full excluded; None when severity is local
```

Two Dart facts do **not** port. `frozenByOwningDomain` — the one hold
that is not a fault, filtered out of health, severity, remedy and the
screen — does not exist in the core: ADR-0028's 2026-09-17 revision
dropped it, and there are three reasons, all of them faults. And
`SyncSkipped`/`SyncOutcome` are the scheduler's own vocabulary; the
core's `PassOutcome` already says the same five things.

Severity per record kind is `note: local`, `labels: local`,
`settings: systemic`, `devices: systemic`
(`frontend/lib/notes/domain/note_record_handler.dart:52` and the three
beside it). A kind that is `None` counts systemic.

## What ADR-0032 forbids on the status

**Nothing that moves with the clock.** `next_attempt_at`, the account's
storage figure and the pending-upload lists are all deliberately
*beside* the status in Dart, because the status is compared by value so
a five-second republish does not rebuild the notes grid. So the schedule
is its own reply here, and the account's storage figure is not in this
task at all — ADR-0032's own revision says it is read when the screen
opens and never carried.

`is_stale` and `is_stuck` are booleans and not durations, which is why
they may ride along: they change at two instants the core can name in
advance, which is exactly what `next_status_change_at` is for.

---

# Implementation Strategy

## Where it lives

Six new files under `src/application/`, one per subject, so the only
edits to files `F108` and `T026` also touch are additive hunks:

```text
src/application/sync.rs      the schedule, lifecycle, the two passes
src/application/status.rs    the two axes, severity, loudness, remedy,
                             the activity latch, stale and stuck
src/application/rows.rs      held and quarantined rows, retry, notices
src/application/settings.rs  the account's settings and this device's
src/application/labels.rs    the label commands
src/application/devices.rs   the device commands
```

Tests go in two new files, so `tests/application.rs` — which `F108` may
grow — is not touched:

```text
tests/application_sync.rs     phases 1-3
tests/application_account.rs  phase 4
```

Each declares the fixture with
`#[path = "support/two_devices.rs"] mod two_devices;`, as
`tests/application.rs` does.

## The vocabulary this adds

Every one of these is a **new variant or a new type**. No existing
variant changes shape, no field is added to one, and `messages.rs` stays
free of `cfg`, of `usize`, of `Range` and of any document import.

```rust
// --- Command, appended ---
Status,
Schedule,
Lifecycle { event: LifecycleEvent },
TransferPass,
HeldRows,
RetryHeld { record_id: String },
Notices,
AcknowledgeNotice { copy_id: String },
Settings,
SetTrashWindowDays { days: u32 },
SetSnapshotCadenceSeconds { seconds: u32 },
MarkRecoveryKitSaved,
SetNoteSort { sort: ViewSort },
TrashDueUnder { days: u32 },
Labels,
CreateLabel { name: String },
RenameLabel { label_id: String, name: String },
TrashLabel { label_id: String },
RestoreLabel { label_id: String },
PurgeLabel { label_id: String },
Devices,
RenameDevice { device_id: String, name: String },
RevokeDevice { device_row_id: String },

// --- Reply, appended ---
Status { status: Status },
Schedule { schedule: Schedule },
TransferFinished { transfer: Transfer },
HeldRows { held: Vec<HeldRow>, quarantined: Vec<QuarantinedRow> },
Notices { notices: Vec<Notice> },
Settings { settings: Settings },
TrashDueUnder { count: u32 },
Labels { labels: Vec<Label> },
LabelCreated { label_id: String },
Devices { devices: Vec<Device> },

// --- Failure, appended ---
NoSuchLabel { label_id: String },
LabelNameEmpty,
LabelNameInUse { name: String },
NoHeldRow { record_id: String },
NoSuchNotice { copy_id: String },
NoSuchDevice { device_row_id: String },
ThisDeviceCannotBeRevoked,
/// A number the setting will not take, with the bounds the core keeps,
/// so a shell can say what it should have sent.
OutOfRange { value: i64, least: i64, most: i64 },

// --- CoreEvent, appended ---
NoticeRaised { notice: Notice },
// StatusChanged already exists and is raised by this task.

// --- the types ---
pub enum LifecycleEvent { Foreground, Background, GoingAway }

pub struct Schedule {
    /// When the core wants `SyncPass` sent. `None`: no pass is due
    /// until something changes — signed out, below the API floor, or
    /// in the background.
    pub next_pass_at: Option<i64>,
    pub next_transfer_at: Option<i64>,
    /// When the core's own answer changes with nothing happening: the
    /// activity floor lapsing, the stale or the stuck boundary.
    pub next_status_change_at: Option<i64>,
}

pub struct Status {
    pub activity: Activity,
    pub health: Health,
    pub loudness: Loudness,
    pub severity: Severity,
    pub remedy: Remedy,
    pub systemic_remedy: Remedy,
    pub account_state: AccountState,
    /// Rows waiting to be sent, held ones included — the badge.
    pub queued: u32,
    pub held_count: u32,
    pub quarantined_count: u32,
    /// Only while the account is full; empty otherwise (ADR-0032).
    pub notes_waiting_for_room: Vec<String>,
    pub has_undelivered_work: bool,
    pub last_synced_at: Option<i64>,
    pub is_stale: bool,
    pub is_stuck: bool,
    pub last_attempt_failed: bool,
    pub is_offline: bool,
    pub attachments_not_on_device: u32,
}

pub enum Activity { Idle, Downloading, Uploading }
pub enum Health { Healthy, Blocked, Broken }
pub enum Loudness { Calm, Warn, Alarm }
pub enum Severity { Local, Systemic }
pub enum Remedy { None, SyncNow, UpdateTheApp, FreeSpace, Report }
pub enum AccountState { Ok, Full, UpgradeRequired, SignedOut }

pub struct Transfer {
    pub uploaded: u32,
    pub downloaded: u32,
    pub freed: u32,
    pub outcome: PassOutcome,
}

pub struct HeldRow {
    pub record_id: String,
    pub record_kind: Option<RecordKind>,
    pub row_kind: RowKind,
    pub reason: HoldReason,
    /// The server's code, or the engine's, shown and reported and never
    /// branched on — the core derives the remedy.
    pub error_type: Option<String>,
    pub can_retry: bool,
}

pub struct QuarantinedRow {
    pub record_id: String,
    pub seq: i64,
    pub record_kind: Option<RecordKind>,
    pub row_kind: Option<RowKind>,
    pub error_type: String,
    pub app_version: String,
}

pub enum RecordKind { Note, Labels, Settings, Devices }
pub enum RowKind { Checkpoint, Delta }
pub enum HoldReason {
    FrozenByQuarantine, RejectedPermanently, NeedsANewerWriter,
}

pub struct Notice {
    /// The note, as the account holds it.
    pub note_id: String,
    /// The copy, holding what this device had.
    pub copy_id: String,
    pub cause: NoticeCause,
}
pub enum NoticeCause { Horizon }

pub struct Settings {
    pub account: AccountSettings,
    pub device: DeviceSettings,
}
pub struct AccountSettings {
    pub trash_window_days: u32,
    pub snapshot_cadence_seconds: u32,
    pub recovery_kit_saved: bool,
}
pub struct DeviceSettings { pub note_sort: ViewSort }

pub struct Label { pub id: String, pub name: String, pub trashed: bool }

pub struct Device {
    /// The account's row id — what a revoke names.
    pub id: String,
    /// The installation's own id — what a name is stored under.
    pub device_id: String,
    pub name: Option<String>,
    /// As the server timestamps it. Nothing in the core parses one.
    pub created_at: String,
    pub last_seen_at: String,
    pub current: bool,
}
```

Why each shape is the shape it is:

```yaml
Lifecycle is a command:
  the ports the core has — Http, Clock, SecureStore, Image — are traits
  it calls OUT through. Lifecycle is the shell telling the core, and a
  trait for it would be a callback into a shell: the shape F108 removes
  for Image, with the failing-callback-becomes-a-panic path U007 found.
  So ADR-0038's list drops it
Schedule is three absolute timestamps and no duration:
  ADR-0032 §7 keeps anything that moves with the clock off the status
  so a five-second republish is a no-op. A timestamp is stable; the
  shell subtracts
Status carries the derived answers, not the inputs:
  a shell that were handed the inputs would run the ladder itself, and
  two surfaces deriving it independently is the defect ADR-0032 r7
  exists to prevent one layer up
StatusChanged carries no payload:
  as F107 declared it. The shell asks Status and Schedule, which it
  would do anyway to redraw
the rows are typed, the error_type is not:
  reason, record kind and row kind are closed sets a shell switches on.
  error_type is an open set — ten constants here and whatever a server
  answers — and no shell branches on it, because the remedy is derived.
  It is displayed and it goes in a bug report (ADR-0024 §9)
nothing on a row can carry a payload:
  record id, seq, kind, reason, error type, app version. That is what
  makes "copy detail" safe, and it is ADR-0024 §9's own list
Settings is two structs and not one:
  "which are the account's and which are this device's" is the question
  this unit settles, and a type that says it cannot be got wrong
TrashDueUnder is a command:
  the settings screen warns before a shortened trash window takes notes
  away, and which notes would go is the retention rule — the core's
Devices carries both ids:
  the row id is what a revoke names and the device id is what a name
  joins on. Handing over one would make the shell guess
```

## The schedule

```yaml
INTERVAL_MILLIS: 5_000    # the loop the Dart scheduler ran
next_pass_at:
  None while account_state is SignedOut or UpgradeRequired — no pass
    runs until a token or an app version changes, and the engine
    already refuses one (pass.rs::stopped)
  None while the shell is in the background (ADR-0021: there is no
    background sync; the app syncs while it is open)
  else last_pass_at + INTERVAL, or now when no pass has run yet
next_transfer_at:
  the same rule and the same loop. The transfer pass is beside the
  record flush and never inside it (ADR-0014 §7), so it has its own
  due time and the shell may run the two independently
next_status_change_at: the earliest of
  the activity floor lapsing   (entered_at + 1_000) while not Idle
  the stale boundary           since + 24 h, if it is in the future
  the stuck boundary           since + 7 d,  if it is in the future
lifecycle:
  Foreground  a pass is due now; the schedule answers now
  Background  the exit flush runs, then no pass is due
  GoingAway   the exit flush runs; the schedule is unchanged, because
              the process is ending. How long to wait is the shell's
              (ADR-0021's 2 s is a statement about a close button)
```

`last_pass_at` is stamped when the `SyncPass` command is dispatched, as
the Dart tick stamped `tickedAt` at the top. One difference, accepted
and written on the page: a user-requested pass moves the next automatic
one to five seconds later, where `Timer.periodic` kept its own phase.

## The activity, and why it is reported after the pass

ADR-0032 §5 enters an activity at once and holds it for a second.
**A serialized command API cannot do the first half**: `dispatch` runs
the pass and answers, and there is no channel from inside it. So the
core decides what the pass *was* from what it moved, enters that when
the pass returns, and holds it for the floor:

```yaml
uploading   if the transfer pass sent a picture, else if the record
            pass pushed a non-empty batch
downloading if the pull delivered rows this device did not write
idle        otherwise — an attempt with no work reports nothing, which
            is ADR-0032 §4's rule of work and what keeps a five-second
            loop from strobing the icon
the floor:  1 s. A report inside a floor does not extend it, and only
            the last report survives it. Idle gets no floor. Health is
            never latched — a pass that pulled a page and then failed
            answers Blocked, because health renders first
```

Cost accepted, and on the page: on a slow link the pulse is seen after
the pass where the Dart client saw it during. The floor is what makes
the state visible at all (ADR-0032 r5), so it is visible either way; and
the alternative — a shell inferring activity from a command in flight —
is a rule in a shell, which P001 refuses.

## What the engine has to start saying

Six additive changes to `keepclone-sync`, none of them behavioural:

```yaml
SyncStatus.last_pull_at: Option<i64>:
  already on the cursor row and already durable. It is the inbound
  question ADR-0032 §6 asks, so it is what "last synced" means here
SyncStatus.queued_records: Vec<String>:
  the distinct record ids of unheld outbox rows, from the same walk
  status() already does. It is what the card's marker slot needs while
  an account is full, and ADR-0032's revision says those ids ride on
  the status only then
SyncEngine::meta / set_meta:
  a row of this device's own `meta` table, for a caller above the
  engine that holds no Storage — the engine takes it by value. Two
  keys: this device's note sort order, and the instant it first
  started watching
SyncEngine::owes_uploads() -> bool:
  some record names a blob this device holds and the account has not
  refused as too large (blobs::pending). Half of
  has_undelivered_work; the other half is queued > 0
SyncEngine::last_pass_moved() -> PassMoved { received, sent }:
  counters kept by the pull and the push of the pass that just ran.
  Nothing else can answer ADR-0032 §4's rule of work
SyncEngine::retry_rejected_record(record_id):
  retry_rejected() releases every rejected-permanently row of every
  record; the screen offers a retry per record
```

## The rows are restated twice, on purpose

`account.rs` carries `HeldRow.reason: String`, `.kind: String` and
`.record_type: Option<String>` — the engine's enums stringified. The
application cannot parse those back without re-implementing
`HoldReason::from_name`, which is `pub(crate)` to the engine and is
exactly where two spellings drift apart. So:

```text
keepclone-sync      HoldReason, RecordType, RowKind        the engine's
account.rs          HoldReason, RecordKind, RowKind        restated, typed,
                      on HeldRow and QuarantinedRow          native
messages.rs         HoldReason, RecordKind, RowKind        plain serde data,
                                                             no cfg
application/rows.rs the conversion between the last two
```

Two restatements, as `PassOutcome` already is: the slice's rule is that
a binding matches on the facade's enums and never on the engine's, and
`messages.rs`'s rule is that it carries no `cfg` and no engine import,
so a browser build compiles it. The conversion is hand-written beside
`Application`, as `outcome_of` already is. `AccountStatus`'s two String
fields go with them.

## Settings, typed all the way down

`keepclone_document::Settings` already has `trash_window_days()`,
`snapshot_cadence_seconds()`, `recovery_kit_saved()` and their setters,
with the defaults (7 days, 5 seconds) on the type. What is missing is a
typed way through the facade: `Account::settings_get(key)` is the string
API and `application/notes.rs` reads `"trash_window_days"` through it.

So `account.rs` gains typed accessors over `Settings::over(...)` —
`trash_window_days`, `set_trash_window_days`, `snapshot_cadence_seconds`,
`set_snapshot_cadence_seconds`, `recovery_kit_saved`,
`mark_recovery_kit_saved` — and `application/notes.rs`'s
`trash_window_days` calls the first of them. The string constant and the
duplicated default in `notes.rs` go. `settings_get`/`settings_set`
themselves stay public: `tests/live_sync.rs` and `tests/account.rs`
drive the settings record generically through them, and they are not the
surface a shell sees.

The device's half lives in `meta`, through the engine's new
pass-through: `note_sort` is the serialized `ViewSort`, and a value this
build cannot read falls back to the shipped default rather than
refusing — the Dart rule, and the same one the trash window already
follows.

## Labels, without a second fold

`Labels::create` answers `None` for an empty name **and** for a name an
active label already answers to; `rename` answers `false` for an empty
name, for a purged label and for a name another label holds. Telling
those apart needs the document crate's own name fold — case folded, `ß`
as `ss`, **accents kept** — which is *not* `name_order.rs`'s fold, which
strips accents for sorting. Two folds that must not be confused.

So the application never folds a name. It decides the cases it can
decide locally and reads the rest off the facade:

```yaml
CreateLabel:
  name.trim().is_empty()        -> Failure::LabelNameEmpty
  create_label answers None     -> Failure::LabelNameInUse { name }
  otherwise                     -> Reply::LabelCreated { label_id }
                                   (which may be a trashed label
                                   restored under its own id, with its
                                   notes)
RenameLabel:
  name.trim().is_empty()        -> Failure::LabelNameEmpty
  resolve_label answers None    -> Failure::NoSuchLabel { label_id }
  rename_label answers false    -> Failure::LabelNameInUse { name }
Trash / Restore / Purge:
  resolve_label answers None    -> Failure::NoSuchLabel { label_id }
  otherwise                     -> Done
Labels:
  the active and trashed entries, ordered by name_order.rs's fold — the
  same order the card's label strip already uses. Merged and purged
  entries are in no list: an alias is not a label a screen shows
```

## Devices

`Account::devices()` and `revoke_device(row_id)` are async and reach the
server, so they go in `dispatch`'s async half beside `SyncPass`. A 404
on the revoke already answers `false`, which is what a device revoked
from somewhere else looks like: that becomes
`Failure::NoSuchDevice { device_row_id }` rather than a silent success.

`RenameDevice` is a record edit and not a call, and it cuts the devices
record's history so the old name is in no row the account keeps.

**Revoking the device that is asking is refused.** Signing this device
out is a different act — the database is emptied, the notes stay — and
it is `F111`'s path through `Enrolment::sign_out`. Keep's own list words
the two differently for the same reason.

## The events

```text
after every command that writes the account, and after every pass:
  reproject(origin)   -> the ViewChanged events F107 built
  restate()           -> at most one StatusChanged, when the status or
                         the schedule differs from what was last
                         answered
after a pass:
  one NoticeRaised per notice the pass created
```

`restate()` runs only where the status can have moved — a write (which
queues an outbox row, so the badge moves), a pass, a transfer, a
lifecycle event, a retry, an acknowledge. A read raises nothing, so
`ViewWindow` does not cost a status transaction. That is the same
predicate `dispatch` already branches on, widened by the async arms.

## What this task does not own

The thread, the mailbox, the reply channel, the event sink, the runtime
and the timer are the bindings' and the shells' — `F110` on the phone,
`F099` in the browser. So are the in-flight guards the Dart scheduler
carried (`alreadyRunning`, `disposed`), because `dispatch` is
serialized by whoever owns it. What the indicator, the sync screen and
the copy review *look like* is `F115`'s; this task owns only the data
they draw.

---

# Files to Modify

```yaml
new, the API:
  core/crates/keepclone-core/src/application/sync.rs
      the schedule, the lifecycle command, the two passes, restate()
  core/crates/keepclone-core/src/application/status.rs
      the two axes, severity, loudness, remedy, the activity latch,
      stale and stuck, watching_since
  core/crates/keepclone-core/src/application/rows.rs
      held and quarantined rows, the per-record retry, the notices
  core/crates/keepclone-core/src/application/settings.rs
      the account's settings and this device's, and TrashDueUnder
  core/crates/keepclone-core/src/application/labels.rs
  core/crates/keepclone-core/src/application/devices.rs
new, tests:
  core/crates/keepclone-core/tests/application_sync.rs
  core/crates/keepclone-core/tests/application_account.rs

changed — SHARED with F108 and T026; additive hunks only:
  core/crates/keepclone-core/src/application/messages.rs
      +23 Command variants, +10 Reply variants, +8 Failure variants,
      +1 CoreEvent variant, and the new types appended after Heading.
      Nothing existing changes shape
  core/crates/keepclone-core/src/application.rs
      +6 `mod` lines (cfg'd like the others), +the new names on the
      `pub use`, one arm group in `dispatch`'s async half, one arm
      group in `write`, the new writes in `moves_the_account`, and the
      reproject tail factored so an async write can follow it too
  core/crates/keepclone-core/tests/support/two_devices.rs
      helpers appended at the end: a pass that fails, a held row, a
      quarantined row, a status read
  core/doc/architecture/application-api.md
      the "What is built" box, and the new sections appended
  core/doc/architecture.md
      the index row's wording, and any new trap in the traps paragraph
  core/doc/slices/application/application.md
      the six new files and the two test files in the map
  doc/adr/0038-one-rust-core-and-a-shell-per-platform.md
      built_note, and the port line in the diagram (line 172).
      **F108 edits the same two places to drop `Image`** — see
      Boundaries for what the merged text says

changed — this task's alone:
  core/crates/keepclone-core/src/account.rs
      the typed settings accessors over keepclone_document::Settings;
      HoldReason, RecordKind and RowKind restated here, so HeldRow and
      QuarantinedRow stop carrying Strings; AccountStatus gains
      last_pull_at and queued_records as the engine's new fields arrive
  core/crates/keepclone-core/src/lib.rs
      the three new facade enums on the re-export list beside HeldRow
  core/crates/keepclone-core/tests/account.rs
      one assertion: `status.account_state` is a value and not "ok".
      The only existing test any of this reaches
  core/crates/keepclone-core/src/application/notes.rs
      trash_window_days reads the typed accessor; the string key and
      the duplicated default go
  core/crates/keepclone-sync/src/status.rs
      SyncStatus.last_pull_at, SyncStatus.queued_records, PassMoved
  core/crates/keepclone-sync/src/engine.rs
      meta / set_meta, owes_uploads, last_pass_moved,
      retry_rejected_record, and the two new SyncStatus fields filled
  core/crates/keepclone-sync/src/pass.rs
  core/crates/keepclone-sync/src/push.rs
  core/crates/keepclone-sync/src/fetch.rs
      the received and sent counters PassMoved reports
  core/crates/keepclone-sync/src/blobs.rs
      whatever owes_uploads reads, if pending() does not already say it
  core/doc/architecture/sync.md
      what the engine now says about a pass, beside "how a status is
      classified"
  doc/adr/0032-what-the-app-says-about-sync.md
  doc/adr/0028-outbox-gate.md
  doc/adr/0024-unapplicable-records-are-quarantined.md
      one path each added to `binds:`, because the rule each states now
      governs core code. No rationale, status or other field is touched
```

---

# Task Checklist

Four phases. Each ends compiling, green and formatted, with a handoff
entry in `40-log.md` naming what is done and what the next phase starts
from — so a second executor can pick the task up without reading the
diff. **Do not start a phase before the one before it is green.** Run
the whole gate at the end of each phase; run the live tests once, in
phase 4.

## Phase 1 — what the engine says, the schedule, and lifecycle

- [x] Establish the baseline: every gate line below, run before the
      first edit, recorded in `40-log.md`.
- [x] The engine's six additions, each with a test in
      `keepclone-sync`'s own suite where one is cheap.
- [x] `messages.rs`: `LifecycleEvent`, `Schedule`, `Transfer`, and the
      commands and replies of this phase.
- [x] `application/sync.rs`: the schedule rule, `Command::Lifecycle`,
      `Command::Schedule`, `Command::TransferPass`, and `restate()`
      raising at most one `StatusChanged`.
- [x] Claims to pin: a pass is due five seconds after the last one and
      not sooner; no pass is due while signed out, while below the API
      floor, or in the background; foreground makes one due now;
      background and going away each seal and send what is owed; the
      core holds no timer and no thread, which the test shows by moving
      the fixture's clock and asking again; a command that writes
      raises one `StatusChanged` and a command that reads raises none.

## Phase 2 — the status

- [x] `messages.rs`: `Status`, the five enums, `AccountState`.
- [x] `application/status.rs`: health, severity, loudness and the two
      remedies, ported from `sync_status.dart`; the activity latch;
      `is_stale` / `is_stuck` over `last_pull_at` and `watching_since`;
      `next_status_change_at` naming the next boundary.
- [x] Claims to pin, each a cell of ADR-0032 rather than a method call:
      a healthy idle account with nothing queued is calm; queued work
      is not a health question; a failed attempt is blocked and calm
      until 24 hours, warn after it and alarm after seven days; a held
      row on a note is broken and warn, on the settings record broken
      and alarm, and a quarantined row whose kind nobody could read is
      alarm too; a full account is alarm whatever the severity says;
      the remedy ladder answers the first rung that matches, and the
      systemic remedy is `None` while the severity is local.
- [x] **A status that says synced when it is not is the permanent
      failure this phase settles.** Pin: a pass that pulled a page and
      then failed answers `Blocked` and not `Downloading`, because
      health is never latched; `last_synced_at` moves only when the
      pull drained; and an account with rows queued never answers a
      status a shell could draw as "everything is synced".
- [x] The activity floor: an activity is entered when the pass returns
      and still stands a moment later, is gone once the floor has
      passed, and `next_status_change_at` named the instant it went.

## Phase 3 — held rows, the quarantine, and the notices

- [x] `messages.rs`: `HeldRow`, `QuarantinedRow`, `RecordKind`,
      `RowKind`, `HoldReason`, `Notice`, `NoticeCause`.
- [x] `application/rows.rs`: `HeldRows`, `RetryHeld`, `Notices`,
      `AcknowledgeNotice`, and `NoticeRaised` raised by a pass.
- [x] Claims to pin: each of the three hold reasons reaches a shell
      typed, with the record kind typed beside it and the error type
      verbatim; no field of either row can carry a payload (a note's
      text appears nowhere in a row, driven through the real path and
      not asserted on the type); `can_retry` is true for a
      rejected-permanently row and false for a frozen one, because a
      frozen row clears when the fact behind it does; a retry on a
      record with no rejected row is refused rather than silently
      doing nothing; a retry that succeeds takes the row off the list
      and moves the status.
- [x] A horizon copy raises one `NoticeRaised`, the notice names the
      note and the copy, acknowledging it takes it off the list, and
      acknowledging one twice is refused. The two-device fixture and
      the horizon are what `keepclone-sync`'s own fork tests already
      arrange; reuse that arrangement rather than inventing one.

## Phase 4 — settings, labels, devices, and the pages

- [ ] `account.rs`'s typed settings accessors, and
      `application/notes.rs` reading the first of them; the string key
      and the duplicated default gone.
- [ ] `application/settings.rs`, `labels.rs`, `devices.rs` and their
      commands.
- [ ] Claims to pin: the settings answer says which half is the
      account's and which this device's; a setting written on one
      device is read on the other after a pass, and the device's note
      sort is not; a value outside the bounds is refused and writes
      nothing; choosing the value already in force writes nothing, so
      an account that never changed a setting still has no settings
      record; `TrashDueUnder` counts what a shorter window would take
      and counts nothing under the current one.
- [ ] **A label that loses a name is the permanent failure this phase
      settles.** Pin: creating a label whose name an active one already
      answers to is refused and writes nothing; creating one whose name
      a *trashed* label answers to restores that label under its own
      id, with the notes that carried it; renaming onto a name another
      label holds is refused; an empty name is refused on both; a purge
      takes the name off every note and out of the record's history.
- [ ] **A device revoked by mistake is the permanent failure this phase
      settles.** Pin: a revoke names the row id the listing carries and
      never the device id; the device that is asking cannot revoke
      itself; a row the account no longer has answers `NoSuchDevice`
      and revokes nothing; a name survives a revocation and comes back
      with a device that enrols again under the same id.
- [ ] The pages: `application-api.md` gains the schedule, the status
      and its ladder, the rows, the notices and the three subjects,
      with a `trap:` block on each thing that surprises — at least that
      the activity is reported after the pass, and that a label name is
      folded by the document crate's rule and not by `name_order.rs`.
      `sync.md`, the index row, the slice map, the three `binds:`
      additions, and ADR-0038's two places.
- [ ] The whole done gate, the live run, then `du -sh core/target` into
      `50-result.md`.

---

# Boundaries

- **`core/bindings/flutter/**` and `core/bindings/wasm/**` are not
  touched and nothing generated is regenerated.** `api.rs` and the
  committed halves are `F110`'s, and that is serial on purpose. The
  wasm clippy line compiles a binding; it does not edit one.
- **`core/Cargo.toml`, `core/Cargo.lock` and `rust-toolchain.toml` do
  not move.** No new dependency. `serde` and `thiserror` are already
  there for both targets, and nothing here needs a date library — which
  is why a device's timestamps stay as the server sent them.
- **`frontend/**` is read-only reference.** Not one file under it
  changes, `sync-scheduler.md` and `sync-status.md` included. `F117`
  deletes the tree.
- **The editor session is `F108`'s.** Do not touch `NoteOperation`,
  `open_note`, `close_note`, `edit_note`, `note_anchor`, `note_resolve`
  or `refresh_open_notes`; do not add `Command::Edit` or
  `Command::OpenNote`; do not raise `NoteChanged`, which F108 owns; and
  do not fix the open-note seal, which is F108's defect. The per-note
  reads a copy review needs come from F108's `Note`, not from a shape
  invented here.
- **`Enrolment`, the passphrase, the recovery kit, the API keys and
  `sign_out` are not in this task.** They are the account lifecycle's
  half of the application API and nothing has been asked to build it;
  see Risks. Do not add commands for them, and do not change
  `enrolment.rs` — `T026` is on that file in parallel.
- **`tests/application.rs` is not edited**, and neither is
  `tests/support/mod.rs`. `F108` grows the first; this task's tests go
  in two files of their own.
- **`Account`'s existing public methods keep their behaviour.**
  `settings_get` / `settings_set` stay public and unchanged —
  `tests/live_sync.rs` and `tests/account.rs` drive the settings record
  through them. `notes()`, `note()`, `labels()`, `resolve_label()`,
  `sync_pass()`, `flush_on_exit()`, `transfer_pass()`, `devices()` and
  the enrolment path keep their signatures and their behaviour.
  **The one exception is the shape `status()` answers**: `AccountStatus`
  grows two fields and its two row types stop carrying Strings, as the
  strategy says. Nothing else about it moves, and it is the only reason
  an existing test is edited — one assertion in `tests/account.rs`.
  Every other test passes unedited.
- **The engine's six additions are additive.** Nothing about when a row
  is sealed, gated, held, pushed or compacted changes: `pass.rs`'s
  order, `seal.rs`'s rules, `push.rs`'s batching and the back-offs
  already inside `transfer.rs` and `push.rs` stay exactly as they are.
  The counters observe; they do not decide.
- **No `usize`, no `Range`, no `cfg` and no document import in
  `messages.rs`**, and no existing variant changes shape — `F108` and
  `T026` are adding variants to the same enums on their own branches,
  and a reshape is what turns their rebase from a hunk into a rewrite.
- **`doc/adr/0038`: edit only `built_note` and the diagram's port
  line.** `F108` edits the same two places to drop `Image`. Whichever
  lands second rebases, and the merged text says the shell fills
  **three** ports — `SecureStore`, `Clock` and `Http` — with a sentence
  saying that a picture is measured by the shell and handed over as
  data, and that lifecycle is a command. Touch no rationale, no
  alternative and no other field.
- **Nothing is committed in the store and no status is set here.** The
  lead runs `roady task ready F109` and every status command from the
  checkout beside the store.
- One commit on the task branch, `Closes F109` in the footer, proposed
  and never pushed.

---

# Definition of done

Run from the worktree root unless the line says otherwise.

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo clippy --target wasm32-unknown-unknown \
    -p keepclone-wasm -- -D warnings
cd core && cargo test -p keepclone-core --test application_sync
cd core && cargo test -p keepclone-core --test application_account
cd core && cargo test -p keepclone-core --test application   # F107's, unedited
cairn arch check      # ten notices today and no more; no error
```

Mechanical lines, each narrow enough that only this task's change moves
it:

```sh
# the vocabulary is still plain and target-free
grep -n "usize\|std::ops::Range\|cfg(" \
    core/crates/keepclone-core/src/application/messages.rs \
    | grep -v "^[0-9]*: *//"                    # nothing

# no setting is reached by a string key in the application module
grep -rn "settings_get\|settings_set" \
    core/crates/keepclone-core/src/application.rs \
    core/crates/keepclone-core/src/application/   # nothing

# the two axes are the core's now
grep -rn "enum Health\|enum Activity\|enum Loudness" \
    core/crates/keepclone-core/src/application/messages.rs   # three lines

# the shell is told, the core does not ask: no lifecycle trait
grep -rn "trait Lifecycle" core/crates/                     # nothing

# the bridge did not move
git diff --name-only main... -- core/bindings frontend      # nothing

# the manifests did not move
git diff --name-only main... -- core/Cargo.toml core/Cargo.lock \
    core/rust-toolchain.toml                                # nothing

# F108's and F107's test files did not move
git diff --name-only main... -- \
    core/crates/keepclone-core/tests/application.rs \
    core/crates/keepclone-core/tests/support/mod.rs         # nothing

# the pages know about the schedule and the status
grep -n "schedule" core/doc/architecture/application-api.md
grep -n "application/sync.rs" core/doc/slices/application/application.md
```

**The live tests are part of this gate**, because this task changes both
the facade and the engine, which is what `doc/toolbox.md` says to run
them after. No new live test is written: the four files pass unchanged,
which is what says the new surface disturbed nothing on the wire. Run
them against **a stack of your own**, never the machine-wide one:

```sh
WEB_PORT=9091 BACKEND_PORT=8091 \
    docker compose -p keepclone-f109 up --build -d
cd core && KEEPCLONE_SERVER_URL=http://localhost:8091 \
    cargo test -p keepclone-core --test live_sync --test live_convergence \
    --test live_account --test live_attachments -- --ignored
docker compose -p keepclone-f109 down -v
```

Take it down with `-v` when the run is over; the images are shared, the
volume is not. If Docker cannot come up here, say so in `40-log.md` and
in `50-result.md` rather than dropping the line — the criterion is what
says the wire did not move.

Then, in `50-result.md`: the output of `du -sh core/target`.

---

# Risks

```yaml
a status read per write:
  restate() reads the outbox and the cursor once per writing command.
  That is a transaction on every pin, every label change and every
  pass, where F107 did none. It shows as a write costing a little more
  than it did. Accepted: the badge is wrong without it, and the read is
  a count over a table the pass already walks. If it measures badly,
  the answer is a dirty flag on the engine and not a rule in the shell
the activity is reported after the pass:
  named under Open to veto, and it is the one place this API is
  behaviourally different from the shipped client. It shows on a slow
  link, where the pulse arrives late rather than early
the engine's new counters:
  received and sent are observations threaded through pass.rs, push.rs
  and fetch.rs. The risk is that they are counted in a place a retry or
  an echo passes twice, so a pass that moved nothing reports work and
  the icon strobes — which is exactly what ADR-0032 §4 exists to
  prevent. The claim to test is that a pass against an idle server
  reports Idle, over several passes in a row
the horizon is expensive to arrange:
  a copy needs a device that has been away past ADR-0040's ninety days,
  which the fixture's ManualClock can do but which the engine's own
  fork tests already arrange. Reuse that arrangement; inventing a
  second one is where a phase overruns
the account lifecycle has no command surface and nobody owns it:
  F103 built enrolment, the passphrase, the recovery kit, the API keys
  and sign_out on the facade; F110 bridges "every command F107, F108
  and F109 built"; F111 draws the screens for exactly those things. No
  unit turns them into commands. It is out of this task's scope and it
  is a gap on F100's map — named here so preparation is not where it is
  discovered. A follow-up task is the right answer, before F110
a view whose projection fails tells nobody:
  F107's reviewer's finding. Kept out of this task for the reason under
  Open to veto. The follow-up's shape: either a CoreEvent naming the
  view, or a reprojection failure held and answered by the next command
  that reads that view
T024 is on the write path in parallel:
  it may touch engine.rs's merge_edit, which this task also edits. The
  hunks are far apart and both are additive; whichever is accepted
  second rebases
```
