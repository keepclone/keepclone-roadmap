# Result

## Commit

```
feat(sync): say whether anything is outstanding, and how loudly

Sync held every fact a user needs and rendered none of them: a device
syncing fine and one broken for a week looked identical. `SyncStatusTracker`
now keeps one `SyncStatus` — state, severity, remedy, the durable last
successful sync and the three counts — and both surfaces read it, so the two
pending counts that drifted apart become one.

Offline is quiet while it is recent and needs attention once nothing has
synced for a day, which is what makes "broken for a week" distinguishable
from "offline for a minute". Severity is declared per record kind on
`RecordHandler.holdSeverity`, abstract with no default (ADR-0024 §6,
ADR-0028 §6), and rendered as the colour of the attention state.

The per-record detail view and its retry / discard / report actions are
F046.
```

## Summary

The sync layer now holds the state of sync as one value and the shell renders
it: an icon in the notes-list app bar beside the account, and the account
screen's Sync tile. Both read `SyncModule.status`; nothing keeps a copy.

**Three states, aggregated over everything** — `synced`, `waiting`,
`attention`. "Syncing now" is deliberately absent; the account screen's
button spins on its own, and it is the only place a user asks for a sync and
waits on the answer.

**The last successful sync is durable**, in `key_value` beside the pull
cursor. A timestamp that reset every launch could only ever say "not since
this app opened", which every healthy device is true of for its first five
seconds — so it could not describe the defect in the abstract.

**Offline escalates.** Quiet while the last success is under 24 hours old,
`attention` past it, queued work or not: a device that has not pulled in a
day is showing stale notes and saying nothing about it. A device that has
never synced measures the window from when the tracker started.

**Severity is the domain's, loudness is the shell's.** `RecordHandler` gained
`holdSeverity`, abstract with no default, so a kind added later cannot
inherit an answer nobody argued about. Notes and labels are `local`, settings
and devices `systemic`. The status takes the worst outstanding — plus a
quarantined version with no kind at all, which failed before anything could
say what it was and so cannot be ruled out as the account's own state — and
the icon renders it as colour.

**One remedy, named.** Every attention state resolves to exactly one of sync
now / update the app / report, derived from the typed hold and quarantine
reasons, and the sentence beside the icon says which.

**The derivation is a pure function.** `SyncStatus.from` takes the facts read
together and returns state, severity and remedy; the tracker only subscribes,
persists and re-reads. That is what lets the whole table be tested without a
clock, a database or a stream.

## Changes

**New — the vocabulary and what keeps it true**

| file | what |
|---|---|
| `frontend/lib/sync/domain/sync_severity.dart` | `local` / `systemic`, and why two |
| `frontend/lib/sync/domain/sync_status.dart` | `SyncState`, `SyncRemedy`, `SyncStatus` and the derivation |
| `frontend/lib/sync/domain/sync_status_tracker.dart` | subscribes to `outcomes`, persists on success, re-reads, publishes |

**New — presentation**

| file | what |
|---|---|
| `frontend/lib/sync/presentation/sync_status_icon.dart` | the app-bar icon, its badge, tooltip and semantics label |
| `frontend/lib/sync/presentation/sync_status_text.dart` | `sentenceFor`, `lastSyncedFor`, `heldAndQuarantinedFor` |
| `frontend/lib/core/util/relative_time.dart` | `just now` / `N minutes ago` / … , hand-written and English-only |

**Changed**

| file | what |
|---|---|
| `frontend/lib/sync/domain/record_handler.dart` | `holdSeverity`, abstract, no default |
| `frontend/lib/sync/domain/record_gateway.dart` | `severityOf(kind)` |
| `frontend/lib/notes/domain/note_record_handler.dart` | `local` |
| `frontend/lib/notes/domain/labels_record_handler.dart` | `local` |
| `frontend/lib/settings/domain/settings_record_handler.dart` | `systemic` |
| `frontend/lib/auth/domain/devices_record_handler.dart` | `systemic` |
| `frontend/lib/core/database/key_value_table.dart` | `lastSuccessfulSyncKey` |
| `frontend/lib/sync/data/sync_repository.dart` | `loadLastSuccessfulSync` / `saveLastSuccessfulSync` |
| `frontend/lib/sync/sync_module.dart` | builds the tracker, exposes `status` / `refreshStatus`, disposes it before the scheduler |
| `frontend/lib/core/theme/app_theme.dart` | `StatusColors` theme extension, light and dark |
| `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart` | the icon in the app bar; the badge moved off the account icon |
| `frontend/lib/notes/presentation/notes_list/notes_list_cubit.dart` | `refreshPendingCount` → `refreshStatus`, delegating |
| `frontend/lib/notes/presentation/notes_list/notes_list_state.dart` | `pendingSyncCount` removed |
| `frontend/lib/auth/presentation/account_screen.dart` | `_pending` removed; the Sync tile reads `status` |
| `frontend/lib/sync/domain/outbox_hold.dart`, `sync_outcome.dart` | doc comments that said this was undecided |

