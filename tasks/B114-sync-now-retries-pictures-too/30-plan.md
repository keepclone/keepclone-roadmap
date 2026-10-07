# B114 plan: Sync now ends every picture's wait and runs a transfer now

Prepared 2026-10-07 under the v2.1 lead, at main `484bc7cb`. The
maintainer's 2026-10-06 answer (`U022` A, ADR-0032 r10) fixes the
behaviour. It leaves no product fork open: every row below is a shape
or scope default grounded in P001, ADR-0014, ADR-0032, `F144` or
`U020`. Not split: one small core change, docs on both sides, one
regeneration.

## Open to veto

| # | Default | Why | Alternative |
|---|---|---|---|
| V1 | The core does all of it on `SyncNow`: ends the waits and forgets `last_transfer_at`, so the schedule names a transfer due at once; the clock sends it from the schedule it re-reads after every command | P001 r3: a rule the same on every platform is the core's, so the web shell (`F099`) gets it free. It is how `Foreground` already makes a transfer due (`sync.rs:316-320`) and how `F144` served a coalesced tap (V4 there: change state, let the next pass honour it). `PassFinished` stays one per accepted pass command | (a) `SyncNow` starts the transfer inside the command: two `PassFinished` under one command id, against `application-api.md:1945-1948`, and `F144`'s tests in `application_full.rs` change claim. (b) The clock sends `TransferPass` after `SyncNow`: the rule sits in the shell and is written again for the browser |
| V2 | "Every picture's wait" is the 404 wait (`wanted_blobs`) and the stall wait (`stalled_blobs`). A picture whose bytes did not hash (`refused_blobs`) and one marked too large stay as they are | These two are the only waits with a length (`transfer.rs:802-849`). A mismatch and a 413 are pictures that can never arrive; ADR-0032's 2026-10-06 entry keeps those the tile's to say, and `F153` holds that question open | Clear `refused_blobs` on a tap too: one more GET per broken picture per tap, useful only if the server was repaired inside this process |
| V3 | The return to the front ends no wait | It already gets a transfer at once. It is not a person asking (`F144` V3); r10 is about the tap. The waits protect the link on every automatic try | `Foreground` ends the waits too: every return to the app spends a stalled picture's 2 minutes again |
| V4 | The button still settles when the record pass is over (`pass_in_flight`), as today | What the button shows while pictures move is `F153`'s (`U020`: busy while the status reports activity). Waiting for the transfer would hold the spinner up to 2 minutes on a stall and needs a new `Schedule` field, a message change `F153` may shape differently | Add `transfer_in_flight` to `Schedule` and wait on both |
| V5 | A tap during a running transfer starts no second one. The running pass asks for the pictures whose wait ended that it has not reached yet; the next transfer is due as it ends | One transfer in flight (`attachments.md`, "One transfer pass is in flight"). Cancelling it would drop an upload half sent | Cancel the running transfer and start one |
| V6 | `D036` is not folded into this task's regeneration | It is unprepared, and its diff is in another part of `messages.rs`. The lead may fold it: its tag asks for the next regeneration | Fold `D036` in and name it in the commit body |

## Analysis

**What the tap does today** (main `484bc7cb`):

```text
SD  Sync now, today
 screen           clock (Dart)             core
 tap ──▶ syncNow() ── guard ──▶ SyncNow ──▶ read_storage_on_next_push
                                            sync_pass: record pass starts
                  ◀──── Accepted ─────────
                  reArm: Schedule ────────▶ next_transfer_at =
                                            last_transfer_at + 5 s
                  waits for pass_in_flight = false
 spinner stops ◀─ record pass over
 a stalled picture: not asked for until its wait (4 min .. 1 h) is over
```

- `application/record.rs:94-99` `sync_now`: the storage read made due,
  then exactly `sync_pass`. No transfer, no wait touched.
- `application/sync.rs:255-285` the schedule: a transfer is due
  `INTERVAL_MILLIS` (5 s) after `last_transfer_at`, which
  `application/transfer.rs:62` stamps as a pass is dispatched; `None`
  while one is in flight. `:316-320` `Foreground` sets both
  `last_pass_at` and `last_transfer_at` to `None`: both due at once.
