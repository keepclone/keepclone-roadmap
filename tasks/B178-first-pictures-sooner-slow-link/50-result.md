# B178 result

## Commit

On `fix/B178-first-pictures-sooner-slow-link`, tip `e5cdb09b`: two
commits, committed under the lead's permission. The second is review
round 1's fixes:

```text
e5cdb09b test(sync): pin that a drawing asked mid-pass stops the next download
```

The first:

```text
1b191318 fix(sync): show the first pictures sooner on a slow link
         (rebased by the lead onto main 7b99aff9, no conflict; before the
         rebase 3d437a91, where the gates and the device check below ran)

A screen of pictures not on the phone sent every download at once, so
on a slow link they shared it and no tile filled until nearly all were
done. Now at most two of a screen's downloads are out at once, the one
asked for last goes next, a picture has one download out however many
tiles ask for it, and an ask is answered from the phone if the bytes
landed while it waited. While a drawing waits, the transfer downloads
nothing; its uploads go on.

Closes B178
```

Steps the lead's brief took over: the status commands (`roady task
start` / `review` not run), the commit, the store commit (none made).

## Summary

A drawing's `AttachmentBytes` that the device cannot answer is parked
with no request (`Waiting::Drawing`). `take_call` hands out a
drawing's download only while fewer than `DRAWINGS_OUT_AT_ONCE` (2)
are out, picking the largest parked id (the ask made last) whose
picture has no drawing's download out. At its turn the device is read
again (`attachment_bytes_start`): bytes, a deletion or a stall's
put-off answer it with no request; otherwise the GET is made then, and
its `sent_at` is the clock then. Each transfer step is told
`Drawings::Waiting` while any drawing is queued or out, and
`next_download` then answers none; uploads, the free and the limits
read go on. `dispatch` stays uncapped. Look first at `calls.rs`
(`take_drawing_call`, `next_drawing`, `start_drawing`, `drawings`) and
`transfer.rs` (`want_download`, `next_download`).

## Acceptance Criteria

```yaml
no more than 2 out, every ask answered:
  a_screen_of_missing_pictures_has_two_downloads_out_at_once: 5 asks,
  2 out at first and never more, 5 answered with bytes. Red at the base
  (5 out); red under m1 (no cap). D9 (session.rs) a sign-out answers
  queued and out asks NoAccount, none dropped
the ask made last goes next:
  the_picture_asked_for_last_goes_out_next: order [a2, a1, a3, a0]
  with a3 asked while two were out. Red at the base and under m2
the landed picture answers the waiting ask; no picture twice at once:
  a_second_ask_for_a_picture_is_answered_from_the_first_ones_download
  (1 GET, both Bytes; red at the base and under m4),
  two_asks_for_one_picture_never_have_two_downloads_out (1 out, then
  1; red at the base and under m3),
  an_ask_waiting_behind_a_stall_of_its_picture_is_answered_offline
  (1 GET, both Offline; red at the base)
the transfer downloads nothing while an ask is queued or out:
  a_transfer_downloads_nothing_while_a_drawing_waits_its_turn and
  ..._while_a_drawings_download_is_out (no GET during, the upload
  stored, the next transfer downloads the other picture); red at the
  base, m5, and m6 for the out case. S1 in keepclone-sync:
  a_pass_beside_a_waiting_drawing_uploads_and_downloads_nothing, red
  under m7. Read again at every step:
  a_drawing_asked_mid_pass_stops_the_passs_next_download (an ask made
  while the pass's first download is out: the pass ends with 1
  download, no second GET); red under m8 (transfer_answer_beside
  ignores its argument), alone
stall counted from when it went out:
  a_drawing_that_waited_its_turn_is_put_off_from_when_it_went_out:
  queued 10 min, stalled, asked again after FIRST_STALL_WAIT_MILLIS and
  got bytes. Red at the base, where sent_at is the ask's (still inside
  a 20-minute put-off)
