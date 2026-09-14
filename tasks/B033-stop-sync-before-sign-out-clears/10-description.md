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
snapshot_buffer: >-
  found while preparing. An edit still inside the snapshot debounce is
  taken when its timer fires, and `LabelService.snapshot` always returns
  a payload, so a label edit shortly before sign-out writes an outbox row
  after the clear, which the next account would push. The sign-out
  warning does not count it either: `pendingChangeCount` reads only
  queued rows, not the buffer.
closed_editor: >-
  found while preparing. A live editor cannot be open under the account
  screen: both ways in are on the notes list, which a pushed editor
  covers, and there is no wide split layout. A closed one keeps writing:
  EditorSession.dispose starts a settle that waits for the writes still
  running, a picture seal taking seconds, and then ends the session. A
  document write is an upsert, so a late one re-creates a plaintext row
  for a note the clear removed; a late attach writes a blob and its bytes.
held_version_release: >-
  releaseHeldVersions runs after the first frame at launch, with nobody
  waiting, and seals a copy's pictures before each release. A seal under
  way at the clear lands a blob row and bytes after it.
```

The window is one flush, a few hundred milliseconds on a normal network,
so it needs a sign-out at the wrong moment. It is still a way for one
account's notes to reach another person on a shared device.

## Decided while preparing (maintainer, 2026-09-14)

```yaml
order: >-
  stop every writer, clear, then drop the session. A kill during the stop
  leaves everything as it was; a kill after the clear restarts signed in
  with an empty database that pulls again. Never a signed-out device with
  a readable copy.
seam: >-
  auth/domain declares a hook for what writes account data, and app.dart
  registers the sync module on it. Not a constructor port (AuthService is
  built in main.dart before SyncModule exists), not the order written
  into the account screen (the next caller of signOut would lose it).
notes_is_a_writer_too: >-
  the closed editor's settle and the launch's release of held versions
  are registered as well, before sync, through an adapter in app.dart, so
  notes gains no dependency on auth. Stopping notes waits for them; it
  refuses no edit, because none can start under the account screen.
flush_in_flight: >-
  cut off: the stop closes the session's client first, then waits for the
  flush to finish unwinding. A flush between requests may be applying a
  page and saving its position, and that write lands before the clear.
  Signing out takes as long as local work, never as long as the network.
buffered_edits: >-
  before the sign-out dialog reads its count, every writer settles, in
  registration order: notes waits for the editors still settling, whose
  edits reach the buffer, then sync makes the buffer durable, as
  deliverOnTheWayOut does. So a settling edit or picture and a buffered
  edit are all counted in the warning. Nothing settling costs nothing;
  a seal costs its second or two of local work. The stop then drops
  whatever is still buffered, and writes nothing. The screen asks
  through the hook because auth does not reach notes.
failed_settle: >-
  the dialog still opens. Sync's settle fails when the buffer cannot be
  written, typically a full disk, which is when someone may want to
  leave the device, and the clear may still succeed. The error is
  logged, and the dialog adds a line that some recent changes could not
  be saved and will be lost.
failed_sign_out: >-
  sync resumes and the error is shown. A signed-in device never stays
  with sync stopped.
enrolment_defence: >-
  enrolment wipes a database bound to no account, as it wipes one bound
  to another. Intended change to ADR-0013's sentence "a database bound to
  nobody has nothing to reconcile".
restore_binds: >-
  restoring a session binds an unbound database to that session's
  account. Without it, a kill after the clear restarts signed in with an
  unbound database that fills from the pull; a later revocation and
  signing in again to the same account would then wipe the undelivered
  work signOutAfterRevocation keeps on purpose.
```

# Goal

Make signing out stop every write of the account's data before it empties
the device, so nothing of the account comes back afterwards, and keep the
account binding true on every path that leaves the device signed in.

# Acceptance Criteria

- After signing out while a flush is applying pulled notes, the database
  holds no note, no cursor and no account binding.
- After signing out while an attachment transfer is running (F085), no
  blob row or blob bytes are written after the clear.
- After signing out while an edit is still in the snapshot buffer, the
  database holds no queued row, and the sign-out warning counted that
  edit before the user confirmed.
- An editor closed with an edit or a picture still settling, followed at
  once by "Sign out", is counted in the warning.
- When settling fails, the dialog still opens, says that some recent
  changes could not be saved and will be lost, and signing out still
  works.
- After signing out while an editor that was just closed is still sealing
  a picture, or while the launch is releasing a held version, no note,
  document, attachment, blob row or blob bytes are written after the
  clear.
- Signing in to another account right after such a sign-out shows none of
  the previous account's notes, and its first pull starts from the
  beginning of its own log.
- Signing out against a server that never answers completes without
  waiting on that server, for the flush and for the transfer pass.
- If clearing fails, the device stays signed in, sync runs again, the
  database is bound to the session's account, and the account screen
  shows the error.
- Enrolling with a database bound to no account wipes it before binding.
- Restoring a session with a database bound to no account binds it to the
  session's account; a database already bound is left as it is.
- `fvm flutter analyze` is clean and `fvm flutter test` passes.
  `frontend/doc/architecture/` says in what order signing out stops sync
  and clears, and ADR-0013 records the enrolment change as intended.

# Evidence

- `frontend/lib/auth/domain/auth_service.dart` - `signOut`, the clear
  before `_session.value = null`; `_reconcileLocalData`, where an unbound
  database wipes nothing; `restore`, which binds nothing
- `frontend/lib/database/app_database.dart` - `clearAccountData`
- `frontend/lib/core/database/key_value_table.dart` - `deviceScopedKeys`
- `frontend/lib/sync/sync_module.dart` - `_onSessionChanged`, the only
  place a stack is suspended
- `frontend/lib/sync/domain/sync_scheduler.dart` - `_release`, which
  awaits the flush before closing the client
- `frontend/lib/sync/data/snapshot_queue.dart` - `flush`, which writes a
  row for any payload; `frontend/lib/notes/domain/label_service.dart` -
  `snapshot`, never null
- `frontend/lib/sync/data/sync_repository.dart` - the cursor written as a
  key/value row; `pendingChangeCount`, queued rows only
- `frontend/lib/notes/domain/editor_session.dart` - `dispose` and
  `_settle`, started without awaiting;
  `frontend/lib/notes/data/document_repository.dart` - `store`, an upsert
- `frontend/lib/notes/domain/note_service.dart` - `releaseHeldVersions`,
  `_sealedAgain`; `frontend/lib/app.dart` - the post-frame chain
- F085's plan - its risk about the sign-out order
