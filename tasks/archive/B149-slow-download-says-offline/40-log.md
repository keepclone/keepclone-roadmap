- 2026-10-09 lead: readied after reading the veto table, Boundaries and Definition of done. V1 to V7 are the lead's defaults, not reviewed; V4 (until F153 lands, stalled pictures read "Everything is synced" with the not-on-device line under it) and V6 (ADR-0032's built_note loses its B149 sentence) are named for the maintainer at the accept. Needs the emulator (the lead's lock, a shaped link) and a cargo target; no phone. Lands after B099. The preparer's finding (an upload cut off by its time limit also says Offline) is filed, see the next line.
- 2026-10-09 lead: the preparer's finding is filed as B211 (no milestone; v2.1 beside B149 and F153 proposed, the maintainer's call).

## Execution, 2026-10-09

Branch `fix/B149-slow-download-says-offline`, cut detached from main's
`5c730846` (B099's merge), as the lead's brief says.

Lead's decisions, logged as the lead's: V1 to V7 stand as written
(a stalled download no longer ends the pass; no new outcome, field or
message; a stalled upload stays `Unreachable`; the interim headline
until F153; the drawing keeps its `Offline` refusal; only ADR-0032's
`built_note` and its README row change; the core tests go in
`application_transfer.rs`). The lead also took over `roady task
ready`/`start`/`review` and the commits (permission passed for the
task branch).

### Assumptions, checked against 5c730846

```yaml
BodyLost on a GET read only in downloaded(): held (transfer.rs:802),
  shared by download_step and download_answer
Downloaded matched outside keepclone-sync only in account/attachments.rs:
  held (opened :283-298; the put-off in attachment_bytes_start :230-231)
a drawing's download records no ending in SyncState: held
  (calls.rs:326-334 replies and raises only deletion_learnt)
record_transfer(Completed, false) is neither failed nor offline: held
  (application/sync.rs:129-140, status.rs:368-374)
both test crates' fakes offer stall_body_of, on_each_stall,
  unstall_blobs; neither loses a PUT's or a blob DELETE's body: held
  (one fake, fake_server.rs, shared by #[path]; its other AfterHeaders is
  a record delete's)
B144's stall tests: moved by B099 to attachments.rs:1073-1234 and
  application_transfer.rs:614-658; only
  a_download_whose_body_stalls_is_put_off_and_the_next_pass_starts_on_another
  asserted the stall's Unreachable ending: held
F153: now ready, not backlog; nothing in this task depends on that
```

### Shape

The plan left the mechanism open. Taken: a private `Fetched { Answered(Downloaded), Stalled }`
that `downloaded()` returns. `download_step` steps past `Stalled` to
the budget check; `download_answer` (the drawing) maps it to
`Downloaded::Ended(Unreachable)` through `stall_answer()`, the same
value `download_start`'s put-off returns. Why not a public
`Downloaded::Stalled`: it would make `account/attachments.rs` match a
variant only to map it back, and give the drawing's put-off and its
fresh stall two answers. The public type and `account/attachments.rs`
are untouched.

B144's one test that asserted the old ending is split in two: the pass
goes on to the next download (S2a), and a stall that spends the budget
ends `Completed` with the next pass starting on another (S2b). S2a
alone passes without the put-off (it needs no second pass), so S2b
carries B144's put-off claim.

### Mutations (outputs B149-m1..m4.txt in the scratchpad)

```yaml
m1 a stall ends the pass Unreachable again (download_step):
  red S1, S2a, S2b, C1, C2, C3
m2 no put-off (put_off_stalled not called):
  red S1, S2b, C4 and B144's put-off tests (7 in attachments.rs, 1 in
  application_transfer.rs)
m3 a drawing told NotYetStored on a stall: red C4 only
m4 is_offline reads the transfer's slot alone: red C2
```

Only C4 is green on the base: it pins what does not change. C2 is red
there, at its outcome assertion (`application_transfer.rs` line 819:
the transfer ends `Unreachable`); its `is_offline` claim alone would
hold on the base (corrected in review round 1).

### Boundary file left stale (for the lead)

`http.rs:82-85`, the doc of `BlobExchange::BodyLost`, says "The pass
ends as unreachable; for a download it also says the failure is about
that address". For a transfer pass's download that is no longer true.
`http.rs` is a Boundary ("does not change"), so the comment was left
as it is and is reported as a signal, not fixed.

Lead's decision, after the report: the comment-only edit is allowed.
`1b5101f1` rewrites it to say an upload or a delete ends its pass
unreachable and a download puts the address off while the transfer
goes on. No code in `http.rs` changed. fmt, clippy and `cairn arch
check` clean again (B149-fmt2.txt, B149-clippy2.txt, B149-arch2.txt;
load 5.5).

### Device check: what it took

- Own stack `keepclone-b149` (`BACKEND_PORT=8149`, `WEB_PORT=9149`);
  the app joined at `http://10.0.2.2:8149`, so its traffic crosses the
  emulator's network and can be shaped. `down -v` at the end.
- Seeding: a throwaway `#[ignore]` test in `keepclone-core/tests/`
  (never committed, deleted after) joined the account the app had made,
  using the kit read off the kit dialog, and sent up 19 noise PNGs of
  389 KB over two notes. The pictures came from a script in the
  scratchpad.
- **The shaping in B169's result did not shape the app here.** With
  Wi-Fi on, the app's traffic to `10.0.2.2` goes over `wlan0`
  (`ip route get 10.0.2.2` -> `dev wlan0`); a policer on `eth0`
  counted 0 packets, the one on `wlan0` dropped. Shaping was an
  ingress policer on both, matching `src 10.0.2.2`, under `adb root`.
- `adb root` dropped the `adb reverse` list; it was put back after
  `adb unroot`.
- `uiautomator dump` hung once for a minute while tiles were loading;
  the reading loop just waited.
- A probe (uncommitted, removed before the last build) in
  `sync_running.dart` logged each `PassFinished` with the transfer's
  `downloaded` and `outcome`. The first version printed the transfer as
  "Instance of 'Transfer'", so run 1's endings are unknown.
- Control: the plan's "debug build of main" was approximated by the
  branch with mutation m1 put back (a stall ends the pass
  `Unreachable`), built, installed and the branch's code restored
  before anything was committed after it. A `git checkout` of the base
  file was refused by the harness.

Runs (load is the host's 1-minute average, per reading):

```yaml
run1, branch, 160 kbit/s, first probe: 'Everything is synced' in all
  21 readings over 6 min (load 1.5-16.2); transfers ended every ~31 s;
  3 tiles filled. Not discriminating: no transfer download stalled
control, 160 kbit/s: every transfer downloaded one picture in ~33 s
  and ended Completed; stopped after 2.5 min. A 389 KB picture finishes
  inside the 2-minute bound at this rate, so B169's figure does not
  stall a transfer on this build
control24, m1 core, 24 kbit/s: 4 transfers, each down=0 Unreachable,
  2 min apart (stalls); 21 of 22 readings 'Offline. Your changes are
  saved on this device.' from 21 s on; all 77 record passes Completed
  (load 1.6-21.5)
branch24, tip core, 24 kbit/s: first transfer Unreachable 8 s after the
  seed (as in control24: too short for a stall, so a call that got no
  headers within its 10 s bound on the saturated link; inferred, not
  traced); then 4 transfers down=0 Completed, 2 min apart (stalls);
  'Offline' for the 6 readings before the first Completed transfer,
  'Everything is synced' for all 28 readings after it, over 8 min;
  all 103 record passes Completed (load 0.7-17.5). The sync screen
  read "Everything is synced / Last synced just now / Nothing is
  waiting to go out. / 19 pictures are not on this device yet."
```

The Risk did not materialise: no record pass timed out at either rate.
- 2026-10-09 lead: the executor's two toolbox findings are filed as D048 (no milestone; v2.1 before F153, B164 and B166 proposed, the maintainer's call).

## Review, 2026-10-09

Reviewer at `1b5101f1` (detached, own worktree), base `5c730846`.
Outputs in the lead's scratchpad, prefixed `B149-review-`.

```yaml
gates: fmt clean; clippy clean; cargo test --no-fail-fast 1621 passed,
  0 failed, 57 ignored; cairn adr check and arch check no findings; the
  three awk lines no output; stall tests 20 runs, 20/20 green (10 sync,
  4 core per run)
merge with main (0166a47b): a trial merge, aborted, has no conflict; a
  stalled picture counts in B172's not-on-device rule (no bytes, not
  answered deleted)
base: the base transfer.rs under the new tests reddens S1, S2a, S2b,
  C1, C2, C3; C4 is green. C2 is red on the base at its outcome
  assertion (application_transfer.rs:819), not green as the result says
mutations, run here:
  m1 stall ends the transfer Unreachable: S1, S2a, S2b, C1, C2, C3 (the
    same six as the base, so m1 behaves as the base)
  m2 no put_off_stalled: S1, S2b, six of B144's sync tests, C4 and
    a_transfer_after_anything_but_a_tap_asks_for_no_picture_waited_on
  m3 a drawing told NotYetStored on a fresh stall: C4 only
  m4 is_offline reads the transfer slot only: C2 only (that binary)
boundaries: ports.rs, native.rs, status.rs untouched; http.rs comment
  only; no hunk at put_off_stalled, stall_put_off, the two stall
  constants, end_picture_waits, record_upload, blob_delete_answered,
  TRANSFER_BUDGET_MILLIS, the queue; the ADR keeps its decision text
device: not rerun. The executor's control (branch plus m1) stands in
  for the base: same code path, same tests red. Its probe log shows
  the first Unreachable transfer about 9.8 s after the record pass
  that pulled the notes in both runs: a GET with no headers inside
  the 10 s bound, a route ending by the rules. On the branch no stall
  can end a transfer Unreachable, so it is not a misread stall
residual: branch24 read "Offline" for about 2 minutes after the join
  while every record pass completed: that route ending stands in the
  transfer slot until the next transfer ends, and that one is held
  120 s by a stall. Outside B149's boundaries; named for the lead
nits: sync.md:309-311 "nothing reads offline" while a drawing is
  refused Offline; sync.md:1338-1341 counts a delete's lost body as
  ending a transfer (it ends the record pass); http.rs:84-85 names the
  transfer only, not the drawing
exit: signal; accept recommended once the residual is placed
```
- 2026-10-09 lead: review round 1, exit signal with 4 low findings (a wrong evidence claim: C2 is red on the base, only C4 green; three doc nits in sync.md and http.rs), no defect; the reviewer did not rerun the device check and read the executor's run instead. The signal, in the reviewer's words: "the screen still read Offline for about 2 minutes after the join, while every record pass completed ... outside B149's Boundaries": the lead files it as a task (B211's symptom), no RFC: no rule is broken and the task's work stands either way.

## Review round 1

```yaml
finding 1, C2 green on the base: wrong. Corrected above and in
  50-result.md: C2 is red on the base at application_transfer.rs:819;
  only C4 is green there
finding 2, sync.md "nothing reads offline": now "the status does not
  read offline", and a drawing of that picture is still refused
  Offline, inside the put-off too
finding 3, sync.md had a delete's lost body ending a transfer: now an
  upload's ends the transfer and a blob delete's ends the record pass
finding 4, http.rs BodyLost comment: now names both readers of a
  download: a transfer goes on, a drawing is answered unreachable
commit: 6b27dc08 (docs and comments only); fmt, clippy, cairn adr check,
  cairn arch check clean (B149-fmt3.txt, B149-clippy3.txt,
  B149-adr3.txt, B149-arch3.txt; load 0.8). No test run: nothing
  compiled changed
```
- 2026-10-09 lead: the reviewer's signal is filed as B214 (no milestone; v2.1 beside B211 proposed, the maintainer's call).

## Review round 2, 2026-10-09

```yaml
tip: 6b27dc08; git diff 1b5101f1..6b27dc08 touches sync.md and http.rs's
  BodyLost doc comment only
findings 1-4: closed. 50-result.md:61-64 and this log :70-73 say C2 red
  on the base at :819, only C4 green, as round 1 ran it. sync.md:311-313
  (status not offline; a drawing refused Offline, in the put-off too:
  download_start's stall_answer, C4), sync.md:1341-1343 (upload ends the
  transfer, blob delete the record pass: record_upload,
  blob_delete_answered) and http.rs:84-86 (transfer goes on, drawing
  answered unreachable: download_step, download_answer) match the code
gates: fmt clean; clippy clean; cairn adr check and arch check no
  findings (B149-review-r2-*.txt); no test run, nothing compiled changed
exit: accept
```
- 2026-10-09 lead: review round 2, exit accept, 0 findings. Rebased onto 47b4f5ec (B172, T074, T075; shared doc files, different passages); core gate re-run by the lead, see below. The emulator check stands on the pre-rebase build: no file B149 edits changed in the rebase.
- 2026-10-09 lead: rebased tip 378ec21f; fmt clean, clippy clean, cargo test --no-fail-fast 1628 passed, 0 failed, 57 ignored, adr and arch checks clean (agent2 target, run by the lead).
