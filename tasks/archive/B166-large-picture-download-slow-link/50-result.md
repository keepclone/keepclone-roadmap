# B166 result

## Commit

On `fix/B166-large-picture-download-slow-link`, from main `e5d8095f`,
committed under the lead's permission:

```text
e0130df0 fix(sync): let a large picture download on a slow link
         (amended by the lead after review round 2: two lines rewrapped)

A picture download had 2 minutes for its whole body, so a 10 MiB
picture under about 85 kB/s, or a 50 MiB one at a raised cap under
about 440 kB/s, was cut off every try and never arrived.

A download's body now ends only when no byte has come for 30 s, at
any size. A stall can then cost minutes, so its put-off is at least
twice what it cost, never less than the doubling wait before.

Closes B166
```

Steps the lead's brief took over: the start (the task was already
in-progress), the commit, and `roady task review` (not run here; the
lead sets the status).

## Summary

- **The bound.** A blob `GET`'s body has no whole bound any more. The
  native adapter reads it piece by piece (`reqwest`'s
  `Response::chunk`), each read within `RequestBounds::no_progress`
  (30 s) of the one before. A body that stops is `AfterHeaders` one
  window after its last byte, as an expired body was before, so
  `http.rs` still reads it as `BodyLost` and B149's reading of a stall
  stands. Every other body keeps `bytes()` under `body` (20 s).
  `RequestBounds::body_for` now returns `BodyBound::{Whole, EachRead}`.
- **The put-off.** `put_off_stalled` takes the call's `sent_at` and
  waits the larger of the doubling wait (4 min, doubling, up to the
  hour; unchanged) and twice what the stall cost. Twice the cost may
  pass the hour.
- Where to look first: `http/native.rs` `read_while_moving`;
  `transfer.rs` `put_off_stalled`.

## Acceptance Criteria

```yaml
AC1 steady download slower than the fixed bound completes:
  test: request_bounds.rs
    a_download_slower_than_the_fixed_bound_that_keeps_moving_completes
    (30 pieces of 1 KiB, one every 50 ms, under a 500 ms scaled picture
    bound and a 300 ms window: 1.5 s in all)
  red at the base: yes, Err(AfterHeaders) at e5d8095f (new test, old code)
  green: yes
AC2 a body that stops ends BodyLost within the window; others unchanged:
  tests:
    a_download_that_stops_ends_one_window_after_its_last_byte
      (1 s of body, then silence: took >= 1 s + window, < 1 s + 3 windows)
    a_download_whose_body_never_starts_ends_within_the_window
    a_download_is_bounded_by_thirty_seconds_without_a_byte_and_no_whole
      (default: Download EachRead(30 s); Nothing and Upload Whole(20 s))
  AfterHeaders -> BodyLost: http.rs untouched, so B149's tests cover it
  record body and upload: every existing request_bounds.rs test and the
    upload tests pass with their bodies unedited; SHORT gained the field
AC3 a download far above the default cap completes:
  test: a_download_five_times_the_cap_at_the_same_rate_completes
    (50 pieces of 64 KiB at the rate that fits 10 in the scaled bound)
  red at the base: yes, Err(AfterHeaders)
AC4 put-off at least twice the stall's cost, never less than today's:
  tests (attachments.rs):
    a_stall_that_cost_long_is_put_off_for_twice_its_cost
      (10-min stall: not asked by a pass or a drawing 1 s short of
      20 min after the call, asked at 20 min) — red at the base
    a_stall_that_cost_over_half_an_hour_waits_past_the_hour
      (40-min stall: not asked 1 s short of 80 min) — red at the base
    a_cheap_stall_after_sync_now_waits_twice_a_long_stalls_wait
      (Sync now ends a 20-min wait at once; a cheap stall after it
      waits 40 min) — red at the base
    a_cheap_stall_repeated_waits_no_longer_than_the_hour — green at
      the base too; it pins the hour cap, which nothing tested before
  B144's stall tests: unedited bodies, green (two doc comments reworded)
  docs and figures: transfer.rs's FIRST/LONGEST_STALL_WAIT_MILLIS docs
    and attachments.md's stall section state the same rule
AC5 docs say how a download is bounded:
  core/doc/architecture/sync.md: the table (no_progress row; picture
    row now the upload's floor), the browser sentence, a new paragraph
    "A download's body is bounded by its progress, not its size", one
    sentence in B164's dead-connection paragraph
  attachments.md: the download paragraph, the stall section
  mobile/doc/architecture/sync.md:230
  grep of core/doc, mobile/doc, doc for "2 minutes", "two minutes",
    "picture bound", "whole bound", "85 kB" about a download: none left
AC6 core gate clean, browser build, no message/binding/migration:
  gates below; wasm build and wasm clippy exit 0
  git diff e5d8095f --stat: nothing under core/bindings, mobile/lib,
    backend, keepclone-core, keepclone-storage; no messages.rs
```

