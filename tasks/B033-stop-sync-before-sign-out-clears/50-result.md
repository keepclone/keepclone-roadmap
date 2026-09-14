# Result — B033 Stop syncing before signing out empties the device

## Commit

```text
fix(auth): stop what still writes before signing out empties the device

Signing out cleared the database first and dropped the session last,
and only that session change stopped sync. A flush applying a page, a
transfer pass storing a blob, a debounce firing or a closed editor's
settle could write the old account back into an empty, unbound
database, and the next account to enrol kept it.

Whatever writes now registers with AuthService: it is settled before
the warning counts, stopped before the clear, and resumed if signing
out fails. Sync closes its client first, so the stop never waits on the
server. Enrolment wipes an unbound database; restore binds one.

Closes B033
```

## Summary

`AuthService.signOut` now runs **stop every writer → clear → drop the
session**. What writes is a hook in `auth/domain` (`AccountDataWriter`:
`settle`, `stop`, `resume`) that `app.dart` fills with two registrations,
notes first, then sync; auth imports neither and notes imports nothing of
auth. The account screen settles the writers before it counts, so an edit
still in the debounce buffer and a closed editor still sealing a picture
are in the warning. Where to look first:

```yaml
order_and_failure: frontend/lib/auth/domain/auth_service.dart (signOut, _stopWriters, _stayBehindFailedSignOut, _resume)
the_cut_off:       frontend/lib/sync/domain/sync_scheduler.dart (cutOff) — closes the client and the blob service before waiting, unlike _release
drawings:          frontend/lib/sync/domain/blob_service.dart (close, _keepFetched) — a download answered after the cut-off is not kept
queue_stop:        frontend/lib/sync/data/snapshot_queue.dart (stop, _heldByStop) — waits for a snapshot already past its check
notes_writer:      frontend/lib/notes/domain/note_service.dart (trackSettle, settleSessions, stopWriting)
binding:           AuthService._reconcileLocalData (unbound is wiped) and restore (unbound is bound)
```

## Changes

```yaml
frontend/lib/auth/domain/account_data_writer.dart: new — the hook and its contract
frontend/lib/auth/domain/auth_service.dart: >-
  addAccountDataWriter (returns its removal), settleAccountDataWriters,
  signOut's order; a failed stop or clear rebinds the database to the
  session's account and resumes what was stopped, in reverse, each on its
  own — a failed rebind or resume is logged and does not replace the
  error that is rethrown. Takes a Logger. Enrolment wipes an unbound
  database; restore binds an unbound one.
frontend/lib/auth/domain/local_account_data.dart: class doc — when the binding is written, and why unbound means nobody's
frontend/lib/auth/presentation/account_screen.dart: >-
  settles before counting; a failed settle is logged and adds "Some recent
  changes could not be saved and will be lost."; a failed sign-out is
  logged, shown in a snackbar, and leaves the page. The dialog is now a
  private _SignOutDialog widget.
frontend/lib/sync/sync_module.dart: >-
  implements AccountDataWriter: settle = makeBufferedEditsDurable (also
  the first half of deliverOnTheWayOut); stop = queue stop + scheduler
  cut-off, remembering the session it stopped under; resume = reopen and
  assemble a fresh stack; any other session value ends the stop. Wires
  closeBlobs to the session's BlobService.close.
frontend/lib/sync/domain/sync_scheduler.dart: cutOff — stop the timer, forget the stack, cancel the pass and keep it, close the blobs and the client, wait for flush, pass and a blob being kept
frontend/lib/sync/domain/sync_activation.dart: SyncActive.closeBlobs, the hook a cut-off closes the stack's BlobService through
frontend/lib/sync/domain/blob_service.dart: close — open keeps nothing it downloads afterwards and hands the picture back; close waits for a store open had already begun
frontend/lib/sync/data/snapshot_queue.dart: stop/reopen; while stopped flush, flushAll and resumeScheduled write nothing and markDirty buffers nothing
frontend/lib/notes/domain/note_service.dart: trackSettle, settleSessions, stopWriting, resumeWriting; releaseHeldVersions honours the stop before each note
frontend/lib/notes/domain/editor_session.dart: dispose hands its settle to NoteService.trackSettle
frontend/lib/app.dart: registers _NotesWriter (over NotesModule) then SyncModule; removes both in dispose
```

## Tests

