# Plan — B033 Stop syncing before signing out empties the device

## Analysis

```yaml
sign_out:
  frontend/lib/auth/domain/auth_service.dart:
    signOut (~230): >-
      clear, keyring store, session store, then _session = null. Nothing
      before the clear stops anything.
    _reconcileLocalData (~197): >-
      same account rejoins; another account clears; no binding clears
      nothing. The doc comment calls the last "a first enrolment".
    restore (~106): reads the session and the keyring; binds nothing
    imports: nothing from sync, and the plan keeps it that way
  frontend/lib/auth/presentation/account_screen.dart:
    _signOut (~98): >-
      refreshStatus, queuedBlobDeleteCount, pendingUploadCount, dialog,
      auth.signOut, popUntil. No try/catch: a throw is an unhandled async
      error from the tap. The screen already shows SnackBars (~64).
  frontend/lib/auth/domain/local_account_data.dart: accountId, bindTo, clear, ...
  frontend/lib/database/app_database.dart:
    clearAccountData (~83): >-
      one transaction; keeps deviceScopedKeys only, so the binding and the
      cursor go with the rows
who_writes_account_data_after_the_clear:
  flush: >-
    SyncScheduler._release (~231) cancels the transfer pass, awaits the
    flush in flight, then release() closes the client. It is reached only
    through SyncSuspended, which SyncModule._onSessionChanged (~450) emits
    when the token changes, which is after the clear.
  transfer_pass: >-
    AttachmentTransfers.cancel sets a flag checked before store writes;
    BlobService.storeFetched (~186, ~390) and confirmUploaded (~279) can
    already be running when it lands, and _release does not wait for the
    pass.
  snapshot_queue: >-
    frontend/lib/sync/data/snapshot_queue.dart. markDirty arms a timer in
    the queue's own zone; flush (~166) assembles, then inserts a
    record_snapshots row for any non-null payload. LabelService.snapshot
    and DeviceNameService.snapshot never return null, so a timer firing
    after the clear writes a row. flushAll (~288) is what
    deliverOnTheWayOut calls, so leaving the foreground during sign-out
    writes one too. The buffer is in memory and outlives the session.
    resumeScheduled (~316), chained after releaseHeldVersions at launch,
    calls markDirty outside any transaction, so its scheduled row is a
    write of its own.
  notes: see notes_writers
notes_writers:
  a_live_editor_cannot_meet_the_account_screen: >-
    AccountScreen is pushed from two places, both on the notes list:
    NotesListScreen._openAccount (~171) and KeysMissingBanner (~47, shown
    in the list at ~323). NoteEditorScreen is a full MaterialPageRoute
    pushed over the list or the trash (~349, ~453, trash_screen ~165) on
    every platform. There is no wide split layout (the list's
    LayoutBuilder ~484 lays out the masonry only). While an editor is
    open, the list and its button are covered.
  a_closed_editor_keeps_writing: >-
    EditorSession.dispose (~459) starts _settle unawaited. _settle waits
    for every tracked write (_track ~432: recordTransaction, updateTitle,
    attachImage, settleBehind for a multi-picture pick), then calls
    NoteService.endSession. Sealing a photograph takes seconds, so
    back, account, "Sign out and delete" can all happen inside one settle.
  what_a_late_settle_writes_after_the_clear:
    recordTransaction: >-
      DocumentRepository.store is insertOnConflictUpdate (~69), so it
      re-creates a plaintext document row for a note the clear removed,
      plus a scheduled_snapshots row through markDirty
    attachImage: BlobService.attach (blob row and bytes), then NoteService.attach (attachment row)
    endSession: >-
      _attachmentsForReleaseCopy seals copies through copyHeld (blob row
      and bytes) before _release. _release, _discardIfEmpty and flushPending
      read the database first and find nothing once it is cleared.
  releaseHeldVersions: >-
    NoteService (~758), post-frame at launch after the unnamed blob drop
    (app.dart ~220), with no-one waiting. Each held note seals its copy's
    pictures (copyHeld) and then runs _release, whose transaction re-reads
    the held version and writes nothing once the clear has removed it. So
    what can land after the clear is a seal already running: a blob row
    and bytes. It needs a sign-out within seconds of a launch that found
    a held version.
  nothing_else: >-
    no Timer, periodic or post-frame write in notes, settings or auth
    domain code besides these (grep, 2026-09-14). AuthModule's
    _checkAccountKeys reads the network and publishes a flag. List actions
    and their undo snackbars are on the list the account screen covers.
counting: >-
  SyncRepository.pendingChangeCount (~226) counts record_snapshots only,
  so an edit still in the buffer is not in the warning today.
wiring:
  frontend/lib/main.dart: AuthService built and restored before runApp
  frontend/lib/app.dart: >-
    AuthModule, then SyncModule (~195) in initState. The composition root
    may reach auth/domain and sync_module.dart.
slices: >-
  sync may reach auth/domain/**; auth may reach sync/domain/** and
  sync_module.dart; app reaches both. Notes reaches auth only through
  auth/presentation/**, so notes cannot implement an auth/domain
  interface without a new edge; app.dart adapts it instead. Auth does
  not reach notes at all, so the account screen cannot ask NoteService
  for its settles; it asks through the hook.
binding_elsewhere:
  ADR-0013 (~330, in the 2026-08-19 revision): >-
    "a database bound to nobody has nothing to reconcile, one bound to
    another account is wiped, and one bound to this account rejoins"
  ADR-0003 2026-08-09 revision: >-
    a restart restores without enrolling, so the binding is the signal. A
    restore that binds an unbound database keeps that true.
  frontend/doc/architecture/rejoining-an-account.md: enrolment and restore
  frontend/lib/auth/domain/local_account_data.dart: class doc on the binding
```

