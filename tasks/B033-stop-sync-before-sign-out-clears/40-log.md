# Log — B033

## Baseline (before the first edit, branch cut from main at 0e3db02)

```yaml
fvm dart run build_runner build: regenerated lib/_gen (ignored; no diff)
fvm flutter analyze: No issues found
fvm flutter test: +2373, All tests passed
cairn arch check: no findings
cairn adr check: no findings
grep auth_service imports sync/: nothing
grep addAccountDataWriter app.dart: nothing (expected two after)
grep notes imports auth/domain: nothing
grep account_screen settle/makeBufferedEditsDurable: nothing
grep AccountDataWriter sync_module.dart: nothing
grep "bound to nobody" ADR-0013: one line (332), the 2026-08-19 entry
grep "signOut|AccountDataWriter" auth.md: one line (26), signOutAfterRevocation only
```

No gate line contradicts its own expectation before the work.

## Reproduced before fixing

`test/auth/sign_out_test.dart`, first test, over the real `AuthService`
(`DatabaseLocalAccountData`) and the real `SyncModule` on one database: a
pull held open at the server, `signOut`, then the pull released. Red on
the unchanged code — the pulled note is in `notes` after `signOut` had
returned:

```text
Expected: a List<NoteRow> that: is empty
Actual: [NoteRow(id: 5f8c6cfe-…, title: from the account, …)]
```

The test's server fails a held request when its client is closed, so the
same test is the cut-off's claim once it exists (plan risk: a fake that
ignores close proves nothing).

## Judgement calls inside the plan

```yaml
stop_that_throws: >-
  AuthService resumes the writers stopped before the failing one *and the
  failing one*. The plan says "resumes those already stopped"; a stop that
  throws may have stopped half its parts (sync's queue before its cut-off),
  and "a signed-in device never stays with sync stopped" decides it.
  resume() on a writer that is not stopped is harmless for both writers.
settle_handover: >-
  EditorSession keeps its _settle (what it waits for, endSession, and the
  log line) and hands the resulting future to NoteService.trackSettle,
  which holds it in a set. So the risk "handing the settle to NoteService
  moves where a failure is logged" did not arise; trackSettle still logs a
  failure that escapes, so stopWriting cannot fail for one (tested).
queue_resume_scheduled: >-
  Beyond "a flush past its check": stop() also waits for the row
  resumeScheduled is taking, because its markDirty is a write outside any
  transaction. Each row is one piece a stop waits for; the loop ends at
  the next row.
cut_off_serialised: >-
  SyncScheduler.cutOff runs on the activation chain (_pending), after
  every activation already received. It can only wait on the network if a
  session change's release is still waiting for a flush right before the
  sign-out — reachable only through a revocation with the account screen
  left on the navigator, and bounded by ApiClient's timeouts. Not guarded.
module_stop_mark: >-
  SyncModule remembers the Session object it was stopped under (identity;
  Session has no value equality). _followSessions landing after a stop
  assembles nothing; any other session value reopens the queue first, so
  the risk about reopening behind the early return is covered (test: "the
  session ending after a stop leaves the next sign-in syncing").
dialog_widget: >-
  The sign-out dialog became a private _SignOutDialog widget when it grew
  its second conditional line (frontend/CLAUDE.md: small private Widget
  classes). Its text is unchanged.
```

## Tests changed, not only added

- `test/auth/auth_service_test.dart`: three expectations counted clears
  after a first enrolment, which now wipes an unbound database — the
  intended change ADR-0013's 2026-09-14 revision records. "enrolling binds
  the local database to the account" became "enrolling with a database
  bound to no account wipes it, then binds it"; "signing out clears …" and
  "being signed out remotely keeps the local data" now count clears
  relative to before the act under test.
- `test/sync/sync_module_test.dart`: `_FakeServer` now fails a gated call
  when its client is closed (plan risk: a fake that ignores close proves
  nothing). No existing test body changed, and all stay green.

## Checked that the new tests can fail

- `NoteService.settleSessions` turned into an immediate return: the account
  screen test "an editor closed with an edit still settling is counted"
  goes red.
- `AuthService.signOut` with no stop of writers: nine of the thirteen tests
  in `test/auth/sign_out_test.dart` go red. The two enrolment tests stay
  green because enrolment now wipes an unbound database (the defence works
  on its own), and the two "counted once settled" tests do not sign out.

## Seen and left alone

`BlobImage` on the notes list under the account screen calls
`BlobService.open`, which downloads and then `storeFetched`s. It is no
registered writer. Closing the client aborts the download, so what is left
is the narrow case where the bytes had already arrived and were being
opened when the stop came. Not in this plan; named in the result's
follow-up.

ADR-0003's 2026-08-09 revision re-read: "the local database being bound to
the account now being enrolled into *is* the signal" still holds — restore
binds only an unbound database, and only to the account whose session the
device holds and syncs.

## Done gate

```yaml
fvm dart format .: 360 files, 0 changed
fvm flutter analyze: No issues found
fvm flutter test: +2425, All tests passed
cairn arch check: no findings
cairn adr check: no findings
greps: every line as the plan expects (auth_service imports no sync/; two
  registrations in app.dart, notes first; notes imports no auth/domain;
  account_screen names settleAccountDataWriters only; AccountDataWriter in
  sync_module.dart; "bound to nobody" twice in ADR-0013; the sign-out order
  in auth.md)
```

## Review, round 1 (maintainer, 2026-09-14)

Sent back with two changes, both the maintainer's:

```yaml
blob_image_after_the_stop: >-
  "the same bug B033 closes" — closed inside sync. SyncActive carries a
  closeBlobs hook, SyncModule wires BlobService.close to it, and cutOff
  calls it right after cancelling the pass. BlobService.open checks the
  closed mark before it stores and hands the picture back unkept.
  Beyond the literal ask: close() also waits for a store open had already
  begun, because a check alone leaves the store it passed racing the
  clear — the same shape as the queue's stop. The "Seen and left alone"
  entry above is superseded by this.
resume_each_on_its_own: >-
  _resume runs each writer's resume in its own try and logs a failure
  (AuthService takes a Logger now). The rebind in the failed sign-out's
  recovery got the same treatment: a failure there is logged and no
  longer replaces the clear's error, which is the same "hide the original
  error" the maintainer named. AccountDataWriter.resume no longer promises
  not to throw.
never_finishing_seal: stays a follow-up (maintainer)
```

Checked that the new tests can fail: without the closed check in
`BlobService._keepFetched`, the e2e "a picture being drawn whose download is
answered after signing out keeps nothing" and the unit "keeps nothing of a
download answered after it was closed" go red; with `_resume` back to a plain
loop, "is resumed each on its own when a resume fails" goes red.

Gate after round 1: format 0 changed; analyze clean; `fvm flutter test`
+2431, all passed; `cairn arch check` and `cairn adr check` no findings;
every grep line as the plan expects.
