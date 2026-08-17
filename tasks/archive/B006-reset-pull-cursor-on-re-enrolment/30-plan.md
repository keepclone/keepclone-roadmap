# Analysis

Position 22 of 34 in the v1 execution order. Small and self-contained.

The signal needs nothing new to be remembered. `restore()` never calls
`enrol()`, and the login gate in `app.dart` only appears with no session, so
"the local database is bound to the account being enrolled into" is already
exactly "this device is rejoining an account it was signed out of". A first
enrolment has no binding; a foreign account is wiped as it is today.

The cursor lives in `key_value['sync_cursor']`, private to `SyncRepository`.
Auth must not reach into it, so the key becomes a shared constant beside
`deviceIdKey` and `accountIdKey`, and the deletion goes through
`LocalAccountData` — the port `enrol` already uses to wipe a foreign
account's data.

The one open question, settled with the user, was what a re-read does to
undelivered work. See `10-description.md`: it is left alone, and `F012`
reconciles it.

# Implementation Strategy

Two single-purpose members on `LocalAccountData` rather than one method
carrying a hidden policy, so the decision between them stays visible in
`AuthService`.

# Files to Modify

- `frontend/lib/core/database/key_value_table.dart` — `syncCursorKey`
- `frontend/lib/sync/data/sync_repository.dart` — use it
- `frontend/lib/auth/domain/local_account_data.dart` —
  `hasUndeliveredChanges()`, `forgetPullPosition()`
- `frontend/lib/auth/data/database_local_account_data.dart` — implement both
- `frontend/lib/auth/domain/auth_service.dart` — `_reconcileLocalData`,
  `_rejoinAfterSignOut`
- `frontend/test/auth/auth_service_test.dart`,
  `frontend/test/auth/database_local_account_data_test.dart` (new),
  `frontend/test/auth/login_screen_test.dart` (fake),
  `frontend/test/integration/live_backend_sync_test.dart`
- `doc/adr/0003-opaque-per-device-tokens.md`, `doc/architecture.md`,
  `frontend/doc/architecture.md`
- `doc/roadmap/tasks/F012-*`, `doc/roadmap/milestones/*` — F012 into v1

# Task Checklist

- [x] Distinguish a first enrolment, a foreign account and a re-enrolment
      after loss; leave an ordinary restart untouched.
- [x] Forget the pull position on re-enrolment, so the next sync re-reads
      the log from the start.
- [x] Keep the position when this device still owes the account work.
- [x] Record the mechanism and its exception in ADR-0003's revisions, and
      the behaviour in both architecture docs.
- [x] Exercise both paths in `test/integration/live_backend_sync_test.dart`.
- [x] Move F012 into v1 after B010 and F043, and record the dependency.
- [x] Run `fvm flutter analyze` and `fvm flutter test`.

# Risks

- **The re-read is a full pull.** Idempotent, but it costs one pass over the
  account's log on re-enrolment. Accepted: re-enrolment is rare.
- **The exception is load-bearing until F012.** A device with undelivered
  work stays behind on deletions — the bug this task exists to fix, in the
  narrower case. Named in ADR-0003 so it cannot be forgotten.