No ADR was edited. This builds ADR-0024 §6 and ADR-0028 §6 as written.

**Where the plan was wrong, and what was done instead** — recorded in
`40-log.md` with the reasoning. In short: `SyncStatus` carries three more
facts (`isStale`, `lastAttemptFailed`, `isOffline`) because the plan's own
sentence table cannot be written without them; it has `==`/`hashCode` so a
five-second re-read does not rebuild both surfaces for no change; the tracker
takes the two detail lists' lengths rather than issuing two more count
queries; `sentenceFor` has a `Checking…` branch for the seed; and the notes
list keeps a labelled account button beside the new icon.

## Tests

`fvm flutter test` — **524 passed, 9 skipped**, and the skips are
`test/integration/`, which skips itself when no backend is listening.
`fvm flutter analyze` — no issues. `fvm dart format .` — 0 changed.

**New**

| file | covers |
|---|---|
| `frontend/test/sync/sync_status_test.dart` | the state, severity, remedy and sentence tables, exhaustively, as pure functions |
| `frontend/test/sync/sync_status_tracker_test.dart` | durability across two trackers over one database, an unparseable timestamp, staleness with an injected clock, what each outcome does |
| `frontend/test/sync/sync_status_icon_test.dart` | the three glyphs, both attention colours, the badge, the semantics label, the callback |
| `frontend/test/auth/account_screen_test.dart` | the Sync tile's sentence, last-synced line, counts and button |
| `frontend/test/core/relative_time_test.dart` | each unit boundary, and a timestamp from the future |
| `frontend/test/support/test_auth.dart` | a signed-out `AuthService` for presentation tests |

**Changed** — `record_gateway_test.dart` asserts each shipped kind's severity
one by one and that the gateway routes the question to the owning handler;
`notes_list_screen_test.dart` covers the moved badge and tapping through to
the account screen; the three stub handlers answer `holdSeverity`; the
harness applies the app's theme, exposes the quarantine and provides
`AuthService`.

**A pre-existing flake was found and left alone.**
`test/sync/sync_codec_test.dart:172` tampers with a ciphertext by replacing
its first base64 character with `'A'`, which is a no-op the 1 run in 64 where
that character already is `'A'`. It failed once during this task and passed
on every rerun. Not this task's file and not this task's defect; it deserves
a `B` task of its own.

## Documentation

- `frontend/doc/architecture.md` — a new **"What sync says about itself"**
  subsection under Sync: the one value, the pure derivation, the three
  states, why offline escalates, why the timestamp is durable, the severity
  seam, why colour is never the only carrier, the remedy table's boundary
  with `F046`, why the tracker owns no timer, and the teardown order. Its
  three forward references to `F001` — the held-row read paths, the sync
  module's listeners, and the revocation message on the gate — now describe
  what exists.
- `doc/architecture.md` — the two "What is not built yet" bullets now say the
  aggregate surface is built and point the per-record half at `F046`.

## Follow-up

- **`F046`** inherits the seam: which record is held or quarantined, why, and
  the retry / discard / report actions with the sanitized detail. The read
  paths it needs (`heldOutboxRows`, `quarantinedRecords`, `retryHeldRecord`)
  are on `SyncModule` and still have no caller.
- **Staleness rides the scheduler's tick.** The tracker owns no timer by
  design, so a future change that stops the loop with a session live would
  freeze the icon at whatever it last computed. Noted in the class doc and in
  the architecture doc.
- **A third severity level is cheap; a per-direction split is not.** The
  switches over `SyncSeverity` are exhaustive, so adding a level names every
  site. Splitting inbound from outbound is a decision to argue when something
  needs it, not a hook to leave now.
- **`test/sync/sync_codec_test.dart:172`** — the 1-in-64 flake above.