## Implementation Strategy

The maintainer settled the shape on 2026-09-14; `10-description.md`
records each decision. The plan is those decisions put into code.

```text
SD  sign-out, after this task
AccountScreen      NoteService / SyncModule  AuthService              database
 tap sign out ────────────────────────────▶ settleAccountDataWriters
                                             settle writers, in the order
                                             they were registered
                    notes settle ◀──────────
                     wait for every closed editor's settle
                     (its edits reach the buffer)
                    ────────────────────────▶
                    sync settle ◀───────────
                     queue.flushAll ───────────────────────────────────▶ rows
                    ────────────────────────▶
            ◀─────────────────────────────── done
 refreshStatus, counts, dialog (a settled edit and a buffered one are counted)
 confirm ─────────────────────────────────▶ signOut
                                             stop writers, in the order
                                             they were registered
                    notes stop ◀────────────
                     wait for every closed editor's settle
                     and a release of held versions under way;
                     start neither again
                    ────────────────────────▶
                    sync stop ◀─────────────
                     queue: drop buffer, wait for a snapshot
                            being taken, write nothing
                     scheduler: cancel pass, close client,
                            wait for flush and pass to unwind
                    ────────────────────────▶
                                             clear ────────────────────▶ empty, unbound
                                             keyring, session stores
                                             session = null
                                              (SyncModule: already stopped;
                                               the stop ends with the session)
 gate swaps to login

 on a throw after stop:  bind the database to the session's account
                         if unbound, resume every writer, rethrow
 AccountScreen:          log it, show the error, stay on the screen
```