- `keepclone-sync/src/transfer.rs`:
  - `:728-741` `owes_download`: skips an address in `refused_blobs`,
    inside its stall wait, or inside its 404 wait.
  - `:802-816` `wait_longer`, after a 404: `FIRST_WAIT_MILLIS` (2 s),
    doubling from `waited_millis` to `LONGEST_WAIT_MILLIS` (4 min),
    counted from `sent_at`.
  - `:826-849` `put_off_stalled` / `stall_put_off`: 4 min doubling to
    1 h, counted from the clock after the call.
  - `:544-559` `download_start`, a drawing's own download, answers a
    stalled address with the stall's `Unreachable` and no request.
  - Uploads keep no per-picture wait: each pass sends every owed one
    (`:360-376`); a 413 is marked for good (`blobs::mark_too_large`).
- `keepclone-sync/src/engine.rs:402-409`: the three in-memory sets.
  Process-lifetime, by design.
- Shell: `sync_clock.dart` `_work` (:268) re-reads the schedule after
  every command, and `_armOnce` (:196) arms at zero for an instant
  already past; `_fire` (:246) sends `TransferPass` (`_run`, :289).
  So a schedule that names a transfer due now is sent within the
  same turn of the event loop, with no shell code change.
- ADR-0014 §6 already says a 404's wait ends "at once when the user
  asks to sync"; ADR-0014 is `built: full`, so that sentence is true
  only after this task. ADR-0032's `built_note` names `B114`.

## Implementation strategy

```text
SD  Sync now, after
 screen           clock (Dart)             core
 tap ──▶ syncNow() ── guard ──▶ SyncNow ──▶ read_storage_on_next_push
                                            end_picture_waits      (new)
                                            last_transfer_at = None (new)
                                            sync_pass: record pass starts
                  ◀──── Accepted ─────────
                  reArm: Schedule ────────▶ next_transfer_at = now
                  timer at 0 ── guard ────▶ TransferPass: uploads, then
                                            downloads, the waited ones
                                            included
                  waits for pass_in_flight = false
 spinner stops ◀─ record pass over (V4); the transfer goes on, and the
                  status read after its end says how it went
```

```text
SC  one picture's wait (404 or stall), per address, in memory
 [no wait] ──fail──▶ [waiting: ask_again_at > now, length L]
 [waiting] ──clock passes ask_again_at──▶ [due, length L]
 [waiting] ──SyncNow──▶ [due, length L]                      (new)
 [due] ──asked, fails again──▶ [waiting, length 2L, capped]
 [due] ──asked, bytes or 410──▶ [no wait]
 SyncPass, TransferPass, Foreground: no edge out of [waiting]
```

1. **Engine** (`keepclone-sync/src/transfer.rs`, beside
   `stall_put_off`): one public method that ends every wait in
   `wanted_blobs` and `stalled_blobs`: each `ask_again_at` set to the
   engine clock's reading, `waited_millis` untouched. `refused_blobs`
   and the blob rows are not touched (V2). The name says the effect
   (e.g. `end_picture_waits`); doc comment: what it ends, what it keeps
   (the length), and what it leaves (mismatch, too large).
2. **Account** (`keepclone-core/src/account/attachments.rs`, beside
   `transfer_start`): a forward, as `read_storage_on_next_push` is in
   `account.rs:349`.
3. **Application** (`application/record.rs` `sync_now`): call it, set
   `self.sync.last_transfer_at = None`, then `sync_pass` as now. The
   module doc's `SyncNow` row and `sync_now`'s doc say so.
4. **Vocabulary doc**: `Command::SyncNow` in `messages.rs` says the tap
   also ends every picture's wait and makes a transfer due at once
   (V1, V2). Shape unchanged. Then regenerate the bindings: the
   comment is copied into the committed Dart (`D040`).
5. **Shell**: no behaviour change. Doc comments only:
   `lib/core/core_sync.dart` `syncNow`, `lib/sync/sync_screen.dart`
   `_SyncNowButton` (the pictures go on after the spinner stops), and
   `lib/sync/sync_clock.dart`'s `syncNow` if it names what is sent.
