# B166 review, round 1

Tip reviewed: `9148b6e7`, base `e5d8095f` (one commit). The reviewer did
not write the change. Worked in `{keepclone}/agent3`,
detached; every mutation and probe restored, `git status` clean after
each. No ADR changed in the diff.

## Criteria

```yaml
- criterion: a steady download slower than the fixed bound completes; red at base
  shown: yes
  by: a_download_slower_than_the_fixed_bound_that_keeps_moving_completes;
    red under r1 and r2 below
- criterion: a body that stops ends BodyLost within the window; record body
    and upload keep their bounds
  shown: yes
  by: stops_one_window_after_its_last_byte (red under r1, r2: the window
    runs from the last byte), never_starts, the defaults test (red under
    r3, r4, r4b). http.rs untouched, so AfterHeaders -> BodyLost stands.
    Under SHORT, body == no_progress == 300 ms, so only the defaults test
    tells Whole from EachRead for a record body or an upload; it does.
- criterion: a download five times the cap completes
  shown: yes
  by: a_download_five_times_the_cap_at_the_same_rate_completes; red under
    r1, r2
- criterion: put off at least twice the stall's cost, never less than
    today's; doc and figures agree
  shown: partly
  by: the four new tests, red under r5-r10. The doc after Sync now does not
    agree with the code above a 30-minute wait (finding 1)
- criterion: the three docs say how a download is bounded
  shown: yes
  by: sync.md 1314-1385 and 1408-1410, attachments.md 569-576 and 715-730,
    mobile sync.md 230. The gate grep ("2 minutes", "picture bound",
    "whole bound") finds 8 download lines at e5d8095f and none about a
    download at the tip
- criterion: core gate clean, browser build, no message/binding/migration
  shown: yes
  by: gates below; diff touches core/crates/keepclone-sync and three docs
```

## Gates, run again at the tip

```yaml
cargo fmt --check:                       clean
cargo clippy --all-targets -D warnings:  clean
cargo test --no-fail-fast:               97 binaries, 1669 passed,
                                         0 failed, 57 ignored
wasm build -p keepclone-wasm:            exit 0
wasm clippy -p keepclone-wasm -D warnings: exit 0
cairn adr check / cairn arch check:      no findings
live tests, own stack keepclone-b166-review on :8167 with the
  maintenance cron override: 37 passed (account 6, attachments 4,
  convergence 20, session 2, sync 5); removed with down -v
```

## Mutations run by the reviewer (each restored)

```yaml
r1  EachRead read whole with bytes() under the window (M1):
    red: slower_than_the_fixed_bound, five_times_the_cap, stops_one_window
r2  body_for(Download) back to Whole(picture) (M2): red: the three above
    and the defaults test
r3  default no_progress 30 s -> 10 s (own): red: the defaults test
r4  Upload body read by the window (own): red: the defaults test
r4b record body read by the window (own): red: the defaults test
r5  twice the cost capped at the hour (M3): red: over_half_an_hour
r6  no hour cap on the doubling (M4): red: cheap_stall_repeated
r7  store the doubled wait, not the one waited (M5): red:
    cheap_stall_after_sync_now
r8  ask_again_at counted from sent_at (M6): red: cost_long,
    over_half_an_hour
r9  floor of once the cost, not twice (own): red: cost_long,
    over_half_an_hour, after_sync_now
r10 twice the cost alone, no doubling floor (own): red: 9 tests, B144's
    stall tests among them
```

## On paper

```yaml
a byte every 29 s:  each chunk() answers inside 30 s; runs for ever
                    (plan Risks, accepted)
30 s of silence:    bounded() gives None -> AfterHeaders -> BodyLost ->
                    put_off_stalled
a body cut short:   AfterHeaders at once (probe: 0.8 ms); finding 2
no Content-Length:  close-delimited body read whole (probe: 10000 bytes)
10-min stall:       max(4 min, 20 min) = 20 min after the call ends
40-min stall:       max(4 min, 80 min) = 80 min
Sync now, then a cheap stall: min(2 x last, 60) -> 20-min wait gives
                    40; an 80-min wait gives 60 (finding 1)
clock back:         cost < 0, the floor drops out, the doubling holds
clock forward by J: wait 2J, saturating, no panic; ended by Sync now,
                    the tile's retry or a restart (the wait is in memory)
browser:            no Http adapter in the tree yet; ports.rs compiles
                    for wasm and BodyBound is what F099 matches on
```

## Rows 11-13

