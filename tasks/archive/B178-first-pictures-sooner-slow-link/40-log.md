# B178 log

## Execution, 2026-10-09 (under a lead)

Worked in the agent3 slot on `fix/B178-first-pictures-sooner-slow-link`,
cut from main `e0130df0` (F153 and B166 landed, B165 not). The lead set
the status; this run sets none and commits nothing in the store.

### The plan's assumptions, checked against `e0130df0`

```yaml
parked is a BTreeMap<u64, Parked> keyed by next_ticket(): held
  (application.rs:142, calls.rs park); the counter only grows
take_call and dispatch are the only ways out: held, with one more
  reader of take_parked_call — Session::dispatch, through
  Session::take_call_for (session.rs:150, 586). Both are the in-place
  path row 7 leaves uncapped. The actor uses Session::take_call; the
  wasm binding neither
download_start reached only from attachment_bytes_start: held for the
  facade; the engine's own download_blob (transfer.rs) also calls it,
  used by keepclone-sync's tests
attachment_bytes_start reached only from Application::bytes and
  Account::attachment_bytes: held
next_download the only place a transfer picks a download; transfer_start
  and transfer_answer the only step entries: held (B165 not landed)
F153's command_arrived raises AttachmentsArrived for bytes a drawing
  landed: held (calls.rs Bytes arm)
B166's put_off_stalled reads the call's sent_at: held; the wait is the
  longer of twice the stall's cost and the doubled last wait capped at
  the hour, as the lead's brief says. RequestBounds::no_progress (30 s)
  and BodyBound::{Whole, EachRead} are as landed; nothing here reads them
no test outside application_transfer.rs and tests/attachments.rs needs
  two drawings' GETs out at once: held. Every other drawing test sends
  through dispatch (send/send_as), one ask at a time
```

### Choices inside the plan (the executor's, listed in the veto table)

- The split (Strategy 2): the engine's `download_start` became
  `want_download` (check, stall put-off, mark wanted, no request) plus
  the request; the account has `attachment_bytes_asked` for the ask and
  keeps `attachment_bytes_start` for the turn. A queued ask is
  `Waiting::Drawing { address }`; at its turn it becomes
  `Waiting::Bytes { address, sent_at }`.
- The hold (Strategy 3): a `Drawings` value handed to new engine entries
  `transfer_start_beside` / `transfer_answer_beside`, kept on the
  transfer plan and overwritten as each step starts. The old entries
  pass `NoneWaiting`, so the engine's own tests and `transfer_pass`
  are unchanged. `engine.rs` untouched.
- Row 4 after a 404: the second ask for a picture told "not yet" goes
  out after the first one's answer (a second GET, one after the
  other), as a drawing ignores a 404's wait today. Answering it from
  that wait would change every drawing's reply, outside the Boundaries.
- D9 lives in `tests/session.rs`: `refuse_parked` is reachable only
  through a session's sign-out.
- `Session::dispatch` (session.rs) and `Application::dispatch` look for
  the reply again when a turn answers from the device and leaves no
  call; without it they would answer `lost`. Not reachable in practice
  (the turn reads what the ask just read), kept for correctness.
- `keepclone-sync/src/lib.rs` re-exports `Drawings` (not in the plan's
  file list).

### Tests that went red, and mutations

At the base (B178-red-at-base.txt), 8 of the new tests red: D1 (5 out,
not 2), D2 (oldest first), D3 and the stall twin (two GETs), D4 (2 out
at once), D5 queued and out (the base's transfer downloaded; first seen
red at a later assert, the helper was then split so `during` is
asserted first), D6 (still inside a 20-minute put-off). D7 and D9
green at the base (guards).

```yaml
m1 no cap (usize::MAX): D1, D2, D6 red
m2 oldest first (no rev): D2, D6 red
m3 no one-per-picture filter: D4 red; D3 and the stall twin stay green,
  because answer_every_call answers one call before taking the next and
  the turn's re-read then answers the second
m4 no re-read at the turn: D3 red
m5 no hold: both D5 tests red
m6 hold only while queued: the D5 "out" test red
m7 engine ignores Drawings::Waiting: S1 red
sent_at from the ask: not mutated separately; the base is that case and
  D6 is red there
```

### Docs

attachments.md: the surface entry, the SD's download line, the download
paragraph, a new heading with a trap block (calls.rs, transfer.rs), and
F153's retry sentence ("asks at once" became "goes before every drawing
asked earlier"). application-api.md and bindings.md no longer say
nothing limits the downloads. `mobile/doc/architecture/pictures.md`
("the load asks the account at once") left: the load does ask at once;
when its download goes is the core's.

### Device check: what it took

- Own stack `keepclone-b178` (`BACKEND_PORT=8178`, `WEB_PORT=9178`),
  `down -v` at the end. The app joined at `http://10.0.2.2:8178`.
- Seed: a throwaway `#[ignore]` test (`tests/b178_seed.rs`, never
  committed, deleted after) created an account, sent up 19 notes with
  one 360x360 noise PNG of 389,343 bytes each (generated by a script in
  the scratchpad), and wrote the API key and recovery code to a
  scratchpad file. Each run: `pm clear`, a fresh join with that kit,
  the notes list on screen from the join; 6 tiles fit on the screen.
- Builds: debug APKs, x86_64 only, the core library from `cargo ndk`
  at each commit (base `e0130df0`, branch `3d437a91`); the slot was
  switched to the base to build it and back. `jniLibs/` holds the
  branch's library again.