```yaml
the_hook:
  declared_in: frontend/lib/auth/domain/account_data_writer.dart
  shape: >-
    abstract interface class AccountDataWriter { Future<void> settle();
    Future<void> stop(); Future<void> resume(); }. settle() completes
    once what the writer has under way has become durable, without
    stopping anything; it is what a count of undelivered work reads
    after. stop() completes once the writer will write no account data
    before resume() is called. resume() undoes a stop the sign-out could
    not finish. What a writer does once the session has changed is its
    own business: sync reopens, and notes has nothing to reopen.
  settling: >-
    AuthService.settleAccountDataWriters() settles them in registration
    order and clears nothing. A throw propagates, and the account screen
    logs it and still opens the dialog: the count it has, plus a line
    that some recent changes could not be saved and will be lost. Sync's
    settle fails when flushAll cannot write the buffer, typically a full
    disk, which is when someone may most want to leave the device; the
    clear is a delete and may still succeed. Notes' settle cannot throw
    (a settle logs its own failure, as _settle does today). Whether the
    writers after the throwing one still settle is not a question: sync
    is last. Notes before sync is what makes a
    settle's edits reach the buffer before the buffer is made durable.
  registration: >-
    AuthService.addAccountDataWriter(AccountDataWriter writer) returning
    a void Function() that removes it, the shape RecordHandler.bind
    already has. More than one may register; signOut stops them in the
    order they were registered and resumes those it stopped in reverse.
  wired_in: >-
    frontend/lib/app.dart registers two writers and removes both in
    dispose: first the notes writer, an adapter app.dart builds over
    NoteService's two methods (notes does not import auth/domain), then
    SyncModule, which implements the interface. SyncModule gains no
    dependency on AuthService.
  why_notes_first: >-
    a settle finishing while sync still runs seals its copies and queues
    its snapshot normally, and then the clear removes them. Stopped the
    other way round, the same settle finds no BlobService, logs that
    nobody is signed in and drops the copy's pictures, which is noise on
    a device about to be wiped. Either order is safe, because the clear
    comes after both.
notes: >-
  NoteService gets settleSessions, stopWriting and resumeWriting.
  settleSessions completes once no editor settle that has started is
  still running (with none running it completes at once, and awaits no
  pre-completed future; see the root-zone risk). stopWriting does the
  same wait, also for a releaseHeldVersions under way, and sets the flag. The
  stopped flag guards releaseHeldVersions only: a release under way ends
  before its next note, and one that starts while stopped releases
  nothing. A release refused this way is not retried in this process;
  the held rows are either cleared or taken at the next launch, as a
  release that never ran already is. Settles are never refused, only
  waited for: none can start while the account screen is up, and one
  started before is the thing being waited on. resumeWriting clears the
  flag. Nothing reopens notes on a session change, because the only
  thing the flag refuses runs once per launch. To make a settle
  trackable, EditorSession._settle hands NoteService the writes it waits
  for together with the endSession that follows, so NoteService holds
  the whole settle as one future. EditorSession keeps choosing which
  writes count (_track, settleBehind).
sync_module:
  stop: >-
    marks the module stopped (a token change for the same session
    re-assembles nothing), stops the queue, and asks the scheduler to cut
    off the current stack
  resume: >-
    clears the mark, reopens the queue, and assembles a fresh stack for
    the session in hand; the stopped one's client is closed
  session_change_after_stop: >-
    clears the mark and reopens the queue whatever the new value is, so
    the next sign-in syncs and takes edits as before
  settle: >-
    makeBufferedEditsDurable, a method that is also the first half of
    deliverOnTheWayOut, which then calls it. The account screen reaches
    it only through settleAccountDataWriters, after notes has settled.
scheduler: >-
  a cut-off that is not SyncSuspended: stop the timer, forget the stack,
  cancel the pass, release (close the client), then wait for the flush
  in flight and for the pass to finish. With the client closed both
  unwind without the network. SyncSuspended, dispose and the revocation
  path keep today's order.
queue: >-
  a stopped state in which flush, flushAll and resumeScheduled write
  nothing and markDirty buffers nothing (a markDirty inside a domain
  transaction still writes its row there, and the clear removes it),
  timers are cancelled and the buffer dropped, and stop completes only
  after a flush already past its check has committed or given up.
  Reopened by SyncModule.
transfer_pass: >-
  unchanged. run() awaits storeFetched and confirmUploaded in sequence,
  so once its future completes no store write is running; the scheduler
  keeps that future before it forgets the pass
auth_service:
  signOut: stop writers, then the three clears, then keyring and session null
  _reconcileLocalData: >-
    rejoin when bound to this account; otherwise clear; then bind. The doc
    comment says why an unbound database with rows exists at all: a
    writer that outran a sign-out, or anything else that left rows with
    no binding.
  restore: >-
    with a session, bind an unbound database to session.accountId. A
    database bound to another account is left alone: enrolment is what
    reconciles, and restore does not reach it.
```

