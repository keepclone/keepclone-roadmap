# B178 review

## Round 1, 2026-10-09, at `1b191318` (base `7b99aff9`)

A fresh reviewer, in the agent3 slot detached at the tip. Nothing
committed; the slot left clean. No stack brought up (no adapter, port
or wire change, so no live test). The device check was not re-run
(emulator-5554 held by another task): judged from the frames and logs
in `artifacts-3d437a91/`.

```yaml
exit: back, and signal
```

### Suites at the tip (own runs)

```yaml
cargo fmt --check: clean
cargo clippy --all-targets -- -D warnings: clean
cargo test --no-fail-fast: 1691 passed, 0 failed, 57 ignored (97 suites)
cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm
  -- -D warnings: clean
cargo build --target wasm32-unknown-unknown -p keepclone-wasm: clean
cairn adr check: no findings
cairn arch check: no findings
cairn context: the new trap reaches calls.rs and keepclone-sync's
  transfer.rs
live tests: not run; the diff touches no port, adapter or message
```

### Mutations (own runs, each restored)

```yaml
m1 cap usize::MAX: D1, D2, D6 red
cap 3 instead of 2: D1, D2, D6 red
m2 oldest first (no rev): D2, D6 red
m3 no one-per-picture filter: D4 red
m4 no re-read at the turn (attachment_bytes_start without
  held_answer): D3 red
m5 drawings() always NoneWaiting: both D5 red
m6 hold only while queued: the D5 "out" test red
m7 next_download ignores Drawings::Waiting: S1 red, both D5 red
sign-out skips a queued ask (refuse_parked): D9 red
hold read only at the pass's start (transfer_answer_beside drops
  `drawings`): every test green  -> finding 1
```

### Criteria

```yaml
- criterion: at most 2 out, every ask answered
  shown: yes (D1, D9; m1, cap 3 and the sign-out mutation red)
- criterion: the ask made last goes next
  shown: yes (D2; m2 red)
- criterion: a landed picture answers a waiting ask; no picture twice
  shown: yes (D3, D4, the stall twin; m3, m4 red)
- criterion: the transfer starts no download while an ask waits or is
    out; downloads after
  shown: partly. An ask present when the pass starts is shown (D5, S1).
    An ask made between two steps of a running pass is not: finding 1
- criterion: a stall counted from when it went out
  shown: yes (D6, red at the base)
- criterion: keystrokes and other commands answer
  shown: yes (D7, a guard, green at the base too)
- criterion: docs say the limit, order and why
  shown: yes, with findings 2 and 3
- criterion: device check, first tile within 2 min and before the base
  shown: yes as written (74 s vs 76 s; 68 s vs 187 s), with the
    caveat below
- criterion: core gate clean
  shown: yes
```

### Findings

1. **The hold's per-step half has no test.** With
   `transfer_answer_beside` ignoring its `drawings` argument
   (`core/crates/keepclone-sync/src/transfer.rs:389`; the application
   side is `application/transfer.rs:86`), `cargo test -p keepclone-sync
   --test attachments -p keepclone-core --test application_transfer
   --test session --test attachments --test application` passes:
   102, 41, 23, 47, 87 passed, 0 failed. Both D5 tests ask before the
   pass starts. The common case on a phone, a person opening the list
   while a pass is already downloading, is unguarded. Wanted: a test
   where the ask comes between two download steps of one pass, red
   under that mutation.
2. **`core/doc/architecture/application-api.md:91-93`** still says
   `TryPictureAgain` makes "the next AttachmentBytes asks at once".
   The same sentence was changed in `attachments.md` and the
   `calls.rs` doc to "goes before every drawing asked earlier"; with
   two out, it waits for a slot.
3. **`core/doc/architecture/attachments.md:823`** "go at once, as
   before": history narration; "as before" can go.
4. **`core/crates/keepclone-core/tests/application_transfer.rs:1559,
   1563`** are 91 and 92 characters (rustfmt leaves a `matches!` with
   an `if` guard alone). Bind the reply first, then match.

### Paper checks