6. **Docs**, each kept true:
   - `core/doc/architecture/application-api.md`: the command table
     (:94-97), the `SyncNow` paragraph (:226-236), the connectivity
     paragraph (:1133-1141, "sync now runs no transfer" becomes false).
   - `core/doc/architecture/attachments.md`: the download answers
     (:438-447) and the stall trap's last two paragraphs (:612-620):
     the clock and *Sync now* end a wait; the tile's retry is still
     `F153`'s.
   - `mobile/doc/architecture/sync.md`: the diagram's *Sync now* lane
     (:33-37) gains the schedule read and the `TransferPass`; the
     prose at :51-57, :104-107 and :190-204.
   - `doc/adr/0032-...md` `built_note`, and its row in
     `doc/adr/README.md`: drop the *Sync now* clause and `B114`; keep
     `B149` and `F153`'s parts. No revision entry: the decision does
     not change.

**Rejected on the way:** V1 (a) and (b); a new `Command` or a flag on
`SyncNow` (`U022`'s first cost estimate), unneeded since `F144` made the
tap its own command; deleting the wait entries instead of ending them,
which would lose the length the next failure doubles from.

## Files to modify

```yaml
core/crates/keepclone-sync/src/transfer.rs:          the new method
core/crates/keepclone-sync/tests/attachments.rs:     engine tests
core/crates/keepclone-core/src/account/attachments.rs: the forward
core/crates/keepclone-core/src/application/record.rs: sync_now, module doc
core/crates/keepclone-core/src/application/messages.rs: SyncNow doc only
core/crates/keepclone-core/tests/application_transfer.rs: facade tests
  (or a new tests/application_sync_now.rs, if it reads better)
core/bindings/flutter/src/frb_generated.rs:          regenerated
mobile/packages/keepclone_core/lib/src/rust/**:      regenerated
mobile/lib/core/core_sync.dart:                      doc comment
mobile/lib/sync/sync_screen.dart:                    doc comment
mobile/lib/sync/sync_clock.dart:                     doc comment, if needed
mobile/test/sync/sync_clock_test.dart:               one clock test
core/doc/architecture/application-api.md:            three passages
core/doc/architecture/attachments.md:                two passages
mobile/doc/architecture/sync.md:                     diagram and prose
doc/adr/0032-what-the-app-says-about-sync.md:        built_note
doc/adr/README.md:                                   the ADR-0032 row
```

## Task checklist

1. Check the assumptions below against the tree; a broken one is a
   log line.
2. Engine method and its tests (claims E1-E4).
3. Account forward; `sync_now`; facade tests (claims A1-A5).
4. `Command::SyncNow` doc; regenerate; run the regeneration twice and
   compare the hashes (`doc/toolbox.md`).
5. Shell doc comments; the clock test (claim S1).
6. The docs in step 6 of the strategy; ADR-0032 `built_note` and
   README row; `cairn adr check`.
7. The gates below, then `40-log.md` and `50-result.md`.

### Claims each test must prove

Engine (`keepclone-sync`, beside the stall tests at
`tests/attachments.rs:1010-1160`):

- **E1** A picture inside its stall wait is asked for on the next
  transfer pass after the waits are ended; without it, it is not (the
  existing test already shows the "not").
- **E2** The same for a picture inside its 404 wait.
- **E3** A picture that stalls again after the waits were ended is put
  off for twice its earlier wait; one answered 404 again waits twice
  its earlier wait. The length survives the tap.
- **E4** After the waits are ended, an address whose bytes did not
  hash is still not asked for, and a picture marked too large is still
  not sent.

Facade (`keepclone-core`, through `Application` as a binding drives it):

- **A1** After `SyncNow`, the schedule names a transfer due at the
  clock's now; after `SyncPass`, it stays 5 s after the last transfer.
- **A2** After `SyncNow`, the transfer pass then sent asks for a
  picture inside its stall wait and one inside its 404 wait; after
  `SyncPass`, and after `Lifecycle(Foreground)`, the transfer then
  sent asks for neither.
- **A3** `SyncNow` while a transfer pass is out: the schedule names no
  transfer until it ends, then one due at once; no second transfer
  pass starts meanwhile.
- **A4** A transfer that ended `Unreachable` while record passes
  complete reads `Blocked`; after `SyncNow` and the transfer the
  schedule names, completing, the status reads neither `Blocked` nor
  offline. Use a plain unreachable server, not a stall: what a stall
  reads as is `B149`'s.
- **A5** `F144`'s tests in `application_full.rs` pass unchanged: a
  `SyncNow` still raises exactly one `PassFinished` of its own, and
  asks what a due `SyncPass` asks.

Shell (`mobile/test/sync/sync_clock_test.dart`, the file's fake core):

- **S1** A tap whose schedule read names a transfer due now sends one
  `TransferPass` without any time passing, after the tap's `SyncNow`
  and never beside it.

The snack bar for a refused `SyncNow` is unchanged and already tested
("a Sync now the core refused reaches whoever tapped").

## Boundaries

- **No message changes shape.** No field on `Schedule` or `Status`, no
  new `Command`, no change to `PassEnded`. The only vocabulary diff is
  the `Command::SyncNow` doc comment, plus its regenerated Dart. A
  shape change would need the bindings regenerated and lands alone in
  the message slot (`core/doc/architecture/bindings.md`); if the
  executor finds one is needed, stop and say so.
- **`SyncPass`, `TransferPass` and `Lifecycle` keep their meaning.**
  `shell_lifecycle` (`sync.rs:312-352`) is not touched (V3); a
  scheduled transfer ends no wait.
- **The wait constants and their arithmetic stay**:
  `FIRST_WAIT_MILLIS`, `LONGEST_WAIT_MILLIS`, `FIRST_STALL_WAIT_MILLIS`,
  `LONGEST_STALL_WAIT_MILLIS`, `wait_longer`, `put_off_stalled`, the
  "counted after the call" rule. The waits stay in memory.
- **What a stall ends as is `B149`'s.** `downloaded`'s `BodyLost` arm
  still ends `Unreachable`; no new outcome, no health change.
- **`F153`'s, not here:** the retry of one picture from its tile and
  its command; "tried just now"; the notes listed; the headline and
  glyph; the busy button and its rule; any field the status gains.
  `_SyncNowButton`'s code and the clock's code do not change (V4).
- **`D043`** (the clock's doc on the return to the front) and **`D036`**
  (V6) are not folded in.
- **`frontend/`** is read only, never edited.
- **The record pass and its coalescing do not change** (`U020`): a tap
  during a record pass starts no second one.

## Definition of done

Product checks the paths imply (`doc/toolbox.md`), run from the
directory each names:

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
#   twice, and the md5 of every generated file compared (toolbox row)
#   and the "randomly pick one" row: Account gains a public method
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn adr check
```

No device step: nothing a person sees changes until `F153`, and the
transfer's effect is what the facade tests drive.

Assumptions about the tree, to check before the first edit:

- `SyncNow` is handled only in `application.rs:178` and
  `application/record.rs:94-99`; nothing else in the core matches it.
- `last_transfer_at` is written only in `application/transfer.rs:62`
  and `application/sync.rs:319`, and read only in `schedule_over`.
- `wanted_blobs`, `stalled_blobs` and `refused_blobs` are touched only
  in `keepclone-sync/src/transfer.rs` and `engine.rs`.
- Nothing in `mobile/lib` reads `PassFinished`; the clock re-reads the
  schedule after every command (`_work`).
- `B111` (branch `fix/B111-caret-on-the-new-item-after-return`,
  `121798e0`, at review) is **not** on main `484bc7cb`. It changes
  `messages.rs` (`Reply::Edited.anchor_id`) and every generated file.
  Whichever of the two lands second rebases and regenerates.

## Risks

- **Two downloads of one picture after a tap.** Ending the stall wait
  also lets a drawing's `AttachmentBytes` ask (`download_start`), beside
  the pass's own GET. This already happens when a wait lapses on its
  own; fewer downloads at once is `B178`'s. Seen as two GETs for one
  address in a test that draws during the tap's transfer.
- **A tap on a link still slow spends another 2 minutes** of it on each
  stalled picture. Accepted by `U022` A; the doubled wait after it
  stops repeated taps from costing more than the schedule's retries.
- **The clock's "an instant fires once" rule.** A schedule read whose
  `next_transfer_at` equals an instant already fired is skipped
  (`_earliestOn`). After a tap the instant is the core's now, later
  than any fired one; S1 shows it.
- **Generated-file conflicts** with `B111` or any other branch that
  regenerates. Seen at rebase; the regeneration is rerun, not merged
  by hand.
- **A doc left saying "sync now runs no transfer".** `grep -rn -i
  "runs no transfer\|no transfer pass" core/doc mobile/doc doc` after
  the edit.
