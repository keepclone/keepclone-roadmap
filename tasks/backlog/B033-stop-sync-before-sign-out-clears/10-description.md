# Stop syncing before signing out empties the device

# Abstract

A flush still running at sign-out writes the old account back into an empty database

# Context

Found while preparing F085 (2026-09-14). F085's plan lists it as a risk,
not a fix, because the record flush has had the same gap all along.

`AuthService.signOut` (`frontend/lib/auth/domain/auth_service.dart:230`)
empties the database first and drops the session last:

```text
SD  signing out while a flush is running (read from the code, not reproduced)
AccountScreen   AuthService              database           SyncModule / scheduler
 confirm ─────▶ signOut
                 clear() ──────────────▶ every table empty,
                                         binding gone
                                                             flush still running:
                                                             apply pulled notes ─▶ rows again
                                                             save cursor ────────▶ key again
                 keyring, session stores cleared
                 session = null ─────────────────────────▶ SyncSuspended
                                                             release waits for the flush
```

Only a change of session stops sync (`SyncModule._onSessionChanged`), and
that change comes after the clear. Whatever the flush writes in between
stays.

`clearAccountData` also removes the account binding (`accountIdKey` is not
among `deviceScopedKeys`). What that makes possible, by reading the code:

```yaml
next_account_sees_old_notes: >-
  enrolling into another account finds no binding and reads it as a first
  enrolment (AuthService._reconcileLocalData), so it wipes nothing. Notes
  of the previous account written back by the flush show up under the new
  one.
next_account_misses_notes: >-
  a cursor written back after the clear is kept for the same reason, so the
  new account's first pull starts at a position in someone else's log and
  skips everything below it.
old_account_left_readable: >-
  signing out is meant to leave no readable copy on the device. A note
  written back after the clear is exactly that.
after_F085: >-
  the transfer pass downloads blobs, so bytes and rows can land in the
  same gap. F085 cancels the pass when the stack is released, which is
  still after the clear.
```

The window is one flush, a few hundred milliseconds on a normal network,
so it needs a sign-out at the wrong moment. It is still a way for one
account's notes to reach another person on a shared device.

# Goal

Make signing out stop every sync write before it empties the device, so
nothing of the account comes back afterwards.

# Acceptance Criteria

- After signing out while a flush is applying pulled notes, the database
  holds no note, no cursor and no account binding.
- After signing out while an attachment transfer is running (F085), no
  blob row or blob bytes are written after the clear.
- Signing in to another account right after such a sign-out shows none of
  the previous account's notes, and its first pull starts from the
  beginning of its own log.
- A sign-out does not wait for a long upload: the transfer pass is
  cancelled, as F085 decides.
- `fvm flutter analyze` is clean and `fvm flutter test` passes.
  `frontend/doc/architecture/` says in what order signing out stops sync
  and clears.

# Open Questions

- How auth waits for sync to stop without depending on the sync slice. For
  example: drop the session first, let the scheduler release the stack,
  then clear. That needs something auth can await, and a sign-in screen
  that appears before the clear has finished. Or a port through which
  auth asks for sync to stop. `cairn arch check` and the slice docs decide
  what is allowed.
- Whether the enrolment side should defend as well: an unbound database
  that still holds notes is not really a first enrolment.
- Whether this can be reproduced in a test with a fake transport that holds
  a pull open across the sign-out. Until then the finding rests on reading
  the code.

# Evidence

- `frontend/lib/auth/domain/auth_service.dart` - `signOut`, the clear
  before `_session.value = null`; `_reconcileLocalData`, where an unbound
  database wipes nothing
- `frontend/lib/database/app_database.dart` - `clearAccountData`
- `frontend/lib/core/database/key_value_table.dart` - `deviceScopedKeys`
- `frontend/lib/sync/sync_module.dart` - `_onSessionChanged`, the only
  place a stack is suspended
- `frontend/lib/sync/data/sync_repository.dart` - the cursor written as a
  key/value row
- F085's plan - its risk about the sign-out order