Rejected on the way:

```yaml
drop_the_session_first_then_clear: >-
  a kill in between leaves a signed-out device with a readable copy, and
  a sign-in started behind the login screen races the clear
constructor_port_on_AuthService: >-
  AuthService is built and restored in main.dart before SyncModule exists
order_in_the_account_screen: the next caller of signOut would lose it
wait_for_the_flush: >-
  against a slow server a flush is several requests of up to 10 s headers
  and 20 s body each, so the dialog could hang for tens of seconds
cut_off_on_every_release: >-
  not asked for; revocation and re-enrolment keep the release F085 left,
  and the tests that pin it
stop_flushes_the_buffer: >-
  the dialog already made it durable and counted it; a stop that writes is
  a writer the clear races
write_fence_in_the_database: an epoch check on every sync write; clever, and every writer would have to carry it
notes_cannot_overlap: >-
  holds for a live editor and not for a closed one: a settle outlives its
  route by as long as a seal takes, and its document write is an upsert
notes_refuses_writes_while_stopped: >-
  there is nothing to refuse. No editor can open under the account
  screen; the settles that matter began before the stop and have to
  finish, not fail
NoteService_implements_AccountDataWriter: >-
  a new notes → auth/domain edge for one interface; the adapter in
  app.dart costs three lines
counting_before_settles_finish: >-
  a settle ending after the count puts its edits into the buffer, and
  sync's stop drops them: text and pictures lost with no warning. Waiting
  costs nothing when nothing is settling, and a seal's second or two when
  one is, the price sign-out already pays (maintainer, 2026-09-14)
account_screen_reads_NoteService: auth does not reach notes
a_settle_method_on_SyncModule_and_one_on_NoteService_called_by_the_screen: >-
  the screen would have to know the order between them, which is the
  order the hook's registration already carries
```

## Files to Modify

```yaml
frontend/lib/auth/domain/account_data_writer.dart: new; the hook and its contract
frontend/lib/auth/domain/auth_service.dart: addAccountDataWriter, settleAccountDataWriters, signOut order and failure path, _reconcileLocalData, restore binds
frontend/lib/auth/domain/local_account_data.dart: class doc on when the binding is written
frontend/lib/auth/presentation/account_screen.dart: settleAccountDataWriters before refreshStatus and the counts; catch, log and show a failed sign-out
frontend/lib/sync/sync_module.dart: the writer (settle, stop, resume), the stopped mark, makeBufferedEditsDurable, deliverOnTheWayOut through it
frontend/lib/sync/domain/sync_scheduler.dart: the cut-off, beside _release
frontend/lib/sync/data/snapshot_queue.dart: stopped state; wait for a flush in progress
frontend/lib/notes/domain/note_service.dart: settleSessions, stopWriting, resumeWriting; settles tracked; releaseHeldVersions honours the flag
frontend/lib/notes/domain/editor_session.dart: _settle handed to NoteService as one future
frontend/lib/app.dart: register the notes adapter, then the sync module; remove both
frontend/test/notes/: the settle and release claims, beside the existing NoteService and EditorSession tests
frontend/test/auth/auth_service_test.dart: order, failure, enrolment, restore
frontend/test/auth/account_screen_test.dart: count, failure
frontend/test/sync/sync_module_test.dart: stop, resume, session change after stop
frontend/test/sync/sync_scheduler_test.dart: the cut-off
frontend/test/sync/snapshot_queue_test.dart: the stopped state
frontend/test/app_test.dart or a new test: the end-to-end claims below
frontend/doc/architecture/auth.md: >-
  sign-out section with its SD, naming both writers and why notes is one;
  and a trap ("a closed editor still writes, so signing out has to wait
  for it") binding auth_service.dart, sync_module.dart,
  note_service.dart and editor_session.dart
frontend/doc/architecture/sync-scheduler.md: the cut-off beside the release
frontend/doc/architecture/editor.md: >-
  "Nothing waits on the settle itself" (~302) stops being true: signing
  out waits for it, and a close still does not
frontend/doc/architecture/rejoining-an-account.md: restore binds; unbound is wiped
doc/adr/0013-deletion-via-tombstone-and-purge.md: a dated revision, and revised: in the frontmatter
```