- Shaping: route `wlan0` (`ip route get 10.0.2.2`). Under `adb root`,
  a clsact qdisc was already on both interfaces;
  `tc filter add dev wlan0 ingress protocol ip prio 1 u32 match ip src
  10.0.2.2/32 action police rate 160kbit burst 16k drop`, the same on
  `eth0`. The wlan0 policer counted 35.6 MB and dropped 11,975 packets
  over the runs; eth0's counted 0.
- Reading: a driver in the scratchpad typed the kit (Enter on the code
  field submits; the button sits under the keyboard), dismissed the
  kit dialog, and every ~3 s took a raw screenshot, counted 40 px cells
  of noise (a drawn tile is about 160 cells) and the established TCP
  connections to 10.0.2.2:8178 from `/proc/net/tcp`. The stack logs no
  request lines, so connections stand in for GETs out.
- Dead ends: the first typed character was lost before the field had
  focus; the fields were then found by position; the first noise
  threshold missed tiles under the dialog's scrim.

```yaml
t: seconds from Connect; cells per tile ~160; 6 tiles on screen
base run 1:   first 76 s; then 115, 152, 189, 226, 264 s (6 of 6);
              up to 10 connections
base run 2:   first 187 s; 2 by 192 s, 4 by 269 s (run ended 330 s);
              up to 10 connections
branch run 1: first 74 s; 2 by 84 s, 4 by 230 s, 6 by 305 s;
              up to 3 connections
branch run 2: first 68 s; 2 by 164 s, 4 by 274 s, 5 by 330 s;
              up to 4 connections
```

What it shows: the cap holds on the device (3-4 connections against
10). The first tile came at 68-74 s on the branch, inside 2 minutes,
and before the base's on both pairs, but by 2 s on the first pair: the
base's first tile varied from 76 s to 187 s. Under this policer the
base's downloads did not share the link evenly (its run 1 filled one
tile about every 38 s, as one download at a time would), so the base's
first tile is not always late. The branch's later tiles were no
sooner than the base's.
- 2026-10-09 lead: executor hand-back at 3d437a91 (1680 passed, 8 tests red at base, m1-m7 red; device check: first tile 74 s and 68 s on the branch against 76 s and 187 s on the base, connections 3-4 against 10). Executor's signal, in its words: "under this policer the base's downloads did not share the link evenly ... Whether the gain is worth it on a real slow link is your call or the maintainer's." Lead: the criteria held and the cap is shown on the device; the numbers stay in the result for the maintainer; no RFC. Rows 10-13 are the executor's defaults.
- 2026-10-09 lead: rebased onto 7b99aff9 (B209 landed; clean): tip 1b191318. Review round 1 at 1b191318, every suite again.
- 2026-10-09 lead, round 1: exit back at 1b191318, 4 findings (the hold never re-checked mid-pass is untested: transfer_answer_beside ignoring drawings keeps every test green; application-api.md:91-93 still says "ask at once"; attachments.md:823 "as before"; two test lines at 91-92 characters); probes ran (m1-m7 plus two of the reviewer's, all red; 1691 passed; wasm clean). Reviewer's signal, in its words: "the newest-ask-first order (row 2) seems to send tiles built below the visible screen ahead of visible ones ... my inference from the frames, not measured ... a product call for the maintainer." Lead: not decided here; the criterion as written held, the work lands as built, and the question is filed as a follow-up with the measurement to make and the options (keep newest first, oldest first, the app says which tiles are on screen); the maintainer reads it at the accept. Executor resumed.

## Review round 1 (fixed at e5cdb09b, on 1b191318)

```yaml
finding 1 (the hold read mid-pass, untested): new test
  a_drawing_asked_mid_pass_stops_the_passs_next_download. A pass with
  3 pictures owed takes its first GET; a drawing of another picture is
  asked while it is out; that answer's step downloads nothing and the
  pass ends with 1 download.
  m8, transfer_answer_beside ignoring its argument (transfer.rs:389):
    the new test red, alone (41 of 42; B178-mutation-8.txt). The D5
    tests stayed green: their hold is set at the pass's start and the
    plan keeps it
  m9, the application handing NoneWaiting at transfer_arrived
    (application/transfer.rs:86): the new test and both D5 tests red
    (B178-mutation-9.txt). Both reverted
finding 2: application-api.md's TryPictureAgain row now says the next
  AttachmentBytes asks without waiting the waits out, before every
  drawing asked earlier
finding 3: attachments.md "go at once, as before" -> "go at once"
finding 4: the keystroke guard's two asserts rewrapped through a small
  closure; no line over 80
noticed (lead's instruction): the newest-first order and the six
  visible tiles' times, one line in 50-result.md's Noticed
gates at e5cdb09b: fmt and clippy clean; cargo test 1692 passed, 0
  failed, 57 ignored; cairn adr check and arch check no findings.
  Emulator not touched (B167 holds it)
```
- 2026-10-09 lead, round 2: executor fixed the four findings at e5cdb09b (mid-pass hold test, m8 and m9 red); 1692 passed. Same reviewer re-checks at e5cdb09b.
- 2026-10-09 lead, round 2: exit accept at e5cdb09b, 0 findings; m8 red; 1692 passed. Accept at e5cdb09b; the maintainer reads veto rows 2 and 10-13 and the "Noticed" line on tile order (B216) at the accept.
