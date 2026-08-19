# Result

## Commit

```
feat(sync): say what sync is doing, and whether it can

The app bar showed a checkmark for the whole of an attempt, because the
model had no way to say one was running -- a state claiming a delivery
that had not happened. And offline rendered as the same upload glyph as
having edits queued, because both reached `waiting`.

One enum could not fix either: what sync is doing and whether it can are
independent questions, so the values would have to be their product.
`SyncStatus` now carries an activity and a health, with the loudness
derived from both plus severity and time; the single `SyncState` is gone.
The engine publishes which half of a flush it is in, and only where it has
work, so an idle five-second poll leaves the icon settled. A one-second
floor makes a sub-second flush something a user can see, and health is
rendered first so it can never delay a failure.

Tapping the icon now opens a sync screen that says why sync cannot happen,
when the next attempt is, and what it costs in both directions -- how many
changes have not gone out, and since when this device may not be seeing
other devices' changes. The record list F046 built is its last section.

Closes F058
```

## Summary

Two axes replace one enum, and the icon and its screen are rebuilt on
them. `SyncActivity` (`idle | downloading | uploading`) says what sync is
doing; `SyncHealth` (`healthy | blocked | broken`) says whether it can;
`SyncLoudness` is derived from health, `SyncSeverity` and time and is the
only thing colour comes from. `SyncState` is deleted rather than kept
beside them.

Where to look first, in the order the change hangs together:

- `frontend/lib/sync/domain/sync_status.dart` — the derivation and the
  loudness ladder, both pure and table-tested.
- `frontend/lib/sync/domain/sync_engine.dart` — the four points a phase is
  reported from, and the `finally` that settles it.
- `frontend/lib/sync/presentation/sync_status_icon.dart` and
  `sync_status_text.dart` — both switch on **health first**, which is what
  stops the activity floor delaying bad news.
- `frontend/lib/sync/presentation/sync_screen.dart` — the tapped surface,
  grown out of `RecordsNeedingAttentionScreen` rather than added beside it.

Two things the plan said that this does not do, both argued in
`40-log.md`: `nextAttemptAt` is **not** a field on `SyncStatus` (it moves
with the clock, and the value's equality is what keeps a five-second
republish from rebuilding the notes grid), and queued work does **not**
make health `blocked` (health is capability, not backlog).

`SyncSeverity` is untouched, as the plan's boundary required: it is now an
input that decides red from amber inside a broken state. Nothing under
`sync/data/`, the scheduler's interval, the outbox, the gate or the
quarantine changed.

## Changes

| File | What it now does |
| --- | --- |
| `frontend/lib/sync/domain/sync_activity.dart` *(new)* | `SyncActivity`, in a file of its own so the engine reports a phase without importing the status |
| `frontend/lib/sync/domain/sync_activity_latch.dart` *(new)* | the one-second floor: entered at once, left no sooner; injected duration and timer factory |
| `frontend/lib/sync/domain/sync_status.dart` | `SyncHealth`, `SyncLoudness`, `observed`, `isStuck`; derives health, loudness and remedy; `SyncState` gone |
| `frontend/lib/sync/domain/sync_status_tracker.dart` | `reportActivity`, the latch, and a cached reading so an activity change republishes without four more queries |
| `frontend/lib/sync/domain/sync_engine.dart` | `onActivity`, defaulted to a no-op; reports only where there is work, and idles in a `finally` |
| `frontend/lib/sync/domain/sync_scheduler.dart` | `nextAttemptAt`, and an injected clock to compute it |
| `frontend/lib/sync/sync_module.dart` | wires the engine's reporter to the tracker at assembly; forwards `nextAttemptAt`; `reportActivity` for tests |
| `frontend/lib/sync/presentation/sync_status_icon.dart` | glyph from health then activity, colour from loudness, a pulse while working, opens `SyncScreen` |
| `frontend/lib/sync/presentation/sync_status_text.dart` | a sentence per cell, plus `outboundImpact` and `inboundImpact` |
| `frontend/lib/sync/presentation/sync_screen.dart` *(renamed)* | the state, both impact sentences, a live countdown with `Sync now`, then the record cards unchanged |
| `frontend/lib/sync/presentation/systemic_hold_banner.dart` | escalates on `health == broken`; opens `SyncScreen` |
| `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart` | mounts `const SyncStatusIcon()`; the injected target is gone |
| `frontend/lib/auth/presentation/account_screen.dart` | its held-records tile points at `SyncScreen` |
| `frontend/tool/golden_path_check.py` | the comment about which app bar action opens the account screen, which the icon's new target made wrong |
| `doc/adr/0032-what-the-app-says-about-sync.md` *(new)*, `doc/adr/README.md` | the decision and its index row |
| `frontend/doc/architecture/sync-status.md`, `frontend/doc/architecture.md` | the model, the ladder, the floor, and three new traps |

