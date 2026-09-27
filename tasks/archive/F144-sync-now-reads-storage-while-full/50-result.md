# F144 — result

## Commit

Committed on `feat/F144-sync-now-reads-storage-while-full` (base
`5bd312a6`, tip `9a4ad97a`), three commits:

```text
1096ffb7 feat(sync): let a sync now read a full account's storage on its pass
35ef0148 feat(mobile): let the sync screen's sync now ask as a person
9a4ad97a doc(sync): say what a sync now does on a full account   (Closes F144)
```

The regenerated binding halves are in `1096ffb7`, beside the
`messages.rs` change that moved them.

## Summary

While the account is full the push read `GET /account/storage` at most
once a minute and nothing a person did brought that forward. Now:

```yaml
Command::SyncNow:  a SyncPass a person asked for; the only new message
core:              sync_now forgets last_storage_read
                   (read_storage_on_next_push), then runs sync_pass
                   unchanged — the coalescing included
effect:            the next push on a full account reads (the existing
                   parked RoomRead), and storage_answered judges the
                   figure as before: room since the baseline -> Ok and
                   everything goes in the same push; none -> still full
unchanged:         the floor (60 000), server_states.rs, the judgment,
                   SyncPass's shape, Lifecycle, no new network step,
                   no transfer pass on the tap, api.rs
shell:             the sync screen's button -> presence.syncNow ->
                   clock.syncNow -> core.syncNow() (SyncNow), through the
                   clock's one guard; a due pass and the pass the shell
                   sends after Lifecycle(Foreground) are SyncPass
```

Where to look hardest:

- `SyncEngine::read_storage_on_next_push` (`push.rs`) and what else
  reads `last_storage_read`: only `push()`'s floor check; it is stamped
  by `storage_request()`, which the refusal's baseline read, the room
  read and the transfer's 507 read share. Forgetting it on an account
  that is not full is inert (only a full account's push reads, and the
  refusal that makes it full reads its baseline at once).