- 11, `no_progress` beside `unacknowledged`: the obvious reading.
  `unacknowledged` is the kernel's limit on bytes sent; a silent body
  leaves none, so it cannot serve. It departs from the lead's log line
  ("reuses its figure"), with the reason logged.
- 12, `BodyBound::{Whole, EachRead}`: a default; the plan left the
  signature to the executor.
- 13, saturating arithmetic: a default; no real value changes.

## Findings

1. `core/doc/architecture/attachments.md:761-763` says a picture that
   stalls again after Sync now "waits at least twice as long". Above a
   30-minute wait it waits less: an 80-minute wait (a 40-minute stall)
   is followed by 60 minutes, since the doubling is capped at the hour.
   Shown by a probe test (40-minute stall, end_picture_waits, a cheap
   stall, asked inside 160 min): panicked "doc: waits at least twice as
   long". `core/doc/architecture/application-api.md:241-242` ("waits
   twice what it last waited") is false the same way, and already was
   at the hour cap. Fix the two sentences to what the code does, or
   keep a long wait from shrinking; the doc fix is the default.
2. `core/crates/keepclone-sync/src/transfer.rs:61-62` and
   `core/doc/architecture/attachments.md:715-716` say a stall costs "at
   least the 30 s window". A body the server closes short ends
   `AfterHeaders` at once (probe on request_bounds.rs' own server:
   `Err(AfterHeaders) took 764.555µs`). Nothing behaves wrongly (the
   wait's floor is 4 min); the sentence is false.

## Noticed

- A body that never ends now grows memory with no limit; before, the
  2-minute bound capped it at what the link carried in that time. A
  broken or hostile server can fill the app's memory. Not filed.
- `tests/attachments.rs:1160-1162`: a doc comment left ragged ("already
  due. A").
- `lib.rs` changed outside the plan's Files list, to export `BodyBound`;
  needed.

## Exit

back: findings 1 and 2 are doc sentences inside the task's files. Every
other criterion is shown; no ADR or written rule is broken.

# B166 review, round 2

Tip reviewed: `e32183b3`, the round-1 commit amended (`9148b6e7` is gone
from the branch). `git diff 9148b6e7 e32183b3`: transfer.rs,
tests/attachments.rs, application-api.md, attachments.md; 25 lines in,
17 out. `messages.rs:132, :229` ("waits twice as long") are B209's, as
the lead says, and are not a finding here.

```yaml
- finding: 1, the wait after Sync now
  closed:  yes
  by: >
    attachments.md:762-765 and application-api.md:241-245 now say the
    longer of twice the stall's cost and twice the last wait, the
    doubling capped at the hour. That is put_off_stalled's
    max(min(2 x last, hour), 2 x cost). A probe test (40-minute stall,
    end_picture_waits, a cheap stall) was not asked 1 s short of 60 min
    and was asked at 60 min: passed. The probe was then removed.
    end_picture_waits' doc (transfer.rs:924-927) says the same.
- finding: 2, "at least the 30 s window"
  closed:  yes
  by: >
    transfer.rs:61-65 and attachments.md:715-719: next to nothing when
    the server cuts the body, the window when it goes silent, plus how
    long the picture came before. Matches the round-1 probe
    (AfterHeaders in 0.8 ms on a short body) and the stops-one-window
    test.
- nit: the ragged test comment, tests/attachments.rs:1160-1164
  closed:  yes
```

## New in this round

3. `core/crates/keepclone-sync/src/transfer.rs:927` is 99 characters,
   and the project's limit is 80 (`awk 'length > 80'` on the file
   prints `927: 99`). The round-2 rewrap of `end_picture_waits`' doc
   joined "...when that is longer." with the next line of the old
   paragraph. rustfmt does not wrap comments, so the gate passes. The
   fix is a reflow of that one paragraph.

Nit: `application-api.md:245-246` leaves "at once" on a short line of
its own before "and the shell sends".

## Gates at e32183b3

```yaml
cargo fmt --check:                       clean
cargo clippy --all-targets -D warnings:  clean
cargo test --no-fail-fast:               97 binaries, 1669 passed,
                                         0 failed, 57 ignored
cairn adr check / cairn arch check:      no findings
```

## Exit, round 2

back: findings 1 and 2 are closed. Finding 3 is one doc paragraph over
the 80-character rule. Nothing else is open.

# B166 review, round 3

Tip `e0130df0` (`e32183b3` amended): finding 3 and the "at once" nit
are closed. No line added since `e5d8095f` is over 80 characters except
the round-1 link line. Gates: fmt and clippy clean; cargo test: 97
binaries, 1669 passed, 0 failed, 57 ignored; cairn adr and arch check:
no findings. Exit: accept.
