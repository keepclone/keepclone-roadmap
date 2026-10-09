# B149 result

Branch `fix/B149-slow-download-says-offline`, cut detached from main's
`5c730846`, tip `378ec21fab7a5b33c98f6b90b8c2538caefb0dac`.

Taken over by the lead: `roady task ready`, `roady task start`, the
commits (permission passed for the task branch; made here), and
`roady task review` (not run here).

## Commit

Committed on the branch:

```text
378ec21fab7a5b33c98f6b90b8c2538caefb0dac doc(sync): say where a stalled or lost blob body still reads offline   (B149; review round 1)
96b81a01 doc(sync): say what a lost blob body does to each kind of call   (B149; the lead allowed this comment edit in http.rs)
73cb2c37 doc(sync): say a stalled picture download is the picture's, not offline   (B149)
9cb7f1b8 fix(sync): stop a stalled picture download saying the device is offline   (Closes B149)
```

## Summary

- `transfer.rs`: `downloaded()` now answers a private
  `Fetched { Answered(Downloaded), Stalled }`. A body lost after the
  headers still puts the address off (B144's put-off, unchanged).
  `download_step` steps past `Stalled` to the budget check and the next
  download, so the pass ends `Completed`. `download_answer` (a
  drawing) maps `Stalled` to `Downloaded::Ended(Unreachable)` through
  `stall_answer()`, the same value the put-off answers with. The public
  `Downloaded` and `account/attachments.rs` are unchanged.
- No application code changed: `record_transfer(Completed, false)`
  already reads neither failed nor offline, and the record pass's slot
  is its own.
- Docs: `attachments.md`, `sync.md`, `application-api.md` say a stalled
  download is the picture's; ADR-0032's `built_note` and its README row
  drop "a stall still reads as offline (B149)".

Where to look first: `download_step` and `downloaded` in
`keepclone-sync/src/transfer.rs`; the new section at the end of
`keepclone-core/tests/application_transfer.rs`.

## Acceptance Criteria

1. **A stalled download ends the pass `Completed`, owed and put off;
   neither offline nor failed; `Healthy`.**
   S1 `a_transfer_whose_only_download_stalls_ends_completed_and_still_owes_it`
   (sync): `Completed`, nothing downloaded, the picture not held, not
   asked for inside the put-off. C1
   `a_transfer_whose_download_stalls_reads_neither_offline_nor_failed`
   (core): outcome `Completed`, `is_offline` false,
   `last_attempt_failed` false, health `Healthy`. Both red on the base
   (`left: Unreachable, right: Completed`, B149-base-red.txt) and under
   m1. S2a `a_download_whose_body_stalls_is_put_off_and_the_pass_goes_on_to_the_next`
   and S2b `a_stall_that_spends_the_budget_ends_the_pass_and_the_next_starts_on_another`
   replace B144's one test that asserted `Unreachable`; S2b carries its
   put-off claim (red under m2).
2. **After an unreachable record pass the stall leaves the status
   offline.** C2
   `a_stalled_transfer_after_an_unreachable_record_pass_leaves_it_offline`:
   the GET went out, the transfer ended `Completed`, `is_offline` true.
   Red on the base, at its outcome assertion (`application_transfer.rs`
   line 819: `Unreachable`, not `Completed`); its `is_offline` claim
   alone would hold there. Red under m4 (`is_offline` reading the
   transfer's slot alone) and m1. C3
   `a_stalled_transfer_clears_the_offline_an_unreachable_transfer_left`:
   the transfer's own offline clears; red on the base and under m1.
3. **A drawing's answer, and a `PUT`'s or `DELETE`'s lost body, are
   unchanged.** C4
   `a_drawing_of_a_stalled_picture_is_refused_offline_and_asks_once`:
   `Refused { Offline }` with one request, then the same with none
   inside the put-off; the status not offline. Green on the base; red
   under m2 and m3. B144's sync-level
   `a_drawing_asking_for_a_stalled_picture_within_its_put_off_asks_nothing`
   still asserts `Ended(Unreachable)`. `record_upload` and
   `blob_delete_answered` are untouched (`git diff 5c730846..73cb2c37`
   shows no hunk in either).
4. **Docs.** `sync.md` ("How a status is classified": the one
   exception; the bounds trap's "An expired bound" paragraph),
   `attachments.md` (the download paragraph; the stall trap's first
   paragraph), `application-api.md` (a row in "transfer ends" and a
   sentence after the table); ADR-0032 `built_note` and README row.
   `cairn adr check`: no findings.
5. **On the emulator, no "Offline" while the record pass reaches the
   server.** See "Device check": at 24 kbit/s, with every transfer
   download stalling, the control read "Offline" throughout and the
   branch read "Everything is synced" from its first `Completed`
   transfer on; every record pass completed in both.
6. **Gates clean; no message, binding or migration change.** Gates
   below. The diff touches `keepclone-sync/src/transfer.rs`, one doc
   comment in `keepclone-core/src/application/sync.rs`, two test files
   and docs; nothing under `core/bindings`, `mobile/`, `backend/`, no
   `messages.rs`, no migration.

## Changes

```yaml
core/crates/keepclone-sync/src/transfer.rs: Fetched, stall_answer();
  download_step goes on after a stall; download_answer maps it to the
  drawing's unreachable; doc comments on Downloaded::Ended,
  download_answer, download_step and the BodyLost arm
core/crates/keepclone-sync/src/http.rs: BlobExchange::BodyLost's doc
  comment only (the lead allowed it)
core/crates/keepclone-core/src/application/sync.rs: record_transfer's
  doc names a stalled download among what does not fail a transfer
core/crates/keepclone-sync/tests/attachments.rs: S1; B144's Unreachable
  test split into S2a and S2b; helper a_phone_owing_one_download
core/crates/keepclone-core/tests/application_transfer.rs: C1-C4 and
  their helper; a comment that named the stall as ending the pass
core/doc/architecture/attachments.md, sync.md, application-api.md
doc/adr/0032-what-the-app-says-about-sync.md: built_note only
doc/adr/README.md: ADR-0032's row only
```

## Tests

All with `CARGO_TARGET_DIR={keepclone}/agent2/core/target`,
sources touched before each build; outputs in the lead's scratchpad,
prefixed `B149-`.

```yaml
cargo fmt --check: clean (B149-fmt.txt)
cargo clippy --all-targets -- -D warnings: clean (B149-clippy.txt;
  load 1.46 before)
cargo test --no-fail-fast: 1621 passed, 0 failed, 57 ignored
  (B149-test.txt; load 11.2 after, from other sessions); main 1615/57,
  plus S1, S2a, S2b (B144's test replaced) and C1-C4
cairn adr check: no findings (B149-adr.txt)
cairn arch check: no findings (B149-arch.txt)
model gate, the three awk lines: no output (B149-awk1..3.txt)
twenty runs of the stall tests (random ids): 20/20 green
  (B149-repeat20.txt)
mutations m1-m4: as in 40-log.md (B149-m1..m4.txt)
```

Not run, as the plan says: the mobile gates and the binding's
regeneration (no file under `mobile/` or `core/bindings/` changes in
the commits); the wasm build.

## Device check

```yaml
date:     2026-10-09
device:   emulator-5554, x86_64 core from cargo ndk (NDK 28.2 passed on
          the line), fvm flutter build apk --debug --target-platform
          android-x64
stack:    keepclone-b149 on :8149, the app joined at
          http://10.0.2.2:8149; taken down with -v afterwards
pictures: 19 noise PNGs of 389 KB in two notes, sent up from the host
          after the app had joined; the app owed all 19
shaping:  ingress policer from 10.0.2.2 on wlan0 and eth0 under adb
          root. With Wi-Fi on, the app's traffic is on wlan0; eth0 saw
          none
probe:    uncommitted debugPrint of each PassFinished in
          sync_running.dart, removed before the final install
control:  the branch with mutation m1 put back (a stall ends the pass
          Unreachable), standing in for main
```

| run | link | transfers after the seed | headline readings | record passes |
| --- | --- | --- | --- | --- |
| run1, branch | 160 kbit/s | ended every ~31 s; outcome not logged | 21/21 "Everything is synced" over 6 min | not logged |
| control | 160 kbit/s | each downloaded 1 picture in ~33 s, `Completed` | "Everything is synced" | all `Completed` |
| control24 (m1) | 24 kbit/s | 4 x down=0 `Unreachable`, 2 min apart (stalls) | 21/22 "Offline. Your changes are saved on this device." from 21 s on | 77/77 `Completed` |
| branch24 (tip) | 24 kbit/s | 1 x `Unreachable` 8 s after the seed, then 4 x down=0 `Completed`, 2 min apart (stalls) | 6 x "Offline" until the first `Completed` transfer, then 28/28 "Everything is synced" over 8 min | 103/103 `Completed` |

Host load (1-minute average) ranged 0.7-21.5 across the runs because of
other sessions' builds; no reading failed for it.

What it shows:

- **At 160 kbit/s no transfer download stalled** on this build: a
  389 KB picture finishes inside the 2-minute bound. B169's figure
  therefore does not reproduce the false headline here, and run1 says
  nothing either way.
- **At 24 kbit/s every transfer download stalls.** The control turns
  each stall into "Offline" while every record pass completes, which is
  the bug. The branch reads "Everything is synced" with "19 pictures
  are not on this device yet." under it: the interim headline the
  lead's V4 accepts until F153.
- **The one `Unreachable` transfer in each 24 kbit/s run** ended 8 s
  after the notes arrived, too soon for a stall (2-minute bound); most
  likely a call whose headers did not come within 10 s on the
  saturated link, which is the route and reads offline by the rules.
  Inferred from the timing, not traced.

The emulator holds, at the end: a debug build of the tip `73cb2c37`
(x86_64 core, no probe; APK sha256
`8aa222f2f00d3c98fd49bc2693f4c4ec02948d8d19e5b8ce0d812965c1705ff9`),
joined at `http://10.0.2.2:8149` to the account branch24 made (two
untitled notes, 19 pictures). That stack is gone, so the app shows
offline. `adb reverse tcp:8080 tcp:8080` in place, `adb unroot` done,
Wi-Fi and mobile data on (never switched), no tc filter left.

## Documentation

As under criterion 4, and `http.rs`'s doc of `BlobExchange::BodyLost`
(comment only, allowed by the lead in a Boundary file; fmt, clippy and
`cairn arch check` clean after it). Review round 1 (`378ec21fab7a5b33c98f6b90b8c2538caefb0dac`):
`sync.md` says a drawing of a stalled picture is still refused
`Offline`, and that a blob delete's lost body ends the record pass,
not a transfer; `BodyLost`'s comment names the drawing's answer too.
Left alone: `doc/toolbox.md` (see Follow-up).

## Follow-up

- **`doc/toolbox.md` "Driving the emulator by hand" says a slow link
  needs `tc` on `eth0`.** With Wi-Fi on, the app's traffic to
  `10.0.2.2` goes over `wlan0`, so shaping `eth0` alone does nothing.
- **B169's 160 kbit/s reproduction no longer stalls a transfer on this
  build** (a picture lands in ~33 s), so it cannot show this bug; a
  slower link (24 kbit/s with 389 KB pictures) does.
