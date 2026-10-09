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

C2 and C4 are green on the base, as the plan expects: they pin what
does not change.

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