keystrokes and other commands still answer:
  a_keystroke_and_the_status_are_answered_while_pictures_wait_their_turn
  (Edit and Status answered Now with 2 out, 2 queued); green at the
  base too (a guard). Every existing drawing test passes unedited (D8)
docs: attachments.md (surface entry, SD line, download paragraph, new
  heading "A drawing's downloads go two at a time, the last asked
  first" with a trap block on calls.rs and transfer.rs);
  bindings.md and application-api.md say where the limit is
device check: met with a caveat, below
core gate: clean, below
```

## Changes

```yaml
core/crates/keepclone-core/src/application/calls.rs: the constant, the
  queue (Waiting::Drawing), take_call's order, the turn, the hold
  reader, dispatch looks for the reply a turn left
core/crates/keepclone-core/src/application/transfer.rs: each step hands
  Drawings to the account
core/crates/keepclone-core/src/application/session.rs: Session::dispatch
  looks for the reply a turn left, as Application::dispatch does
core/crates/keepclone-core/src/account/attachments.rs:
  attachment_bytes_asked; transfer_start / transfer_answer take Drawings
core/crates/keepclone-sync/src/transfer.rs: Drawings, the plan's field,
  transfer_start_beside / transfer_answer_beside, want_download,
  next_download's hold; module and download_start docs
core/crates/keepclone-sync/src/lib.rs: re-exports Drawings
tests: application_transfer.rs (D1-D7 and the stall twin),
  session.rs (D9), keepclone-sync attachments.rs (S1)
docs: core/doc/architecture/attachments.md, bindings.md,
  application-api.md
```

## Tests

```yaml
cargo fmt --check: clean
cargo clippy --all-targets -- -D warnings: clean
cargo test --no-fail-fast: 1692 passed, 0 failed, 57 ignored at
  e5cdb09b on main 7b99aff9 (B178-r2-test.txt; 12 tests added: 10 in
  application_transfer.rs, D9, S1)
cairn adr check / cairn arch check: no findings
mutations: m1-m9 as in 40-log.md, each red on its test
not run: wasm build, mobile gates, binding regeneration, backend, live
  tests (no port, message or shell change)
```

### Device check

emulator-5554, debug builds of base `e0130df0` and `3d437a91`, own
stack, a fresh join owing 19 pictures of 389 KB, `wlan0` (the route)
and `eth0` policed to 160 kbit/s; 6 tiles on screen. Frames and logs
in `artifacts-3d437a91/`.

| run | first tile | 2nd tile | 6 of 6 | most connections |
| --- | --- | --- | --- | --- |
| base 1 | 76 s | 115 s | 264 s | 10 |
| base 2 | 187 s | 192 s | (4 by 269 s) | 10 |
| branch 1 | 74 s | 84 s | 305 s | 3 |
| branch 2 | 68 s | 164 s | (5 by 330 s) | 4 |

The criterion's two parts: the branch's first tile within 2 minutes,
met (68 s, 74 s); before the base's on the same setup, met on both
pairs but by 2 s on the first. The cap shows on the device: 3-4
connections against 10. The base's first tile varied from 76 s to
187 s: under this policer its downloads did not share the link evenly,
so it is not always late, and the plan's arithmetic (about 6 minutes)
did not show. Later tiles came no sooner on the branch.

## Documentation

Updated as listed. Left: `mobile/doc/architecture/pictures.md` ("the
load asks the account at once"), still true of the load. No ADR edit.

## Follow-up

- The device check does not show a large gain on this emulator link:
  the base's first tile is sometimes as early as the branch's. Whether
  the gain is real on a phone's slow link is for the maintainer's
  judgement (risk row "two is chosen, not measured").
## Noticed

- A queued ask's ticket is listed by `calls_in_flight` before any call
  carries it; harmless (no binding holds a call of it).
- The newest ask first may serve tiles below the screen before the
  visible ones (the reviewer's observation; the lead files it): all six
  visible tiles filled at 305 s on the branch against 264 s on the base
  in the first pair.
