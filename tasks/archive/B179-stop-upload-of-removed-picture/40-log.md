
- 2026-10-09 lead: prepared with no signal; lead added F153 to depends_on (shared blobs.rs, transfer.rs and both test files; F153 lands first as the plan assumes).

## Execution (2026-10-09, under a lead)

Worked in the slot `agent3`, branch `fix/B179-stop-upload-of-removed-picture`
cut from main `e5cdb09b` (F153, B166, B178 landed; B167 not). The lead
took over the status commands, `roady task review` and the store commit.

### Assumptions, checked at `e5cdb09b` before the first edit

| Assumption | Held? | What showed it |
| --- | --- | --- |
| `cancel_transfer` is called only from `shell_lifecycle` and `Session::closing` | yes | grep: `application/sync.rs:339`, `application/session.rs:552`. B167's branch (`b7ca4469`) adds `leave_transfer`, which calls it |
| every writing command that can queue a blob delete goes through `write_and_follow` | yes | `moves_the_account` lists `Edit`, `DeleteForever`, `EmptyDueTrash`, `KeepCopyContent` (and `Undo`/`Redo`, `RetryHeld`) |
| `queue_delete`'s callers are `write_note_removing_blob`, `queue_deletes_of_note`, `copy_onto_note`, each after finding no note naming the address | yes | `engine.rs:960`, `blobs.rs:668` (from `checked.rs:95` and `apply.rs:283`), `checked.rs:115` |
| `InFlight::uploading` is true exactly when the call out is a blob `PUT` | yes | `park_transfer` reads `Carries::Upload`, set only for `Method::Put` by `blob_request` (`http.rs:175`) |
| the fake server acts on a call only when it is polled | yes | the test file's module doc; K1's call is never polled and no `PUT` reaches the server |
| no Dart code reads `PassFinished` | yes | only doc comments in `core_sync.dart` and `sync_clock.dart` |

Not an assumption, but changed since the plan: B178 made the facade's
`transfer_start` and `transfer_answer` take `Drawings`. No function the
plan names moved.

### What the plan did not foresee

- **The line clears only after a transfer pass, also for a delete
  forever.** K2 and K3 first asserted `has_undelivered_work` false right
  after the record pass; it is true until the next transfer's free
  lets the pending row go (row 6, as planned). The tests now run that
  transfer before the assertion, which is AC4's own wording.
- **The record-step order cannot be told apart in the fake server.** A
  pulled delete is applied by a pull step, and the fake server's pull
  is always followed by another pull, so the step that cancels the
  transfer never ends the record pass there. Moving the cancel after
  the record pass's `PassFinished` stayed green; the order is kept in
  the code and the docs, and the write path's order is pinned (K1).
- **Two doc lines are B167's.** The cancel list in attachments.md ("A
  cancel — `Background`, ...") and the slot table's cancelled row in
  application-api.md are both rewritten by B167. Editing them here would
  conflict on the rebase, so the removal is named in its own subsection
  and in the `PassFinished` entry instead; those two lines are left for
  the rebase onto B167 (result, Follow-up).
- An extra test beyond K1-K7: a stopped upload of a note whose delete
  the server refuses goes up on the transfer after the return (the
  plan's "kept" claim and Risk 1, which B206's tests did not cover with
  an upload out).
- **An engine test pinned the old queue.** The first full run failed
  `keepclone-sync` `a_picture_named_again_before_the_free_is_kept_and_still_uploaded`
  (uploaded 0, expected 1): a picture removed, then named by another
  note by a direct write, while its delete is still owed. The skip
  (row 4) holds it back; the owed delete goes all the same, so the
  upload it pinned was deleted right after. Taken as a default, veto
  row 11; the test now pins "kept, and not sent while the delete is
  owed". The hazard under it (a delete still sent for an address a
  note names again) is pre-existing and was not checked for a product
  path; it is under Follow-up.
- A trial replay onto B167 (its branch replayed onto main on a
  throwaway branch, then both commits): the fix replays cleanly, the
  doc commit conflicts on the two lines as expected, and the facade's
  suite is green on the result. B167 itself conflicts with B178 in
  `application/transfer.rs`; that is the lead's rebase, not this task's.