## Tests

Run in `frontend/`, all green:

```
fvm dart format --output=none --set-exit-if-changed .   255 files, 0 changed
fvm flutter analyze                                     No issues found!
fvm flutter test                                        +1099: All tests passed!
```

What is newly covered:

- **`sync_status_test.dart`** — every cell of the health axis, the loudness
  ladder including **both escalation windows at their boundaries** (24 h
  and 7 d, on each side), the activity carried through, and the impact
  sentences with the other direction empty in both directions.
- **`sync_activity_latch_test.dart`** *(new)* — entered at once, not left
  before the floor, a report during the floor extends nothing, the last
  report wins the handover, an idle report against an idle latch starts no
  floor, and dispose cancels a pending one.
- **`sync_engine_test.dart`** — an attempt with nothing to do says only
  that it is idle; a push with rows says uploading first; a pull that
  delivers says downloading; this device's own writes coming back are not
  a download; a flush that throws still settles.
- **`sync_status_tracker_test.dart`** — what the engine reports reaches the
  status, stays until the floor lifts, and leaves an idle poll settled; a
  pending floor does not outlive the tracker; being offline gets louder on
  time alone across both windows.
- **`sync_status_icon_test.dart`** — a glyph per cell, the running states
  and their semantics labels, an activity never speaking over a server
  that is gone, and the tap opening `SyncScreen`.
- **`sync_scheduler_test.dart`** — `nextAttemptAt` is null with no loop,
  is one interval past the last firing, and goes null on suspend.
- **`sync_screen_test.dart`** *(renamed)* — the two impact sentences with
  each side empty, the record list and its retry unchanged, and no
  countdown while no loop is running.

`cairn adr check` and `cairn arch check` both report no findings.

**Not run:** `backend/./gradlew test` (nothing backend changed),
`backend/tool/smoke_test.py` and `frontend/tool/golden_path_check.py` —
both need a running stack and a device, and neither is in this task's gate.

**Checked by hand: nothing.** Two behaviours are worth a device before this
ships, because no unit test reaches them: the pulse actually reading as
"working" at a glance, and `downloading` appearing at a real first
enrolment, which is the case it earns its place in.

## Documentation

- **ADR-0032** records the two axes, the ladder with its two windows, the
  activity floor and the reversal of `F001`'s "syncing now is deliberately
  absent", with eight rationale claims and eight rejected alternatives. It
  `depends_on` ADR-0024 and ADR-0028, whose §6 hands loudness to the shell
  and whose severity the broken half of the ladder reads.
- **`frontend/doc/architecture/sync-status.md`** rewritten around the new
  model. Three `trap:` blocks, each aimed at the code paths it is about:
  *nothing that moves with the clock may be a field on `SyncStatus`*, *the
  floor must never make the icon claim something is fine*, and *a live
  countdown and a pulsing icon both defeat `pumpAndSettle`*.
- **Deliberately left alone:** `doc/architecture.md` at the repo root —
  nothing here crosses the wire, and that page is the system's; the
  scheduler page, whose interval and failure classification are unchanged;
  `doc/toolbox.md`, since no command changed.

## Follow-up

- **`SyncScreen` is a page reached from two places with two different
  framings.** The account screen's tile still says "What is held" and is
  absent while nothing is held, which was right when the screen only
  listed records. Whether that tile should now always be present and say
  "Sync" is a product call, not a defect.
- **`SyncModule.reportActivity` is a test-only seam.** It exists because a
  widget test has no session and therefore no engine. A test harness that
  could assemble a stack against a fake transport would remove it.
- **The pulse is one animation for two activities.** Downloading and
  uploading differ by glyph, but queued-and-idle shares the upload arrow
  with uploading-now and is separated only by the pulse and the sentence.
  If use shows that reads as ambiguous, the third state wants a glyph.
- **Localisation.** Every new sentence is hand-written English, as `F024`
  will have to collect along with the existing ones.