```yaml
every ask answered: a turn answered from the device pushes its reply in
  take_call; the actor runs answer_the_parked after follow_the_calls on
  both the dispatch and the arrival path, and after inserting the
  dispatch's reply channel, so it is delivered. Replies at the turn are
  those the ask would have had (bytes, deletion, stall Offline, read
  error); a second ask after a 404 sends its own GET, as today
order: largest parked id among Waiting::Drawing whose address has no
  Waiting::Bytes; ids grow
two downloads of a picture: never two drawings'; a transfer download
  already out beside a drawing can be (documented risk); dispatch is
  uncapped (tests and one-call paths only)
hold: drawings() counts Drawing and Bytes; next_download answers none
  before popping, so the plan's queue is kept; the pass ends Completed
  and the schedule names the next transfer 5 s on (INTERVAL_MILLIS), so
  "downloads after" holds in the app
dispatch reading a turn's reply (calls.rs:207, session.rs:152):
  unreachable today (the turn re-reads what the ask just read in the
  same call), harmless, kept as a guard
fakes: D1-D7 drive the real core over FakeServer; S1 the real engine;
  D9 uses a 64-hex address the core accepts
gate grep (plan step 6): empty at the tip; at the base it finds
  bindings.md:600 "a limit, if one is needed", so it can fail
```

### Rows 10-13 and the files outside the list

```yaml
row 10 (ask/turn split): sound; the one-call paths keep their shape
row 11 (hold per step): sound in code; untested per step (finding 1)
row 12 (second ask after "not yet" goes after the first): sound; the
  reply is today's, at the cost of a second 404 round trip
row 13 (D9 in tests/session.rs): right; refuse_parked is reached only
  through a session closing
session.rs, lib.rs, calls.rs comment: needed and small
```

### RFC010

The claim holds. A drawing's download is a parked command's call, not
a transfer turn; the hold is one check at the top of `next_download`
that answers none without popping. Under RFC010 a, an owed-download
check that peeks the plan's queue instead of calling `next_download`
would miss the hold; that is B165's to keep, and the new trap, bound to
`transfer.rs`, hands it to B165.

### Device evidence

The connection counts (3-4 against 10) show the cap on the device. The
first-tile figures meet the criterion's words, but the first pair
differs by 2 s while the base itself varied from 76 s to 187 s, so the
gain on the first tile is not shown beyond noise. The frames show
more: on both branch runs the top row filled first, then nothing on
screen for about 136 s (run 1, 84 s to 220 s) while 2-3 connections
stayed busy, then the bottom row before the middle one
(`branch-t240s.png`, `branch2-t180s.png`). All 6 visible tiles took
305 s on the branch against 264 s on the base. Inference, not
measured: the downloads in that gap were for tiles built below the
visible area, asked after the visible ones and so sent first under
row 2.

### Signal

Row 2 (the ask made last goes first) appears to send tiles built
below the visible screen ahead of visible ones, so on the device the
visible screen filled later as a whole than on the base (305 s against
264 s), though the first tile came no later. Whether to keep row 2,
take its alternative (first asked first), or have the shell say which
tiles are visible is a product choice for the maintainer.

## Round 2, 2026-10-09, at `e5cdb09b`

A re-check of round 1's four findings, in agent3 detached at the tip.
The signal is filed by the lead as a follow-up and not judged here.

```yaml
exit: accept
finding 1 (hold per step untested): closed.
  a_drawing_asked_mid_pass_stops_the_passs_next_download asks while the
  pass's first download is out. Own m8 (transfer_answer_beside drops
  `drawings`, transfer.rs:389): that test red, 41 passed, 1 failed;
  restored
finding 2 (application-api.md TryPictureAgain row): closed; it now says
  "asks without waiting them out, before every drawing asked earlier"
finding 3 ("as before", attachments.md:823): closed; dropped
finding 4 (long asserts): closed; no added line in
  `git diff 1b191318..e5cdb09b` is over 80 characters
cargo fmt --check: clean
cargo clippy --all-targets -- -D warnings: clean
cargo test --no-fail-fast: 1692 passed, 0 failed, 57 ignored (97 suites)
cairn adr check / cairn arch check: no findings
agent3: detached at e5cdb09b, no uncommitted change
```
