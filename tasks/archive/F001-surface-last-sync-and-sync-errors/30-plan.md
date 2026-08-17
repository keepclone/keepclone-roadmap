# Analysis

Every fact this surface needs is already readable; nothing has to be
computed from scratch except severity, which no domain declares yet.

- `SyncModule` exposes `outcomes`, `updateRequired`, `pendingChangeCount`,
  `heldOutboxDepth`, `heldOutboxRows`, `quarantineDepth` and
  `quarantinedRecords` — five of them carrying doc comments that name this
  task as their reader.
- `SyncScheduler` publishes one `SyncOutcome` per attempt and stops its timer
  when the API floor is hit, so `updateRequired` is level-triggered while the
  rest are events.
- Nothing renders any of it. The whole sync surface today is
  `NotesListCubit.pendingSyncCount`, badged onto the account icon and
  refreshed by hand after edits, plus the account screen's own `_pending`
  — two counts of the same thing, refreshed independently.

The gap is therefore one value object, one thing that keeps it true, and two
screens that read it. Plus the severity seam, which is four one-line
declarations and one gateway accessor.

**Precedent to follow, not invent:** `UpdateRequiredBanner` is the shape of a
sync widget here — `ValueListenableBuilder` over something `SyncModule`
publishes, read from the provider context. `SyncEngine` is the shape of a
sync domain class — repositories and the gateway injected, no globals.

# Implementation Strategy

## 1. The vocabulary (`lib/sync/domain/`)

`sync_severity.dart`

```dart
/// What a hold costs the account (ADR-0024 §6, ADR-0028 §6).
enum SyncSeverity { local, systemic }
```

`sync_status.dart`

```dart
enum SyncState { synced, waiting, attention }
enum SyncRemedy { none, syncNow, updateTheApp, report }

class SyncStatus {
  final SyncState state;
  final SyncSeverity severity;     // meaningful when state is attention
  final SyncRemedy remedy;
  final DateTime? lastSuccessfulSync;
  final int pendingChanges;
  final int heldRows;
  final int quarantinedVersions;
  final bool updateRequired;

  static const SyncStatus unknown = ...;  // waiting, zero counts
}
```

`SyncStatus.unknown` is the seed the tracker publishes before its first read
returns. It renders as the grey waiting glyph for at most a frame — the
tracker's first refresh is a database count started in its constructor, which
is built with the modules, long before the tree does. Deliberately **not** a
fourth state: "checking" is not a thing the user needs a word for.

## 2. The severity seam (ADR-0024 §6, ADR-0028 §6)

`RecordHandler` gains one abstract member, **with no default** — the same
construction as `fetchedWhen` and `resolveFork`, so a kind added later cannot
inherit an answer nobody thought about:

```dart
/// What a hold on this kind costs the account, in either direction.
SyncSeverity get holdSeverity;
```

| handler | value | why |
|---|---|---|
| `NoteRecordHandler` | `local` | one note is stale or its edit undelivered |
| `LabelsRecordHandler` | `local` | chips go stale on notes that keep working |
| `SettingsRecordHandler` | `systemic` | the account's own pointers stop moving |
| `DevicesRecordHandler` | `systemic` | can block enrolling another device |

`RecordGateway` gains the accessor beside its siblings:

```dart
SyncSeverity severityOf(RecordKind kind) => _handlerFor(kind).holdSeverity;
```

Three test stubs implement `RecordHandler` and need the member too:
`test/sync/quarantine_test.dart`, `test/sync/outbox_gate_test.dart`,
`test/sync/record_gateway_test.dart`.

## 3. Durability (`key_value`, beside the cursor)

- `core/database/key_value_table.dart`: `const lastSuccessfulSyncKey =
  'last_successful_sync'`, documented like its neighbours.
- `SyncRepository`: `loadLastSuccessfulSync()` / `saveLastSuccessfulSync()`,
  mirroring `loadCursor`/`saveCursor` exactly — same `_valueOf` helper, same
  `insertOnConflictUpdate`. Stored as an ISO-8601 UTC string; a value that
  will not parse reads as null rather than throwing, because a status is not
  worth crashing a launch over.

