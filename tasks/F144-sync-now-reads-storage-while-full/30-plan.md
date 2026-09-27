# F144 — plan

Prepared 2026-09-27 from `818122d7`. The draft had two questions open:
the command's shape, and whether the return to the front counts as
asking. The sources settle both, together with a third they raised:
does a tap read or push blind. Each default is in "Open to veto". Nothing
is held for the maintainer, and no ADR changes.

## Analysis

```yaml
core, keepclone-sync (the rule):
  push.rs push()              the only place a full account's storage
                              is read on a schedule: Full and
                              `last_storage_read` a minute old or None
                              -> storage_request(), parked as
                              Out::RoomRead { checkpoints }; otherwise
                              push_done, and nothing is sent
  push.rs room_answered()     storage_answered(), then: room -> send
                              everything; none -> fold into
                              checkpoints and send only those (only
                              when this sync pulled)
  push.rs storage_request()   stamps last_storage_read; shared with the
                              refusal's baseline read (Out::FullRead)
                              and the transfer's 507 read
                              (transfer.rs Out::StorageRead)
  push.rs storage_answered()  baseline None -> the figure becomes it;
                              room since it -> Ok; one transaction that
                              re-reads the cursor (ADR-0038 r8 holds)
  engine.rs:389               last_storage_read: Option<i64>, process
                              memory; None = a read is due
  READ_WHILE_FULL_EVERY_MILLIS's doc says "while nothing frees room on
  this device", but nothing on this device makes the read due (see
  Findings in the report; not this task's)
core, keepclone-core (the facade and the application):
  account.rs record_start(RecordPass)  -> engine.record_start
  application.rs:177         Command::SyncPass -> self.sync_pass(id),
                             routed in dispatch_now, not parked in
                             calls.rs serve (only Devices, RevokeDevice,
                             AttachmentBytes are)
  application/record.rs:70   sync_pass: in flight -> Accepted and
                             nothing; else stamp last_pass_at,
                             record_start(RecordPass::Sync), Accepted
  application/sync.rs:315    Lifecycle Foreground: last_pass_at = None
                             (a pass due now); touches no storage state
shell:
  sync_screen.dart:273       _SyncNowButton -> presence.passNow()
  sync_running.dart:54       presence.passNow = () => _clock.passNow()
  sync_running.dart:138      the return to the front -> _clock.passNow()
  sync_clock.dart:146        passNow: waits the guard, _work(DueWork.pass)
                             -> core.syncPass(), then waits for a
                             schedule read with pass_in_flight false
  core_sync.dart:18          syncPass() sends Command.syncPass(),
                             expects Reply_Accepted
old client (frontend/, reference):
  syncNow -> storage.tryOnce(): _full = false, baseline dropped, then
  the flush pushes blind; a refusal re-enters full with a new
  baseline; after the flush a read freshens the on-screen figure. The
  resume path did not call syncNow. This shell has no storage figure
  on screen (sync_screen.dart:33, "No storage bar"), so the freshening
  read has nothing to feed here.
tests that exist:
  keepclone-sync/tests/server_states.rs:176-218  the floor: a pass
    before READ_WHILE_FULL_EVERY_MILLIS pushes nothing; after it, room
    ends the state
  keepclone-core/tests/application_sync.rs:495   a full account through
    the command boundary (TwoDevices, server.set_limit_bytes, clock)
  keepclone-sync/tests/support/fake_server.rs    set_limit_bytes,
    requests() — what a test counts storage reads with
  mobile/test/sync/sync_screen_test.dart:170     the tap sends
    Command.syncPass() (changes to syncNow)
  mobile/test/sync/sync_clock_test.dart,
  mobile/test/sync/sync_running_test.dart        the guard, foreground
```

## Implementation strategy

```text
SD  a Sync now tap on a full account, read 10 s ago, room made elsewhere

 SyncScreen    SyncClock        core: Application     engine            server
 ──────────────────────────────────────────────────────────────────────────────
 tap ────────▶ syncNow()
               wait guard
               ───── SyncNow ─▶ storage read asked:
                                last_storage_read=None
                                sync_pass(id) ──────▶ record_start
                ◀── Accepted ──                        pull … seal, gate
                                                       push(): Full,
                                                       read due ──────▶ GET /account/storage
                                                       (parked, RoomRead)
                                                  ◀──────────────────── figure
                                                       room since baseline
                                                       -> Ok; send all ─▶ POST push
                                                  ◀──────────────────── stored
                                ◀─ StatusChanged, PassFinished
               schedule: none in flight -> tap resolves; headline no longer full
```