## Task Checklist

1. Baseline: `fvm flutter analyze`, `fvm flutter test`, `cairn arch check`,
   `cairn adr check`, and the grep lines below, before any edit.
2. Reproduce first: a test that signs out while a pull is held open and
   finds rows or a cursor after the clear, red on today's code. If it
   cannot be made red, stop and report to the maintainer before fixing.
3. The hook in `auth/domain`, `settleAccountDataWriters`, and `signOut`'s
   order and failure path.
4. The queue's stopped state.
5. The scheduler's cut-off.
6. `SyncModule` as the writer; `makeBufferedEditsDurable` and
   `deliverOnTheWayOut` through it.
7. `NoteService.settleSessions` / `stopWriting` / `resumeWriting`, the
   settle handed over by `EditorSession`.
8. `app.dart`: the notes adapter registered before the sync module.
9. Enrolment wipes an unbound database; restore binds one.
10. The account screen: writers settled before counting; the failure
    shown.
11. Tests for every claim below.
12. Docs, the trap, ADR-0013's revision; re-read ADR-0003's 2026-08-09
    revision and say in the result that it still holds.
13. Format, analyze, the full gate. `40-log.md`, `50-result.md`.

### What the tests have to prove

Sign-out, through the real `AuthService` and `SyncModule` over one database:

- Signing out while a pull is held open leaves no note, no cursor and no
  binding once `signOut` has returned, and nothing is written afterwards
  when the held response is released.
- Signing out while a transfer pass is storing a fetched blob leaves no
  blob row and no blob bytes written after the clear.
- Signing out against a server that never answers returns, for a flush and
  for a transfer pass. The claim is about closing the client, so it only
  counts if the test's transport fails a pending request when it is closed.
- An edit still buffered when the dialog opens is in the warning's count,
  and after sign-out the database holds no queued row.
- An editor closed with an edit still settling, followed at once by
  "Sign out", is counted in the warning: the dialog opens only after the
  settle has finished and its snapshot has been made durable. The same
  holds for a picture still being sealed.
- With nothing settling, the dialog opens without waiting on anything but
  the database.
- Leaving the foreground between the stop and the clear writes no row.
- An editor closed while a picture is still being sealed, followed at once
  by a sign-out, leaves no document row, no attachment row, no blob row
  and no blob bytes after the clear.
- A sign-out while the launch's release of held versions is sealing a
  copy's picture leaves no blob row, no bytes and no copy note after the
  clear. With several held notes, a release under way releases none after
  the stop.
- The launch's resumption of scheduled snapshots, reached during a
  sign-out, writes no row.
- After such a sign-out, enrolling into another account shows none of the
  previous account's notes, and that account's first pull asks from the
  beginning of its log.
- After such a sign-out, the next sign-in syncs and takes edits as before.

`AuthService`:

- Writers are stopped before the clear, and the session goes null only
  after the clear.
- Settling runs every writer's settle in registration order, stops none,
  clears nothing and leaves the session.
- A clear that throws leaves the session, resumes every stopped writer,
  leaves the database bound to the session's account, and rethrows.
- A stop that throws resumes those already stopped, clears nothing, and
  rethrows.