### Mutations run (each reverted)

| # | Mutation | Went red |
| --- | --- | --- |
| M1 | a download's body read with `bytes()` under the window as a whole bound | AC1, AC3 and the stops-one-window test |
| M2 | `body_for(Download)` back to `Whole(picture)` | AC1, AC3, stops-one-window, the defaults test |
| M3 | twice the cost capped at the hour | `..._over_half_an_hour_waits_past_the_hour` |
| M4 | no hour cap on the doubling | `a_cheap_stall_repeated_waits_no_longer_than_the_hour` |
| M5 | the wait's stored length is the doubled one, not the one waited | `a_cheap_stall_after_sync_now_waits_twice_a_long_stalls_wait` |
| M6 | the wait counted from `sent_at`, not from the call's end | both long-stall tests |

## Changes

```yaml
core/crates/keepclone-sync/src/ports.rs: BodyBound; RequestBounds::
  no_progress (30 s); body_for returns BodyBound; docs of Carries,
  picture (the upload's floor only) and default()
core/crates/keepclone-sync/src/lib.rs: exports BodyBound
core/crates/keepclone-sync/src/http/native.rs: read_body,
  read_while_moving (the buffer grows by what came, never by the stated
  length)
core/crates/keepclone-sync/src/transfer.rs: put_off_stalled(address,
  sent_at) with the twice-the-cost floor, saturating; the stall
  figures' docs and download_start's comment
core/crates/keepclone-sync/tests/request_bounds.rs: SHORT's new field,
  DOWNLOADING, Body, answer_slowly, five tests
core/crates/keepclone-sync/tests/attachments.rs: four tests and their
  helpers; two comments that cited the picture's whole bound
core/doc/architecture/sync.md, attachments.md,
mobile/doc/architecture/sync.md: as under AC5
core/doc/architecture/application-api.md: SyncNow's sentence on what a
  picture that fails again waits
```

## Tests

```yaml
cargo fmt --check: clean
cargo clippy --all-targets -- -D warnings: clean
cargo test --no-fail-fast (committed tree, e32183b3; the reviewer's run at e0130df0 gave the same counts): 97 test binaries,
  1669 passed, 0 failed, 57 ignored (the live tests, run below)
cargo build --target wasm32-unknown-unknown -p keepclone-wasm: exit 0
cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm: exit 0
cairn adr check / cairn arch check: no findings
live tests (doc/toolbox.md row), own stack keepclone-b166 on :8166:
  first run 36/37: a_rejoin_after_a_collected_purge... failed "no
  tombstone collected in 60 s" because the stack ran without the
  maintenance cron (sync.md, "The live tests"); rerun with that compose
  override: 37/37 (live_account 6, live_attachments 4,
  live_convergence 20, live_session 2, live_sync 5). Stack removed
  with down -v
not run: mobile gates and binding regeneration (nothing under
  mobile/lib or core/bindings changed); no device (veto row 9)
```

## Device check

Not run (veto row 9). Offered for the next emulator batch, with D048's
correction of the interface:

1. `emulator-5554`, Wi-Fi on, the app joined to a stack of the batch's
   own. Shape the interface `adb shell ip route get 10.0.2.2` names —
   `wlan0` with Wi-Fi on, not `eth0` — with an ingress policer on
   traffic from `10.0.2.2`, under `adb root`; lay the `adb reverse` list
   again after `adb unroot`.
2. One note with one picture of about 10 MiB on another device; a
   fresh join on the phone at about 400 kbit/s (50 kB/s).
3. Expect the picture to arrive after about 3.5 minutes, where the
   base cuts it at 2 minutes on every try.
4. To see a stall at all now, the link has to stop (the policer
   dropping everything) for longer than 30 s; a slow rate alone no
   longer stalls a picture.

## Documentation

Updated as under AC5, and `application-api.md`'s SyncNow sentence on
the wait after a retry. Left alone: every ADR (none records the bounds),
`messages.rs`'s two "waits twice as long" doc comments (B209's slot;
reported to the lead),
`doc/toolbox.md`'s slow-link bullet (D048's).

## Follow-up

- **D048's reasoning goes false with this change** (reported to the
  lead, D048 not edited). Its description sizes the rate that stalls a
  picture from the 2-minute bound ("below roughly size × 8 / 120 s").
  After B166 no steady rate stalls a picture; only a link silent for
  over 30 s does.
- Shared with B209: `core/doc/architecture/sync.md` only, in the
  bounds section (B209 edits the "[fetch owed]" diagram).

Noticed: `the_put_off_for_a_stall_runs_from_when_the_call_gave_up`
no longer catches M6 on its own (its stall costs exactly the first
wait); the long-stall tests do, so it was left as it is.
