# Log: F085

## Baseline (branch cut from `main` at `bd8b13f`)

```yaml
build_runner: wrote 292 outputs (this worktree had none current)
flutter_analyze: No issues found
flutter_test: 2324 passed
cairn_arch_check: no findings
cairn_adr_check: no findings
grep_the_hold: 72 hits
outbox_blob_hold_test: present
grep_no_longer_on_the_account: 3 hits (attachment_tile.dart, attachment_viewer.dart x2)
grep_BlobUnavailable_BlobNeverStored: 18 hits
grep_AttachmentTransfers: none
grep_addressesNamedAmong: none
```

Every "is gone" line is full and every "exists" line is empty, which is
what each has to be before the change. No line contradicts its own
expectation.

## The launch drop (escalated, maintainer 2026-09-14)

- The plan put the drop in `main.dart` before `runApp` and routed "named"
  through the record gateway. Both could not hold: the gateway is built in
  `App.initState` and the notes handler registers in `NotesModule`, which
  the app slice reaches only through its module. Asked rather than chosen.
- The maintainer's answer: `App.initState`, the pending set read before
  `SyncModule` is built (no `BlobService` exists, so nothing can seal).
- And a hole in "named" the plan did not see. On the fork path the pull
  applies the account's version over the note before the gate finds the
  fork, so a picture only the queued edit named is pending and named by no
  note row; if resolving the fork fails, the branch stays held as
  `conflict` across restarts, and a drop in that gap deletes the only copy
  the conflict copy later names. "Named" for the drop is therefore a note
  row or a queued outbox row's payload, the payload half keeping the
  handler hook `blobsIn`; the check and the row deletes are one
  transaction, the bytes go after it; a test proves such a branch's
  picture survives a launch. The upload pass may keep skipping it.
- `10-description.md` (the `blobsIn` bullet, `unnamed_blobs`, two
  acceptance criteria) and `30-plan.md` (strategy, files, checklist, the
  gate's first grep no longer naming `blobsIn`, tests, risks) are
  corrected to say so.

## Execution

- **The exit path could not stay literally untouched.** The plan has
  `syncNow` start both passes and `deliverOnTheWayOut` start none, and
  `deliverOnTheWayOut` called `SyncScheduler.syncNow`. The scheduler now has
  `flushNow` (the old `syncNow`, flush only) for the exit path, and `syncNow`
  starts the pass, then calls it. Both stated behaviours hold.
- **The upload pass names by note rows only**, and the launch drop by note
  rows or queued payloads, as the maintainer allowed ("the upload pass may
  keep skipping such a picture"). Uploading a branch-only picture that a
  retry later discards would leave bytes on the account that nothing names.
  The trap in `attachments.md` records the difference.
- **`requireComposed` moved above `SyncModule`** in `app.dart`. The drop is
  the first thing that asks every kind a question, and `SyncModule`
  registers no kind.
- **Dead end: a drift watch held for the module's lifetime.** The first
  `SyncModule.pendingUploads` subscribed in the constructor. Every
  `testWithHarness` test then hung in teardown: `database.close()` waits for
  the stream's cleanup timer, and the harness disposes the sync module after
  the zero-duration pump that fires it. Two banner tests tear down in the
  same order. Rather than reorder three teardowns, the value now follows the
  query only while something listens (first listener to last), so it ends
  with the tiles that drew it. That is recorded under "The mark while a
  picture is not on the server" in `attachment-grid.md`.
- **Dead end: `tester.runAsync` around drift writes in `app_test`** hung for
  the test's 30 s timeout. The other app tests await the database directly
  in the fake zone, and so does this one now.
- **An unknown epoch draws the glyph, not the grey box.**
  `BlobEnvelope.open` throws `BlobEnvelopeException` for an epoch the
  keyring lacks, and only a wrong key for a known epoch is a
  `DecryptionFailure`. The boundary keeps framing errors on the glyph side
  and this task changes neither, so it is a follow-up in `50-result.md`.
- The viewer's mark sits in the page's bottom-right corner (inset 16, inside
  `SafeArea`), because a contained picture's painted rect is not known
  without measuring it. It is the same `UploadBadge` widget the tiles use.
- The shared `:8080` stack had been up three days, older than `main`'s last
  backend commit. `test_live/` ran against a stack of this branch on
  `:8093` (project `keepclone-agent1-f085`), taken down afterwards.

## Review round (maintainer, 2026-09-14)

- **The launch drop's guarantee held by timing, not by the code.** `run()`
  was only *started* before `SyncModule` was built; its pending read comes
  after the first await inside the transaction, by which time the module had
  already assembled a `BlobService`. The first seal came later only because
  the first tick is five seconds away and the picker needs a person. A flush
  at launch could have let a fork's `prepareFork` seal a copy's picture that
  the drop deleted before the copy named it. `SyncModule` now takes the
  drop's future (`unnamedBlobsDropped`, required at every construction site)
  and follows the session only once it completes, so no stack and no
  `BlobService` exist until the drop is done. A disposal before then
  assembles nothing afterwards. Module tests prove both, and both fail when
  the module ignores the future.
- **An epoch this keyring does not hold yet is a missing key.**
  `BlobEnvelope.open` threw `BlobEnvelopeException` for it, against its own
  KDoc, which reserves that type for bytes no key would open. It now throws
  `DecryptionFailure`: the tile keeps the grey box, and a pass fetching such
  a picture stops asking and announces nothing. Tests on the envelope, the
  tile and the wanted set fail without it. The result's follow-up about it
  is gone.
- **`frontend/doc/slices/notes/notes.md` still said detaching leaves the
  bytes alone**, untrue since F084. It now says taking a picture off deletes
  it, and that which blobs go is this slice's decision.