- Enrolling with an unbound database that holds rows wipes them.
- Restoring a session with an unbound database binds it to that session's
  account; a bound one is unchanged; restoring no session binds nothing.
- A device signed out by revocation after a restore that bound the
  database, and enrolled again into the same account, keeps its
  undelivered work.

`SyncModule` and the scheduler:

- After a failed sign-out resumes it, sync runs again for the same session
  on a new client.
- A suspension by session change still waits for the flush in flight, and
  dispose still does not wait for a pass that never ends (existing tests
  stay green unchanged).

`NoteService` and `EditorSession`:

- `settleSessions` and `stopWriting` do not complete while a closed
  session's settle, or the writes it waits for, is still running, and
  `settleSessions` sets no flag: a release after it still releases.
- A session closed and settled with no stop in play settles exactly as
  before (the existing close, discard and release tests stay green
  unchanged).
- After `resumeWriting`, a later `releaseHeldVersions` releases again.

Account screen:

- A sign-out that throws shows the error and leaves the account screen up.
- A settle that throws still opens the dialog, with the count and the
  line saying some recent changes could not be saved and will be lost;
  the error is logged. Confirming still signs out.

## Boundaries

```yaml
AuthService_imports: >-
  nothing from lib/sync/. The hook lives in auth/domain and the wiring in
  app.dart.
slice_registries: >-
  no edit to frontend/doc/slices/*/meta.yml and no new approved exception;
  cairn arch check passes as it is
signOutAfterRevocation: >-
  unchanged: no stop, no clear, keeps data and keyring. It still reaches
  sync only through the session going null.
SyncSuspended_release_and_dispose: >-
  keep today's order (wait for the flush, then close; cancel the pass and
  do not wait). Only the sign-out cut-off closes first. The tests "a
  release cancels the pass in flight and does not wait for it" and
  "dispose does not wait for a pass that never ends" stay as they are.
clearAccountData_and_deviceScopedKeys: >-
  unchanged. The binding and the cursor must go in the same transaction as
  the rows.
deliverOnTheWayOut: >-
  same behaviour while not stopped: buffer durable, then a flush under the
  exit timeout, no transfer pass
account_screen: >-
  calls settleAccountDataWriters, then refreshStatus and the counts it
  reads today, then signOut. It names neither NoteService nor
  makeBufferedEditsDurable, and stops nothing itself; both orders live in
  AuthService and in the registration.
notes_imports: >-
  nothing new from auth: the notes writer is an adapter in app.dart, and
  notes/domain does not import auth/domain
EditorSession_close: >-
  dispose still starts the settle without awaiting it; nothing may delay a
  screen closing. What counts as outstanding (_track, settleBehind) and
  what endSession does (discard, flush, release) are unchanged.
releaseHeldVersions_order: >-
  still post-frame, after the unnamed blob drop and before
  resumeScheduled, with no one waiting on it
restore_with_another_accounts_binding: left alone; enrolment reconciles
enrolment_rejoin: the same-account branch (_rejoinAfterSignOut) is unchanged
blob_files_on_disk: >-
  deleting bytes already stored before the clear is not this task; only
  bytes written after it are
adr_history: >-
  ADR-0013's 2026-08-19 entry is not rewritten; the change is a new dated
  revision that quotes the sentence and says it is intended
backend: untouched
```

## Definition of done

```sh
cd frontend && fvm dart format .              # no changes left
cd frontend && fvm flutter analyze            # no issues
cd frontend && fvm flutter test               # all green
cairn arch check                              # no findings
cairn adr check                               # no findings
grep -n "^import .*sync/" frontend/lib/auth/domain/auth_service.dart
                                              # returns nothing
grep -n "addAccountDataWriter" frontend/lib/app.dart
                                              # two registrations, notes first
grep -rn "^import .*auth/domain" frontend/lib/notes/
                                              # returns nothing
grep -n "settleAccountDataWriters\|makeBufferedEditsDurable" frontend/lib/auth/presentation/account_screen.dart
                                              # settleAccountDataWriters only
grep -n "AccountDataWriter" frontend/lib/sync/sync_module.dart
                                              # the writer is here
grep -n "bound to nobody" doc/adr/0013-deletion-via-tombstone-and-purge.md
                                              # the old entry and the new revision
grep -n "signOut\|AccountDataWriter" frontend/doc/architecture/auth.md
                                              # the sign-out order is documented
```