No migration: `key_value` is a key/value table and a missing key is the
"never synced" case the status already has to represent.

## 4. `SyncStatusTracker` (`lib/sync/domain/sync_status_tracker.dart`)

Keeps one `SyncStatus` true. Everything injected; it builds nothing.

```dart
SyncStatusTracker({
  required Stream<SyncOutcome> outcomes,
  required ValueListenable<bool> updateRequired,
  required SyncRepository syncRepository,
  required QuarantineRepository quarantine,
  required RecordGateway recordGateway,
  DateTime Function() now = DateTime.now,
  Duration staleAfter = const Duration(hours: 24),
});

ValueListenable<SyncStatus> get status;
Future<void> refresh();          // re-reads the counts
Future<void> dispose();
```

**No timer of its own.** The scheduler ticks every five seconds while a
session is active and publishes an outcome each time, so staleness is
re-evaluated at least that often; while suspended there is no session and the
login screen is what is on screen. A timer here would also have to be
unwound in the widget-test harness, whose teardown ordering is already
load-bearing.

On each outcome:

| outcome | effect |
|---|---|
| `SyncCompleted` | write `now()` as the last successful sync; clear the failed flag |
| `SyncUnreachable` | remember it as offline; nothing else |
| `SyncFailed`, `SyncRejected`, `SyncUpdateRequired` | set the failed flag |
| `SyncSessionRejected`, `SyncSkipped` | no change — the session is over, or nothing ran |

then re-read the three counts and recompute.

**State**

```
attention  updateRequired, or heldRows > 0, or quarantinedVersions > 0,
           or the failed flag is set,
           or now - (lastSuccessfulSync ?? constructedAt) > staleAfter
waiting    pendingChanges > 0, or the last attempt was unreachable
synced     otherwise
```

`constructedAt` covers a device that has never synced: 24 hours of never
reaching the server is the same fact whether or not there was an earlier
success to compare against.