- 2026-10-09 lead: host hand-back at 677a75df (1700 passed, seven mutations red, one order unobservable in the fake). Executor's possible finding, in its words: "a delete this device owes is sent even when a note names the address again before it goes ... That would delete a picture a note still shows." Row 11 made a named-again picture unsent while its delete is owed. Lead: a picture a note shows must not be lost; the executor checks the reachable path (remove a picture, re-attach the same photo while the delete is still owed, offline too) with a test before the device step; row 5 is waived for that case if the fix is small.

## Review round 2 (lead's round 2, 2026-10-09)

### Part 1: the same photo attached again

- The premise does not hold: the address hashes the sealed bytes, and
  each seal draws a fresh content key (`blob_envelope.rs`), so the
  same file attached again lands at a new address that owes no delete.
- Test `a_photo_attached_again_before_its_removal_is_sent_reaches_the_account`
  (commit `b930631f`): passed at the tip, and passed at the base
  `e5cdb09b` (the tip's test file checked out on a throwaway branch,
  run by name, branch deleted). No fix made; row 11 kept. The
  remaining way a note names an owed address again is a write carrying
  an existing entry, still unchecked (result, Follow-up).
- Core gate at `b930631f`: fmt and clippy clean, 1701 passed, 0
  failed, 57 ignored.

### Part 2: the device step

- One attempt; the `tbf` on wlan0 slowed the upload at once (~2 KB/s).
  The core in the APK is `677a75df`'s, the same as at `b930631f`, so
  no rebuild.
- Both claims held: the account holds a marker and no bytes, and the
  sync screen read "Everything is synced" on the first look, 14 s
  after the delete.
- **The plan's pass line on the counter failed.** tc Sent kept rising
  for about 70 s after the delete, about 133 KB, the whole picture.
  `ss` showed the upload's socket in `FIN-WAIT-1` with 26 KB not yet
  sent: the app had closed it and the kernel was draining what it had
  buffered. Not fixable inside the Boundaries (binding and HTTP
  adapter); reported as a finding with a proposed title. Said in
  `attachments.md` (`fce4772e`) so the next reader does not take the
  cancel for a saving of data.
- The screen recording was pulled before `screenrecord` finished the
  file, and the device copy then removed: the video has no index and
  was dropped. Screenshots and the counter samples are the record.
- `artifacts-b930631f/` is not ignored by the store's `.gitignore`;
  left for the lead's store commit to decide.
- 2026-10-09 lead, round 2: part 1 held at base and tip (a re-attached photo seals with a fresh key, so a new address; test added); row 11 stays. Device: both claims met (no bytes stored, "Everything is synced" 14 s after the delete); the plan's line "sent bytes stop rising within seconds" failed because the kernel's send buffer (about 133 KB) still drained after the app closed the socket; for a picture larger than that buffer the stop holds. Lead: the criterion is met in substance; the buffered bytes are filed as a follow-up (adapter, outside the Boundaries). Tip fce4772e. Review round 1 at fce4772e in agent3.
- 2026-10-09 lead, round 1: exit back at fce4772e, 1 finding (attachments.md:729-730 said the whole picture left after the delete; the samples show the rest of the body did, one run, one size); probes ran (11 mutations, all red but the unobservable order), 1701 passed, wasm clean. Reviewer's signal, in its words: the send buffer "grows as it runs ... many real photos may still go out whole ... Fixing it now or leaving it to the follow-up you filed is a product call." Lead: B217 carries it with that sentence; no RFC. Lead amended the doc commit: tip bc356ad6. Same reviewer re-checks at bc356ad6.
- 2026-10-09 lead, round 2: exit accept at bc356ad6, 0 findings, 1701 passed. Lead rebased onto fd8b7c14 (clean): cdb665c2, 9bc543c9, c76a4afa, 68bc4230; the reviewer runs the gate again at 68bc4230. Accept at 68bc4230; the maintainer reads veto rows 11-12, the Follow-up (B217) and the Device check at the accept. For B167's rebase: 9bc543c9's two doc lines conflict with B167 on purpose; the resolution is in this result.
- 2026-10-09 lead: gate at 68bc4230 after the rebase: 1707 passed, wasm clean. Accept at 68bc4230.
