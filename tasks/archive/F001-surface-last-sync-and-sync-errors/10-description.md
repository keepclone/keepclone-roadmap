# Surface last successful sync and sync errors

# Abstract

Syncing fine and broken for a week look identical

# Context

The flush swallows what it cannot deliver, because offline is a normal state
— which is right, but the user gets no signal either way. Two things made
this actionable. `T002` moved the failure policy out of `app.dart` into
`SyncScheduler`, so there is a sync layer to hold this state rather than a
widget. `F039` pushes an edit written just before the app closes, and
whether that succeeded is exactly what a user has no way to know.

The resiliency work that landed since gave the surface more to be honest
about, each with a read path already built. **This task renders; it does not
compute** — with one exception, the severity seam below, which nothing
declares yet.

| fact | read path on `SyncModule` | built by |
|---|---|---|
| what each attempt did | `outcomes` | `T002` |
| changes this device still owes | `pendingChangeCount` | — |
| rows the gate is holding | `heldOutboxDepth`, `heldOutboxRows` | `F043` |
| versions that would not apply | `quarantineDepth`, `quarantinedRecords` | `B003`, `F042` |
| below the server's API floor | `updateRequired` | `F044` |

## Already built, or moved out

- **The conflict-copy notice** (`B010`) exists: `NotesListScreen` shows it as
  a snackbar and offers to open the copy when there is one.
- **The update-required banner** (`F044`) exists, above the notes list.
- **The newer-sibling warning is withdrawn.** ADR-0026 §6 was revised on
  2026-08-12 — a device's entry in the devices record exists only once it is
  named, and nothing names one, so the channel was silent on most accounts.
  The hold is the warning instead. There is nothing here to render.
- **The held and quarantined detail view is `F046`**: which record, why, and
  the retry / discard / report actions with the sanitized detail. This task
  says *that* something needs attention, how loudly, and what to do about it
  in one sentence; `F046` says *which record* and acts on it.

# Goal

Hold the state of sync in the sync layer, and show it as an icon in the app
bar next to the account: **synced**, **waiting**, or **attention** — where
attention is coloured by how much it costs the account. Offline stays quiet
while it is recent, and stops being quiet once nothing has synced for a day.

# Decisions

Settled with the user on 2026-08-12, while preparing this task.

1. **One "last successful sync", not a separate push and pull.**
   `SyncEngine.flush()` is pull-then-push as one unit and reports no phases,
   and "last successful push" is meaningless on the common path where nothing
   was queued. What is still outstanding is what the counts are for.
2. **That timestamp is durable**, in `key_value` beside the pull cursor. The
   defect in the abstract is "broken for a week"; a timestamp that resets
   every launch cannot describe it.
3. **Offline is a state, and it escalates.** Quiet while the last success is
   recent, `attention` once it is older than 24 hours — whether or not
   anything is queued, because a device that has not pulled in a day is
   showing stale notes and saying nothing about it. Escalating is what closes
   the abstract: without it, "offline for a minute" and "the server address
   moved a week ago" look identical again.
4. **Three ambient states, not six.** The icon aggregates for the whole app,
   so it can only answer "is anything outstanding". "Syncing now" folds into
   `waiting` — the account screen already spins its own button, which is the
   only place a user asked for a sync and is waiting on the answer.
5. **Severity is built here, as the seam ADR-0024 §6 and ADR-0028 §6
   describe**: declared by the domain that owns the kind, rendered as the
   colour of the attention state. Two levels, because every kind in the app
   lands in one of them. It decides colour only — the icon lights for any
   undelivered edit regardless, since neither ADR permits looking synced over
   one. Whether a systemic hold also raises a banner is left to `F046`, which
   will have a detail view to send it to.

# Acceptance Criteria

- Sync state lives in the sync layer as one value that `SyncModule`
  publishes, not in a widget, and it survives a restart: a status built over
  a database that already holds a timestamp reports it before anything syncs
  in that process.
- An icon in the app bar next to the account shows `synced`, `waiting` or
  `attention`, wherever that app bar is, and opens the account screen when
  tapped.
- The pending-change count and the icon's state come from that one value.
  There is no second count refreshed on its own.
- Being offline reads as `waiting` while the last success is under 24 hours
  old, and as `attention` past it, with or without queued work.
- A failure that is not connectivity reads as `attention` on the attempt
  that failed.
- Held outbox rows, quarantined versions, and being below the API floor each
  read as `attention`.
- Every record kind declares what a hold on it costs the account, on its own
  `RecordHandler`, with no inheritable default; the attention state is
  coloured by the worst severity outstanding.
- The `attention` state names exactly one remedy — sync now, update the app,
  or report — derived from the typed reasons per the table in `30-plan.md`,
  and the sentence beside it says which.
- The account screen's Sync tile shows when the last successful sync was,
  the same sentence and counts, and keeps its "Sync now" button.
- `fvm flutter analyze` is clean and `fvm flutter test` passes.

# Evidence

- `frontend/lib/sync/domain/sync_scheduler.dart:242-272` — every outcome is
  published and logged, and nothing renders one.
- `frontend/lib/sync/sync_module.dart:128-184` — five read paths built for
  this task, each with a doc comment saying so; no screen reads any of them.
- `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart:110-131`
  — the whole sync surface today is a pending count badged onto the account
  icon, refreshed by hand after edits.
- `frontend/lib/auth/presentation/account_screen.dart:56-74` — the
  per-outcome sentences already exist for the manual sync, and are the seed
  for the ambient ones.
- ADR-0024 §6, §8 and ADR-0028 §6, §7 — severity is the domain's and
  loudness the shell's; depth is observable, and a gate nobody can see is a
  silent drop with extra steps.
- `doc/architecture.md:497-517` — "what is not built yet" names this task for
  the held rows and for the per-record "needs a newer app" wording; the
  second of those moves to `F046` with the detail view.