## Risks

- **Closing the client aborts in flight only as far as `http` 1.6.0
  does.** Read in preparation: `IOClient.close` closes its `HttpClient`
  with `force: true`, and `BrowserClient.close` aborts every open request.
  `ApiClient.close` (`core/network/api_client.dart:330`) closes that
  client. A different client under `ApiClient`, or an `http` upgrade that
  changes this, puts the network back into the stop's wait. The unit test
  cannot show it, because its fake decides what close does.
- **A test fake that ignores close proves nothing.** `_FakeServer` in
  `sync_module_test.dart` records `closed` but does not fail pending
  requests. A stop test over it either hangs or passes without cutting
  anything off.
- **The scheduler forgets the pass it has to wait for.** `_release` sets
  `_transfersInFlight` to null as it cancels, and `run()` awaits each store
  write in sequence, so waiting for the `run()` future is enough only if
  the cut-off keeps hold of it first. What would show it: the transfer
  sign-out test finds a blob row.
- **A queue flush past its check.** `flush` removes the record from the
  buffer before it assembles, so a stop that only drops the buffer misses a
  flush already assembling. What would show it: the buffered-edit sign-out
  test finds a row.
- **The stopped mark and the session listener.** After stop, the session
  going null gives the same null token the module already holds, and
  `_onSessionChanged` returns early. If reopening the queue sits behind
  that early return, the next sign-in's edits are never queued. What would
  show it: the "next sign-in takes edits" test.
- **A failure after the database clear.** If a secure-storage clear
  throws, the device stays signed in with an empty database, rebound and
  re-pulling. If the keyring store was already cleared, the next launch
  lands on the recovery gate. This is visible and not silent, so it is
  accepted. Say so in the result.
- **A settle that never ends holds the dialog.** `settleSessions` and
  `stopWriting` wait for a seal and a database write, which are local work
  with no network in them. A seal that hangs would keep the dialog from
  opening. A timeout on the dialog alone would not help, because the stop
  would hang on the same seal. What would show it: a settle test with a
  seal that does not complete. It is not guarded against; name it in the
  log if it is seen.
- **The tap has no visible answer while a seal settles.** The dialog opens
  a second or two late. Today's `_signOut` already awaits
  `refreshStatus` and two counts before it opens, with nothing on screen,
  so this lengthens a wait that exists rather than adding one. What
  would show it: running the app and closing an editor on a large
  picture. No progress state is added unless the maintainer asks.
- **Handing the settle to `NoteService` moves where a failure is logged.**
  `_settle` logs and swallows today. The handed-over future must do the
  same, or a failing settle becomes an unhandled error or fails
  `stopWriting` and with it the sign-out. What would show it: a settle
  test whose `endSession` throws.
- **A buffered record dropped by a stop that is then resumed.** None is
  expected, because the dialog made the buffer durable. If one exists, its
  `scheduled_snapshots` row is taken at the next launch, not now.
- **Widget test teardown.** Drift query streams and fake clocks hang
  closes (`frontend/doc/architecture/testing.md`). A stop that awaits a
  root-zone future under `fake_async` never resumes; `cairn context` on
  `sync_scheduler.dart` names the trap about `subscription.cancel()`.
- **The stop is called from inside `signOut`, not from a transaction, but
  the queue's flush is zone-bound.** "A drift transaction travels by
  `Zone`, in both directions" binds `snapshot_queue.dart`. A completer or
  timer the stopped state creates in the caller's zone, and not the
  queue's own, can end up inside a transaction it does not belong to.
