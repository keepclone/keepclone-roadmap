# Commit

```
fix(frontend): re-read the log when a device rejoins its account

A device the server signed out keeps notes the account deleted: while it
was gone the server dropped its cursor, so tombstone collection stopped
waiting for it and may have taken tombstones it never pulled. Enrolling
into the account the local database is already bound to now forgets the
pull position, so the next sync re-reads the log from the start.

A device that still owes the account work keeps its position instead.
Re-reading rewrites the tables a queued snapshot was assembled from, and
the device would end up showing its last pushed version while the account
holds the newer one it is about to push. F012 reconciles that case and
lifts the condition; it moves into v1 for it.
```

# Summary

`AuthService.enrol` could already tell three cases apart and only acted on
one of them. It now acts on the second: a database bound to the account
being enrolled into can only belong to a device that was signed out of it,
because a restart goes through `restore()` and never reaches `enrol`. That
device gives up its pull position, and the next sync re-reads the account's
log from the start — idempotent, and the only reading that cannot miss a
collected tombstone.

The one case where re-reading is not free is a device still holding
undelivered work. It keeps its position, which leaves it behind on
deletions rather than in disagreement with its own push. That exception is
recorded in ADR-0003 and is `F012`'s to remove.

# Changes

- `auth/domain/auth_service.dart` — `_reconcileLocalData` names the three
  cases the enrolment path has always had; `_rejoinAfterSignOut` holds the
  one policy decision.
- `auth/domain/local_account_data.dart` — `hasUndeliveredChanges()` and
  `forgetPullPosition()`. Two single-purpose members rather than one method
  with a hidden condition, so the decision stays where it can be read.
- `auth/data/database_local_account_data.dart` — both, over the app
  database; the queries stop at the first row.
- `core/database/key_value_table.dart` — `syncCursorKey`, beside
  `deviceIdKey` and `accountIdKey`. `sync_repository.dart` uses it instead
  of its own private copy, so the string exists once.

# Tests

`fvm flutter analyze`: clean. `fvm flutter test` with a backend on
`localhost:8080`: **283 passed, none skipped**.

- `test/auth/auth_service_test.dart` — five cases: rejoining forgets the
  position, a first enrolment has none to forget, a foreign account wipes
  rather than rewinds, and undelivered work keeps the position.
- `test/auth/database_local_account_data_test.dart` (new) — the adapter:
  the cursor row goes, the account binding stays, and both a queued and a
  merely scheduled snapshot count as undelivered.
- `test/integration/live_backend_sync_test.dart` — both paths end to end
  against the real server: a device that loses its session and re-enrols
  comes back at position 0 and re-applies the whole log cleanly; one with a
  queued snapshot comes back at the position it had.

Verified against a real backend (`docker compose up --build -d`), which was
stopped again afterwards.

# Documentation

- `doc/adr/0003-opaque-per-device-tokens.md` — a 2026-08-09 revision giving
  the 2026-08-01 promise of "bootstrapping fresh" a mechanism, naming the
  exception and the task that lifts it.
- `doc/architecture.md` — why a rejoining device starts the log over.
- `frontend/doc/architecture.md` — why the drop is auth's and not sync's,
  and what the client-side condition is.

# Follow-up

- **`F012` moved from v2 into v1**, ordered after `B010` and `F043` and now
  depending on them: its "re-create under new UUIDs" is `B010`'s keep-both
  copy aimed at a different cause, and its "do not push this row" is
  ADR-0028's gate. Building it before those exist would mean writing both
  twice. Its description now records that lifting B006's condition is part
  of it, and `ai_confidence` was set to 3 — its goal and acceptance criteria
  have still never been put to the user.
- **Not fixed here, and pre-existing:** applying a pulled record overwrites
  a record with a queued row in the ordinary steady state too, so the
  pushing device can already disagree with its own push without any
  re-enrolment. That is the defect ADR-0027 closes and `B010` builds.