```yaml
fvm dart format .: no changes left
fvm flutter analyze: No issues found
fvm flutter test: +2431, All tests passed (baseline +2373)
cairn arch check: no findings
cairn adr check: no findings
greps:
  auth_service imports sync/: nothing
  addAccountDataWriter in app.dart: two, notes first
  notes imports auth/domain: nothing
  account_screen: settleAccountDataWriters only
  sync_module: AccountDataWriter
  "bound to nobody" in ADR-0013: the 2026-08-19 entry and the 2026-09-14 revision
  auth.md: signOut and AccountDataWriter in the new section
reproduced_first: >-
  test/auth/sign_out_test.dart's held-pull test was red on the unchanged
  code (the pulled note in `notes` after signOut returned), see the log
new_tests:
  test/auth/sign_out_test.dart (new, real AuthService + SyncModule over one database): >-
    held pull; transfer pass storing a fetched blob; server never answering
    a pull and an upload (its fake fails held calls on close); a buffered
    edit counted once settled; a debounce that would fire after the clear;
    a closed editor's picture counted once settled; leaving the foreground
    between stop and clear; resumeScheduled during a sign-out; a closed
    editor sealing, then sign-out; the launch release sealing, then
    sign-out; a drawing's download answered after the sign-out keeps
    nothing and is not waited for; enrolling into another account afterwards (no old notes,
    first pull from null); the next sign-in pushing an edit
  test/auth/auth_service_test.dart: order; settle order; removal; clear failure (resume in reverse, binding back); a resume that throws (logged, the rest resumed, the clear's error rethrown); a rebind that throws (logged, resumed, same error); stop failure; restore binds/leaves/no session; revocation after a binding restore keeps work; unbound enrolment wipes
  test/auth/account_screen_test.dart: nothing settling; buffered edit counted; closed editor still settling counted (dialog waits); settle failure line + still signs out; sign-out failure snackbar, page and session stay; sign-out with the real writers under a fake clock
  test/sync/sync_module_test.dart: settle; stop drops buffer, closes client, writes nothing on the way out; stop does not wait on a silent server; resume on a new client; next session after a stop; stop before the launch drop
  test/sync/sync_scheduler_test.dart: cut-off releases and closes blobs before flush and pass end and completes after both; closes blobs where a release does not; completes at once when idle; no loop afterwards; next activation runs
  test/sync/blob_service_test.dart: a download answered after close is handed back and not kept; close waits for a download already being kept
  test/sync/snapshot_queue_test.dart: stopped drops buffer and debounce; markDirty while stopped; resumeScheduled while stopped; stop waits for a snapshot being taken; a failing one does not fail the stop; reopen
  test/notes/editor_session_test.dart: settleSessions and stopWriting wait for a closed session's writes; idle completes at once; failing settle logged; release refused while stopped and again after resume; release after a settle; release under way stops after its note
existing_tests_changed: >-
  three auth_service_test expectations that counted clears after a first
  enrolment (intended; see the log); sync_module_test's fake server now
  fails a gated call on close. The release/dispose tests the Boundaries
  name are unchanged and green.
by_hand: none — no device or live-stack check is part of this plan
```

## Documentation

```yaml
frontend/doc/architecture/auth.md: >-
  "Signing out" section with its SD, the hook, why notes is a writer and
  goes first, why sync cuts off and closes the blobs, the dialog and the
  failure paths (each writer resumed on its own); the trap
  "A closed editor still writes, so signing out has to wait for it" binding
  auth_service.dart, sync_module.dart, note_service.dart, editor_session.dart
frontend/doc/architecture/sync-scheduler.md: the cut-off beside the release, closing the blobs too; the queue's reason to be in the module
frontend/doc/architecture/attachments.md: a closed BlobService keeps nothing it downloads
frontend/doc/architecture/editor.md: closing never waits on the settle; signing out does
frontend/doc/architecture/rejoining-an-account.md: the binding is written on every path that leaves a device signed in; unbound is wiped
doc/adr/0013-deletion-via-tombstone-and-purge.md: >-
  dated 2026-09-14 revision quoting "a database bound to nobody has nothing
  to reconcile" and recording its reversal as intended; `revised:` updated.
  The 2026-08-19 entry is not rewritten.
ADR-0003: >-
  re-read, not edited. Its 2026-08-09 revision still holds: the binding to
  the account being enrolled into is still the rejoin signal, because
  restore only binds an unbound database to the account whose session it
  holds.
left_alone: >-
  doc/recovery.md's sign-out answer (still true), the slice registries
  (Boundary), clearAccountData and deviceScopedKeys (Boundary)
```

## Follow-up

- **A secure-storage clear failing after the database clear** leaves the
  device signed in over an empty database that pulls again; if the keyring
  store had already been cleared, the next launch lands on the recovery
  gate. Visible, not silent; accepted in the plan.
- **A seal that never ends holds the dialog and the stop.** Local work
  only, not guarded, not seen in the tests.
- **The cut-off waits behind an activation already being applied.** Only
  reachable when a session change's release is still waiting on a flush —
  a revocation with the account screen left on the navigator — and then
  bounded by `ApiClient`'s timeouts.
- No progress state was added for a tap that waits a seal's second or two;
  the plan leaves that to the maintainer.