**Severity** — `systemic` when `updateRequired`, or when any held row or
quarantined version belongs to a systemic kind, or when a quarantined version
has **no kind at all** (it failed before anything could say what it was, so
it cannot be ruled out as the account's own state). `local` otherwise.

**Remedy** — first match wins:

| remedy | from |
|---|---|
| `updateTheApp` | `updateRequired`; `OutboxHold.needsANewerWriter`; quarantine `newerPayloadGeneration` or `unknownKind` |
| `report` | `OutboxHold.rejectedPermanently`; quarantine `malformedEnvelope`, `malformedPayload` or `unreadablePayload` |
| `syncNow` | anything else outstanding — queued rows, offline, a failed attempt, `conflict`, `frozenByInboundHold`, `undecryptableEnvelope`, `behindHeldVersion` |
| `none` | `state == synced` |

`undecryptableEnvelope` sits under `syncNow` on purpose: a key that has not
arrived yet does arrive, and the retry is what applies the record then.

## 5. `SyncModule`

Builds the tracker after the scheduler, from `_scheduler.outcomes` and
`_scheduler.updateRequired`. Exposes:

```dart
ValueListenable<SyncStatus> get status => _tracker.status;
Future<void> refreshStatus() => _tracker.refresh();
```

**Teardown order: tracker first, then scheduler.** The scheduler disposes the
`updateRequired` notifier the tracker listens to, and disposing a notifier
that still has listeners is exactly the kind of thing that surfaces as a
flake three tests later.

## 6. Presentation

`lib/sync/presentation/sync_status_icon.dart`

```dart
class SyncStatusIcon extends StatelessWidget {
  const SyncStatusIcon({super.key, required this.onPressed});
  final VoidCallback onPressed;
}
```

The callback is injected rather than the widget pushing `AccountScreen`
itself: sync's presentation layer has no business importing auth's, and the
notes list already knows about both.

| state / severity | glyph | colour |
|---|---|---|
| synced | `Icons.cloud_done_outlined` | `colorScheme.onSurfaceVariant` |
| waiting | `Icons.cloud_upload_outlined` | `colorScheme.onSurfaceVariant` |
| attention · local | `Icons.sync_problem` | `StatusColors.warning` |
| attention · systemic | `Icons.sync_problem` | `colorScheme.error` |

The pending count rides this icon as a `Badge`, moving off the account icon —
where a comment says it only ever sat "so it stays glanceable after the sync
button left the header". Tooltip and `Semantics` label both carry the
sentence; the icon must be legible to a screen reader, since colour is
carrying meaning here.

**`StatusColors`, a `ThemeExtension` in `core/theme/app_theme.dart`.** The
seed colour of this app *is* amber, so `colorScheme.tertiary` and friends are
all in that family and a warning drawn from them would read as decoration.
One explicit token per brightness, and `colorScheme.error` for systemic.

`lib/sync/presentation/sync_status_text.dart` — `String sentenceFor(SyncStatus
status, DateTime now)`, the single source both surfaces read, so the app bar
and the account screen cannot drift apart:

| condition | sentence |
|---|---|
| synced, ever synced | `Everything is synced` |
| synced, never synced | `Nothing is waiting to sync` |
| waiting, pending > 0 | `N change(s) waiting to be sent` |
| waiting, offline | `Offline. Your changes are saved on this device.` |
| attention, `syncNow`, stale | `Not synced since <relative>. Check the connection and sync again.` |
| attention, `syncNow`, failed | `The last sync failed. Try again.` |
| attention, `syncNow`, otherwise | `Some changes have not reached the server yet.` |
| attention, `updateTheApp` | `This app is too old to sync some records. Update it.` |
| attention, `report` | `Some records could not be read or were refused.` |

`lib/core/util/relative_time.dart` — `String relativeTime(DateTime when,
DateTime now)` giving `just now` / `N minutes ago` / `N hours ago` / `N days
ago`. Hand-written and English-only: `intl` is `F024`'s call, and pulling a
dependency in ahead of it would prejudge that task.

## 7. One count, not three

`NotesListState.pendingSyncCount` and `AccountScreen._pending` both go. Both
screens read `SyncModule.status`. `NotesListCubit.refreshPendingCount()`
becomes `refreshStatus()` delegating to the module, called from the same
places (after an archive toggle, after returning from the editor or the
account screen). `AccountScreen._signOut` reads `status.value.pendingChanges`
for the confirmation dialog's warning.

`AccountScreen` keeps `_syncing` and `_reportOf`: those answer a button the
user pressed and is waiting on, which is a different question from the
ambient state. Its Sync tile gains the sentence, `Last synced <relative>`, and
the held / quarantined counts when non-zero.

Removing a field from a `@freezed` class means
`fvm dart run build_runner build --delete-conflicting-outputs`.

# Files to Modify

**New**

- `frontend/lib/sync/domain/sync_severity.dart`
- `frontend/lib/sync/domain/sync_status.dart`
- `frontend/lib/sync/domain/sync_status_tracker.dart`
- `frontend/lib/sync/presentation/sync_status_icon.dart`
- `frontend/lib/sync/presentation/sync_status_text.dart`
- `frontend/lib/core/util/relative_time.dart`
- `frontend/test/sync/sync_status_test.dart`
- `frontend/test/sync/sync_status_tracker_test.dart`
- `frontend/test/sync/sync_status_icon_test.dart`
- `frontend/test/auth/account_screen_test.dart`
- `frontend/test/core/relative_time_test.dart`

**Changed**

- `frontend/lib/sync/domain/record_handler.dart` — `holdSeverity`
- `frontend/lib/sync/domain/record_gateway.dart` — `severityOf`
- `frontend/lib/notes/domain/note_record_handler.dart`
- `frontend/lib/notes/domain/labels_record_handler.dart`
- `frontend/lib/settings/domain/settings_record_handler.dart`
- `frontend/lib/auth/domain/devices_record_handler.dart`
- `frontend/lib/core/database/key_value_table.dart` — the key
- `frontend/lib/sync/data/sync_repository.dart` — load / save
- `frontend/lib/sync/sync_module.dart` — build, expose, tear down
- `frontend/lib/core/theme/app_theme.dart` — `StatusColors`
- `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart`
- `frontend/lib/notes/presentation/notes_list/notes_list_cubit.dart`
- `frontend/lib/notes/presentation/notes_list/notes_list_state.dart`
- `frontend/lib/auth/presentation/account_screen.dart`
- `frontend/test/sync/quarantine_test.dart`,
  `frontend/test/sync/outbox_gate_test.dart`,
  `frontend/test/sync/record_gateway_test.dart` — stub handlers
- `frontend/test/notes/notes_list_screen_test.dart` — the moved badge
- `frontend/doc/architecture.md` — the three places that say F001 will do
  this (the held-row read paths, the sync module's listeners, the revocation
  message on the gate)
- `doc/architecture.md` — "What is not built yet": the aggregate surface
  exists; the per-record detail and the "needs a newer app" wording are
  `F046`

**No ADR changes.** This builds ADR-0024 §6 and ADR-0028 §6 as written and
revises nothing. If an ADR looks like it needs editing, stop and raise it
rather than editing it in passing.

# Task Checklist

- [ ] `SyncSeverity`, and `holdSeverity` on `RecordHandler` with no default;
      the four handlers and the three test stubs answer for themselves.
- [ ] `RecordGateway.severityOf`.
- [ ] `lastSuccessfulSyncKey` and the two `SyncRepository` methods, with an
      unparseable value reading as null.
- [ ] `SyncStatus`, `SyncState`, `SyncRemedy`, and the derivation of state,
      severity and remedy as pure functions over the facts.
- [ ] `SyncStatusTracker`: subscribe, persist on success, re-read counts,
      recompute, dispose cleanly.
- [ ] `SyncModule.status` / `refreshStatus`, tracker disposed before the
      scheduler.
- [ ] `StatusColors` theme extension, light and dark.
- [ ] `relativeTime`, and `sentenceFor` as the one source of the wording.
- [ ] `SyncStatusIcon` in the notes list app bar next to the account, badge
      moved onto it, tapping it opens the account screen.
- [ ] `NotesListState.pendingSyncCount` and `AccountScreen._pending` removed;
      both screens read the status; `build_runner` re-run.
- [ ] Account screen Sync tile: sentence, last successful sync, non-zero
      held and quarantined counts, existing button and spinner kept.
- [ ] Tests: derivation table, durability across two trackers over one
      database, staleness with an injected clock, severity from the real
      handlers, the three icon states as widgets, the moved badge, the
      account tile.
- [ ] `frontend/doc/architecture.md` and `doc/architecture.md` updated.
- [ ] `fvm dart format .`, `fvm flutter analyze`, `fvm flutter test`.

# Risks

- **Teardown ordering.** The tracker listens to a `ValueNotifier` the
  scheduler disposes. Tracker first, and `SyncModule.teardown` must still
  complete for `tearDownHarness`.
- **The widget-test harness is delicate.** `test/support/test_harness.dart`
  carries a comment about why its teardown order is what it is; read it
  before adding anything with a lifetime. The tracker owns no timer partly
  for this reason.
- **Two counts becoming three.** The point of removing `pendingSyncCount` is
  that a second source drifts from the first. Adding a local copy of any
  status field in a widget re-creates exactly the bug being closed.
- **Colour carrying meaning.** Amber is this app's seed colour, so a warning
  has to come from an explicit token, and the state must also be reachable
  through the tooltip and the semantics label.
- **Staleness has no clock of its own** and rides the scheduler's five-second
  tick. If a future change stops the loop while a session is live, the icon
  freezes at whatever it last computed — worth a line in the doc comment.
- **`F046` inherits the seam.** Adding a third severity level later is
  cheap (exhaustive switches name every site); adding a per-direction split
  is not. If the detail view wants one, that is a decision to argue then, not
  something to leave a hook for now.