```text
SC  last_storage_read, as the push step reads it (engine memory)

   [None] ──storage_request()──▶ [Some(t)]
     ▲                              │
     │ SyncNow (any account state,  │ now - t ≥ 60 s: push() reads
     │ a pass in flight or not)     │ now - t < 60 s: push() reads nothing
     └──────────────────────────────┘
   None while not Full is inert: push() reads only while Full, and the
   refusal that makes the account Full reads its baseline at once,
   which stamps the time again.
```

**The approach.** `Command::SyncNow` is a `SyncPass` that a person
asked for. The application tells the engine that a storage read is
asked for, by forgetting `last_storage_read`. It then runs exactly
what `SyncPass` runs, the coalescing included. Everything that decides
room is unchanged: the read is the existing parked `RoomRead` step,
judged by the existing `storage_answered` in its own transaction. So
there is no new step, no new network shape, and nothing held across a
wait (ADR-0038 r8; F150/F151's shape).

**Why the forget, rather than a flag on this one pass.** A tap
coalesced into a running pass is still served. If that pass has not
reached its push step, it reads. If it already has, the next push
reads, and that is the next scheduled pass, within the five-second
interval. A per-pass flag would do nothing for a coalesced tap. It
would also need a new `RecordPass` variant or plan field, carried
through `first_step`.

Rejected on the way:

- **Push blind, as the old client's `tryOnce` did.** ADR-0028 §3: room
  is learnt from the storage figures, not by sending the refused
  writes again. It would also make the headline flicker (full, then
  ok, then full again) on every tap that finds no room, and it would
  send a whole refused batch where one small GET does.
- **A flag on `SyncPass`** (`SyncPass { asked: bool }`). This is the
  same message change as a new command. But it changes every existing
  `Command.syncPass()` call site, including the `tool/measure` tests,
  and it puts a boolean where the product already has a name. `U022`
  already speaks of "a flag on SyncNow" as the tap's seam.
- **A read command of its own**, sent by the shell before `SyncPass`.
  The shell would then compose the rule "a tap reads first", and P001
  / ADR-0038 r4 keep that rule in the core.
- **The core inferring a tap** from a `SyncPass` that arrives before
  `next_pass_at`. That is clever and fragile: a timer that fires a
  millisecond early reads as a tap, and a tap sent after a late
  schedule reads as due.

**The shell.** `CoreSync.syncNow()` sends `Command.syncNow()` and
expects `Accepted`, as `syncPass()` does. `SyncClock` gains `syncNow()`,
which behaves the same as `passNow()`: the same guard, the same wait
for `pass_in_flight` false, and the same rethrow of a refusal. The
only difference is the command it sends. `SyncPresence`'s injected
function is the tap's (`syncNow`, V5) and is wired to
`_clock.syncNow()`. The return to the front keeps `_clock.passNow()`
and `SyncPass`.

## Files to modify

```yaml
core/crates/keepclone-sync/src/push.rs:
  an engine method that asks for a storage read on the next push while
  full (sets last_storage_read to None), with a doc comment saying what
  it is for; READ_WHILE_FULL_EVERY_MILLIS's doc says a person's Sync
  now makes the read due at once (and drops the claim about frees on
  this device, which nothing implements)
core/crates/keepclone-core/src/account.rs:
  the facade method over it, beside record_start
core/crates/keepclone-core/src/application/messages.rs:
  Command::SyncNow, documented as SyncPass's is, plus what it adds.
  The doc comment is copied into the generated Dart (D040)
core/crates/keepclone-core/src/application.rs:
  dispatch_now routes Command::SyncNow
core/crates/keepclone-core/src/application/record.rs:
  sync_now(command_id): the read asked for, then sync_pass; the
  module doc's table gains the line
core/bindings/flutter/src/frb_generated.rs,
mobile/packages/keepclone_core/lib/src/rust/**:
  regenerated, never hand-edited
core/crates/keepclone-core/tests/application_sync.rs:
  the acceptance tests through the command boundary (or a new
  application_full.rs beside it, if it reads better)
mobile/lib/core/core_sync.dart:        syncNow()
mobile/lib/sync/sync_clock.dart:       syncNow(), sharing passNow's body
mobile/lib/sync/sync_presence.dart:    the injected function's name and doc
mobile/lib/sync/sync_running.dart:     wires it to _clock.syncNow()
mobile/lib/sync/sync_screen.dart:      the button calls it; the class doc
                                       says SyncNow where it says SyncPass
mobile/test/sync/sync_screen_test.dart,
mobile/test/sync/sync_clock_test.dart,
mobile/test/sync/sync_running_test.dart,
mobile/test/support/fake_core_client.dart (if its default reply needs it):
  the fakes answer SyncNow Accepted; the tap's command is SyncNow
docs:
  core/doc/architecture/application-api.md   the command list (the
    "the account:" block), the Accepted paragraph, the connectivity
    paragraph ("what sync now already is")
  core/doc/architecture/sync.md              "A full account"
  doc/architecture/sync-loop.md              "A full account": "at
    most once a minute" gains "or at once when the person asks"
  mobile/doc/architecture/sync.md            the SD (Sync now ->
    SyncNow, resumed -> SyncPass) and "Sync now resolves on the
    schedule"
```

## Task checklist

1. Baseline: record the gates' output on the branch before the first
   edit (the gate lines below).
2. Core tests first, red: through `Application` with `TwoDevices`, a
   device made full (`set_limit_bytes`) whose baseline read has come
   back, the clock 10 s on, then room made (`set_limit_bytes(None)`).
   Prove each claim:
   - `SyncNow` reads storage in that pass, leaves `Full` and stores
     what waited, with the clock not moved;
   - `SyncPass` in the same state reads nothing and stays `Full`;
   - `SyncNow` on an account that is not full asks the server exactly
     what `SyncPass` asks, and no `/account/storage`;
   - `SyncNow` sent while a pass is parked before its push step is
     `Accepted`, starts no pass and raises no `PassFinished` of its
     own, and the running pass reads;
   - `Lifecycle(Foreground)` then `SyncPass` reads nothing before the
     floor.
3. The engine method, the facade method, `Command::SyncNow`, the
   dispatch and `sync_now`; tests green; `server_states.rs` untouched
   and green.
4. Regenerate the binding; run it again and see nothing move.
5. Shell: `syncNow()` on `CoreSync`, the clock, the presence, the
   wiring, the button. Mobile tests: the tap sends `SyncNow` and
   resolves as it did; a due pass and the return to the front send
   `SyncPass`; a `SyncNow` the core refuses still reaches the snack bar.
6. Docs (Files to modify, docs), in the same change.
7. Gates, then the emulator walk; results in `50-result.md`.

## Boundaries

- **The floor itself does not move.** `READ_WHILE_FULL_EVERY_MILLIS`
  stays 60 000, and `server_states.rs` is not edited. A due pass reads
  exactly as it does today.
- **The judgment does not change.** `storage_answered`,
  `StorageFigure::has_room_since`, the baseline, `room_answered`'s fold
  into checkpoints and `Refusals` stay as they are. A tap never sets
  the account `Ok` itself and never pushes a non-checkpoint on a full
  account without a read that found room (ADR-0028 §3).
- **No new network step.** The read is the existing `Out::RoomRead`.
  Nothing new is parked, and nothing waits inside a command.
- **`SyncPass` keeps its meaning and its shape**: no field, and the
  schedule, `Lifecycle` and `tool/measure` keep sending it unchanged.
- **The return to the front is not a tap** (V3): `shell_lifecycle`
  touches no storage state, and `sync_running.dart`'s `_moved` keeps
  `passNow()`.
- **No transfer pass on the tap, and no picture retry.** That is `B114`
  and `U022`. `SyncNow` starts the record pass only, as `SyncPass`
  does. Pictures that wait for room go up on the next scheduled
  transfer once the read has found room.
- **No read after a free on this device** (the old client's `freed()`).
  It is a finding, not this task.
- **The coalescing does not change** (`U020`'s question): a `SyncNow`
  during a pass starts no second pass.
- **`api.rs` is not edited**: a new command costs zero lines there.
  Generated files are regenerated, never hand-edited.
- **No ADR edit**; `frontend/` is read-only.

## Definition of done

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings        # clean
cd core && cargo test                                       # green
cd core && cargo build -p keepclone-flutter                 # compiles
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate \
  && git -C ../../.. status --porcelain core/bindings/flutter \
       mobile/packages | grep -v '^??' | wc -l              # 0 on the 2nd run
cd mobile && fvm dart format .                              # no change
cd mobile && fvm flutter analyze                            # no issues
cd mobile && fvm flutter test                               # green
cd mobile && fvm flutter test tool/measure                  # the version: halves agree
cairn arch check                                            # clean
grep -c "SyncNow" core/crates/keepclone-core/src/application/messages.rs  # 1 or more
grep -rn "Command.syncNow()" mobile/lib | wc -l             # 1 (core_sync.dart)
grep -rn "passNow" mobile/lib/sync/sync_screen.dart | wc -l # 0
grep -n "SyncNow" core/doc/architecture/application-api.md \
  mobile/doc/architecture/sync.md | wc -l                   # 2 or more
git diff --name-only main -- doc/adr frontend \
  core/bindings/flutter/src/api.rs \
  core/crates/keepclone-sync/tests/server_states.rs | wc -l # 0
```

**Emulator walk** (by hand, results in `50-result.md`). The core
changed, so the `.so` is rebuilt with the `cargo ndk` row (the
`x86_64-linux-android` target, and `aarch64` per the row) and a release
APK is built from the branch. Use a stack of the branch's own
(`doc/toolbox.md`, "A stack that is nobody else's", e.g. `-p f144`,
`BACKEND_PORT=8144`), never the shared one. The emulator is enrolled
against it.

1. Make two notes and let them sync. Set the account's limit to zero:
   `docker compose -p f144 exec db psql -U keepclone -c "update
   accounts set storage_limit_bytes = 0"`.
2. Edit a note and wait for the next pass. The sync screen says the
   account is out of storage, with one note waiting.
3. Within the minute, lift the limit (`storage_limit_bytes = null`) and
   tap *Sync now* at once. When the spinner stops, the headline is off
   "out of storage" and the note has gone out: nothing is waiting, and
   a second device or the stack's rows show it.
4. The control: repeat 1-3 without the tap. The headline stays on
   "out of storage" until about a minute after the last read.
5. Leave and return to the app within the minute of step 2's read:
   the headline stays until the floor (V3).

## Open to veto

Defaults taken in preparation, each the obvious one from the person's
side. A veto changes only the named step.

| # | default taken | the other ways | why this one |
| - | --- | --- | --- |
| V1 | The tap makes the storage read due, and the existing judgment decides | push once whatever the account said (the old client's `tryOnce`) | ADR-0028 §3: room is learnt from the figures, not by resending refused writes. What the person sees is the same (freed room is used on the tap), without a refused batch or a headline that flickers on every tap into a still-full account |
| V2 | A new `Command::SyncNow`: a `SyncPass` a person asked for | a field on `SyncPass`; a read command the shell sends first; the core inferring a tap from timing | The same one message change as the field, but no existing call site moves and the product's own name is on the wire. A shell-sent read would put the rule in the shell (P001). Timing inference is fragile |
| V3 | The return to the front does not count as asking: it still sends `SyncPass` and reads on the floor | `Lifecycle(Foreground)` also forgets the floor (one line in `shell_lifecycle`, no message change) | The old client's resume did not; the floor bounds the wait at a minute; the button is the person's way to ask. If vetoed, the change is core-only and cheap |
| V4 | The tap forgets `last_storage_read`, so a tap coalesced into a running pass is served by that pass's push, or else by the next pass's | a flag on this pass only (a coalesced tap does nothing) | A coalesced tap still gets its read, within the 5 s interval at worst, and no pass-kind plumbing is needed |
| V5 | The presence's injected function is renamed to `syncNow` (it sends `SyncNow`); the clock keeps `passNow` for the front and gains `syncNow` | keep the presence's name `passNow` | One concept, one name: what the button calls is the command it sends |
| V6 | No storage read after a tap on an account that is not full | read after every tap, as the old client did to freshen its figure | This shell draws no storage figure ("No storage bar"); a read would feed nothing. `F123` (say how much room is used) is where a figure would come from |

## Risks

- **A tap while the read is out** forgets a time that `storage_request`
  has just stamped. The next pass then reads once more. That is at most
  one extra GET per tap, only while full. The storage-read count in the
  coalesced test shows it if it happens more often.
- **Generated-file conflicts.** This lands alone in the message slot
  (`bindings.md`, "a change here lands alone"). Another branch that
  adds a message rebases and regenerates.
- **`B114` edits `sync_clock.dart` and `sync_screen.dart`** (the tap
  also running the transfer). Whichever lands second rebases. `B114`
  may then want to hang on `SyncNow` rather than on the clock (a
  finding for its preparation).
- **Mobile fakes that switch exhaustively over `Command`** fail to
  analyze until they answer `SyncNow`. The analyzer names each one.
- **The walk's limit of zero** also refuses checkpoints that would free
  room; with `limit_bytes = 0` nothing frees enough. That is harmless
  to the walk, but it means step 2 needs a real edit rather than a
  compaction to go full.