- A coalesced tap (`application/record.rs` `sync_now`): what serves it
  is that the forget belongs to no one pass — whichever push comes next
  reads — so a pass parked before its push reads for it, and one past
  its push leaves the read to the next pass. The order of the forget
  against `sync_pass`'s in-flight check does not matter: a Sync pass's
  first step always parks on a call before any push. A tap while the
  room read itself is out forgets a stamp just made: one extra GET at
  most, only while full (the plan's Risk).
- The Foreground path: `shell_lifecycle` is untouched; the test
  `coming_back_to_the_front_is_not_a_tap_and_reads_nothing` holds it.
- The clock (`sync_clock.dart`): `_work` now takes the command to send;
  `passNow` and `syncNow` share `_askedFor`. Presence wiring:
  `sync_running.dart` wires the presence's `syncNow` to
  `_clock.syncNow()` and keeps `_clock.passNow()` for the front.

## Changes

```yaml
core/crates/keepclone-sync/src/push.rs:
  read_storage_on_next_push(); READ_WHILE_FULL_EVERY_MILLIS's doc no
  longer claims frees on this device make the read due, and names the tap
core/crates/keepclone-core/src/account.rs:         the facade method
core/crates/keepclone-core/src/application/messages.rs:
  Command::SyncNow (doc copied into the Dart); Accepted and PassFinished
  docs name it
core/crates/keepclone-core/src/application.rs:      dispatch_now routes it
core/crates/keepclone-core/src/application/record.rs:
  sync_now; the module table and the coalescing paragraph
core/crates/keepclone-core/tests/application_full.rs:  five acceptance tests
core/bindings/flutter/src/frb_generated.rs,
mobile/packages/keepclone_core/lib/src/rust/{frb_generated.dart,
  third_party/keepclone_core/application/messages{,.freezed}.dart}:
  regenerated
mobile/lib/core/core_sync.dart:       syncNow()
mobile/lib/sync/sync_clock.dart:      syncNow(), shared body with passNow
mobile/lib/sync/sync_presence.dart:   passNow -> syncNow, doc
mobile/lib/sync/sync_running.dart:    wiring; the front's doc says why SyncPass
mobile/lib/sync/sync_screen.dart:     the button calls syncNow; class doc
mobile/test/sync/{sync_screen,sync_clock,sync_running}_test.dart:
  the tap sends SyncNow; the front and a due pass send SyncPass; a
  refused SyncNow throws to the tapper and reaches the snack bar
mobile/test/**: six presence constructions renamed to syncNow
docs: see Documentation
```

## Tests

On the tip `9a4ad97a` (rebased onto `5bd312a6`, every Rust source
touched, the main checkout's target):

```yaml
cargo fmt --check:                      clean
cargo clippy --all-targets -D warnings: clean
cargo test --no-fail-fast:              1430 passed, 0 failed, 53 ignored
                                        (baseline 1425; +5 in
                                        application_full.rs; 5bd312a6
                                        adds no core test)
application_full.rs x20:                20/20 green (round 1)
red check:                              without the forget, the tap test
                                        and the coalesced test fail
                                        (storage reads 1, expected 2)
cargo build -p keepclone-flutter:       ok
regeneration, run twice:                0 lines moved on either run (the
                                        doc rewrap was regenerated and
                                        committed in 1096ffb7 first)
fvm dart format .:                      0 changed
fvm flutter analyze:                    No issues found
fvm flutter test:                       1666 passed (1651 on 24d1efa7:
                                        1645 + 5 clock + 1 running; the
                                        other 15 come with main's
                                        b4e1f0de — main alone not re-run)
fvm flutter test tool/measure:          round 1, on 14fc68c8: version test green on the debug
                                        library; the whole root (5 tests)
                                        green on the release library and
                                        second_device against the
                                        keepclone-f144 stack on :8144
cairn arch check:                       exit 0, same 10 notices as baseline
gate greps:                             SyncNow in messages.rs: 4;
                                        Command.syncNow() in lib: 1;
                                        passNow in sync_screen.dart: 0;
                                        SyncNow in the two docs: 12;
                                        adr/frontend/api.rs/server_states
                                        diff: 0
```

The core acceptance tests, through the command boundary:

```text
sync_now_reads_the_storage_and_sends_what_waited_for_room
a_due_pass_inside_the_minute_reads_nothing_and_stays_full
coming_back_to_the_front_is_not_a_tap_and_reads_nothing
a_tap_joining_a_pass_before_its_push_is_served_by_that_pass
sync_now_on_an_account_with_room_asks_what_a_due_pass_asks
```

### The emulator walk

Walked in round 1, on `14fc68c8`; round 2 changed doc comments only.
`emulator-5554`, a debug x86_64 APK of the branch, a new account on the
branch's own stack (`keepclone-f144`, `http://10.0.2.2:8144`). Frames in
`{keepclone}/screenshots/F144-14fc68c8`.

```yaml
before:     00-before.png — the dcb097b APK on the golden-path account
1 notes:    two notes made and synced — 01-two-notes-synced.png;
            storage_limit_bytes = 0
2 full:     an edit, the next pass refused: "Your account is out of
            storage.", "1 note is waiting for room." at 13:44:17 —
            02-full-one-waiting.png
3 the tap:  limit set null at 13:44:32 (~15 s after the read), Sync now
            tapped at once; when the spinner stopped: "Everything is
            synced", "Nothing is waiting to go out." — 03-after-tap-room-
            used.png; the server holds the edit (the account's newest
            row, seq 5, a checkpoint of the edited note)
4 control:  full again at ~13:49:23 (see the log for why the first
            control edit did not go full); limit null at 13:49:34, no
            tap: "out of storage" at 13:49:42, :49, :55, 13:50:02, 13:50:36,
            "Everything is synced" at 13:50:43 — the minute plus one
            interval — 04-control-limit-lifted-still-full.png,
            05-control-cleared-after-the-minute.png
5 front:    full at ~13:51:26, limit null, Home, back after 5 s at
            13:51:41: the badge still red with 1 waiting —
            06-back-to-the-front-still-full.png; the first headline read
            after (13:52:34, a slow uiautomator) was already past the
            floor and said "Everything is synced". So the frame shows the
            return did not end the state; the exact flip time inside that
            window was not caught
end:        07-restored-golden-path.png
```

To repeat step 2, edit a note whose stored history is a single
checkpoint: a note holding checkpoint + delta is resealed as one
checkpoint that frees room, which the server stores even on a zero
limit, so the account does not go full.

End state of the emulator: the dcb097b debug APK reinstalled
(sha256 `49ddb828…b1`), signed out of the walk's account and signed in to
the golden-path account on `http://10.0.2.2:8080` (API key and recovery
code, no passphrase), its notes back on the list; `adb reverse
tcp:8080 tcp:8080` in place; `keepclone-f144` taken down with `down -v`.

## Documentation

```yaml
core/doc/architecture/application-api.md:
  the command list gains SyncNow; the Accepted block names it; a block
  on what SyncNow adds; the connectivity paragraph; PassFinished
core/doc/architecture/sync.md:
  "When a full account's storage is read" after "A full account": a due
  pass inside the minute reads nothing and pushes nothing at all
doc/architecture/sync-loop.md:
  "A full account": "or at once when the person asks", and ADR-0028 §3
mobile/doc/architecture/sync.md:
  the SD gains the tap's lane (syncNow -> SyncNow); a paragraph on the
  tap and the front sending different commands; the connectivity
  paragraph; "Sync now resolves on the schedule" names syncNow/SyncNow
left alone: ADRs (none changes), frontend/, api.rs, server_states.rs
```

## Follow-up

Findings, not folded in:

- The plan's walk step 2 goes full only on an edit to a note whose stored
  history is a single checkpoint; a note with checkpoint + delta is
  resealed as a checkpoint that frees room and is stored on a zero
  limit. The walk recipe could say so.
- The dcb097b debug APK hit an ANR on the connect screen on the first key
  event after focusing the server field, twice, on a host at load ~14
  (main thread running in `libapp`); both APKs dropped the first
  character typed straight after the tap. Likely debug JIT under load;
  not reproduced on a quiet host.
- `mobile/doc/architecture/sync.md` says `pass_in_flight` is read "only
  by *Sync now*", while `passNow` for the return to the front waits on
  it too (pre-existing wording).
