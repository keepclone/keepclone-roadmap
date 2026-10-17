
- 2026-10-09 lead: the preparer held one question (keep uploads going when Android freezes the app: nothing more, resumable uploads, a platform job); lead's decision: measured first by run B of the device step, the follow-up filed from that number; no RFC. Row 6: ADR-0014 not edited, its words read as still true; the draft stays for the maintainer at the accept. Lead corrected the device step's interface (D048: wlan0, not eth0) and added F153 to depends_on (shared test file, lands first).

## Execution (agent2, branch `fix/B167-large-upload-cut-by-leaving-app` from main `7b99aff9`)

Under a lead: the lead's brief took over the status changes (no
`roady task start` / `review` run here), the commit, and the device
step's timing (the emulator is held by another task; round two).

### The plan's assumptions, checked at `7b99aff9`

F153, B166, B069 and B209 had landed since `58f8009c`. Line numbers
moved; every shape held.

- `cancel_transfer` called only from `shell_lifecycle` and
  `Session::closing`: held (`sync.rs:339`, `session.rs:550`).
- `InFlight::uploading` true exactly for a blob `PUT`: held. `http.rs`
  maps `Method::Put` to `Carries::Upload`, and the transfer's only PUT
  is the blob upload; the cap read, the storage read and downloads are
  GETs.
- `follow_the_calls` runs after every dispatch and arrival and aborts
  only tickets `calls_in_flight` does not name: held
  (`actor.rs:407, 427, 438-463`).
- The only tests leaving the app with a transfer out are the three in
  Analysis: held. `application_sync.rs` and `application_delete_race.rs`
  send departures only after `transfer()` has driven the pass to its end.
- F153 adds no departure test with an upload out: held (none in the
  test files at `7b99aff9`).
- Docs saying a departure cancels an upload: `attachments.md`
  (now :634-649, not :544-559) and `application-api.md` (now :1343-1347
  and :1431, not :1317 and :1400): held, at moved lines. No other doc
  under `core/doc`, `doc/` or `mobile/doc` says it;
  `mobile/doc/architecture/sync.md`'s `cancel()` is the shell's timer.
- ADR-0014 §7 ("starts no transfer and waits for none ... an upload
  the platform cuts off goes again at the next launch ... signing out
  stops a transfer") and ADR-0021 read true under the change; neither
  edited (row 6).

### What the plan did not say, and the default taken

- `after_step` takes the mark as a fourth argument rather than
  `transfer_arrived` rewriting the step: the engine's `TransferNext`
  has no "cancelled", so the end is decided where the next call would
  be parked. One line more in a function B178 may also touch.
- The rewritten kept-claim tests use a download as "a cancel that still
  cancels" for all three (the plan allowed a download or a sign-out).
  `leaving_cancels_the_transfer` became `leaving_cancels_a_download`,
  which is K4 for both events: an upload answered first, then the
  download out at the departure.
- K6's test asserts the departure kept the upload before the sign-out,
  so it is red at the base (the plan expected it green there); its
  sign-out half is what the mutation M3 pins.
- The Risks' "second departure" check is a test of its own
  (`a_second_departure_keeps_the_upload_the_first_kept`,
  `GoingAway` then `Background`).
- `attachments.md`'s new section is placed after the
  `keeps_every_attachment` paragraph, so that paragraph keeps the
  heading it sat under. The run B sentence the plan asks for there is
  written in round two, after the device step; nothing in the doc
  points at a measurement that has not run.
- 2026-10-09 lead: host work done at b7ca4469 (1687 passed, five mutations red); the device step waits for emulator-5554, held by B178. Executor noted a device joined over adb reverse bypasses wlan0 shaping: the run joins at http://10.0.2.2:<port> instead.

### Round two: the device step

- The first attach died to the low-memory killer as the photo picker
  opened (2 GB image, debug app at 371 MB RSS). Force-stopping Photos
  and Messages and `am kill-all` let the second attempt through.
- The shaping held at 40 KB/s on both tries. What cut the upload was not
  the freeze, which the plan expected, but Android 16's background
  network block (`dumpsys netpolicy`: `blocked=APP_BACKGROUND`). It came
  5-11 s after the app left the front, about 60 s before the freeze, and
  was the same with the launcher or Settings in front. Run A therefore
  fails on this image, and run B records the same. In both runs the
  bytes that went on after Home are what show the core kept the call.
- At the return the stalled call did not resume; the picture went whole.
  In run B the thawed process was then ended by the low-memory killer,
  so the restart there is the new process's own pass.
- The round-one commands named `attachment_blobs.created_at`, which a
  later migration dropped; the table was polled before and after the
  return instead. The freeze path is under `/sys/fs/cgroup/apps/`.
- The measurement went into `attachments.md` (`bb3f5756`) as a fact
  about the platform. It takes no side on which follow-up to file.
- 2026-10-09 lead, round 2: run A failed on Android 16 (network blocked 5-10 s after leaving the front, APP_BACKGROUND; frozen 68 s after; the upload went up whole at the return), run B recorded; tip bb3f5756 (a measured paragraph in attachments.md). Executor's signal, in its words: "on Android 16 a kept call gains only a few seconds, so the Goal ... is not met on this image ... which follow-up to file is yours." Filed as RFC011 (nothing more, resumable uploads, a platform upload job), which blocks B167; the branch stays at bb3f5756 and is not deleted; B167 goes back to backlog until RFC011 is answered, then is re-scoped or narrowed by task-update as the answer says.
- 2026-10-17 lead: RFC011 answered d (the core orders, the shell moves the bytes, by hand); the platform work is F155. B167 re-scoped by task-update to what bb3f5756 built: Goal without the slow-link outcome, device criterion asks for the measurement. Back to review.
- 2026-10-18 lead: rebased onto efe947c0, conflicts in application/transfer.rs (main's drawings argument to transfer_answer kept with the away mark; main's new transfer_lost passes its pass's away mark to after_step; module doc and cancel_transfer's doc carry both the removal cancel and the kept upload), tests/session.rs (imports: main's Value and B167's Method both kept), attachments.md (the cancel list names the removal and the kept-upload exception; main's "never gets it up" paragraph dropped as B167 did; the B179 removal section says "as a sign-out does", the leaving SC adds "its picture removed", and "starts with an upload" follows main's turn-taking), application-api.md (the cancelled row and the sentence under it name both the removal and the kept upload's answer) resolved, gates rerun (fmt and clippy clean; 1943 passed, 0 failed, 62 ignored; cairn arch and adr check no findings), tip f2670ae5.
- 2026-10-18 lead: rebased onto 8d3a6706 (one doc commit on editor.md, no overlap, clean); tip 106ba3cb (change b3c4a02f). Hashes in the result updated by the lead; the reviewer reruns every gate at this tip. Executor's signal, in its words: the device row's verdict cell still reads "Run A fails on this image", written against the old criterion — left for the reviewer to judge against the re-scoped criterion.
- 2026-10-18 lead, review round 1 (the first task-review of this task): exit back (1 finding, store text only: the result's device row, two verdict lines and the Follow-up section were written against the old criterion). Fixed by the lead in 50-result.md as the reviewer named them; the reviewer's Noticed line added. Gates and mutations M1-M5 rerun by the reviewer, all as the result says; every check could run. Tip 106ba3cb.
