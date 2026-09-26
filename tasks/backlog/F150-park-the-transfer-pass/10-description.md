# Park the transfer pass at the network, and serve commands meanwhile

# Abstract

The phone's actor serves one envelope at a time with
`runtime.block_on(session.dispatch(cmd))`, and a pass is one command,
so a transfer pass uploading a picture holds every command the person
sends for the whole upload: a checklist return's row, a pin, an undo,
opening a note. The character is drawn at once (the field is
optimistic); everything drawn from an answer waits. Phase 1 of the
design the maintainer chose on 2026-09-26: the actor becomes an async
loop, the transfer pass is parked at the network, and the ordered
commands are served meanwhile.

# Context

The design note `doc/design-notes/2026-09-26-sync-off-the-command-path.md`
compares four structures and the maintainer chose **B**: one actor, the
pass parked at the network, commands served meanwhile, one database
writer everywhere. The transfer pass goes first because it is the
longest hold (a 10 MiB picture is seconds per picture on a phone link)
and the simplest pass: blob rows only, no open-note invariant.

```text
CD  B, the actor as an async loop                 (the design note, "Why B")

 actor task
   loop { match inbox.recv().await {
     Dispatch -> an ordered command runs its storage steps and
                 answers; a transfer takes its first step, answers
                 Accepted, and its request is spawned as a call that
                 holds nothing of the session
     Arrived  -> the call's answer, posted by the call itself: the
                 pass's next step (one transaction), a new call, or
                 the end: PassFinished { command_id, ended }
   } }
   one Storage connection, the kept copy, open_records: as today
   (the design note drew this as a select! over the inbox and the
   pending call; the plan says why the answer is an envelope instead)
```

What the maintainer settled (2026-09-26), and what it means here:

```yaml
reply:        TransferPass answers Accepted at once; the outcome comes
              on a CoreEvent::PassFinished { command_id, outcome }
              (today PassFinished is a Reply, messages.rs:515)
truth:        the shell never stores a pass's outcome. The sync clock
              and "Sync now" resolve on the next Status read that says
              the pass ended, not on the event alone: events are
              wake-ups, the status read is the truth. A killed app
              reads status on start; no in-flight flag is durable
one_in_flight: one transfer pass in flight; a second is coalesced
cancel:       Background, GoingAway and sign-out cancel a parked
              transfer and run their own flush (B033's lesson: sign-out
              cancels before it clears)
founding:     D022's ADR-0038 revision is written first; nothing here
              argues from "one command at a time"
never:        two connections, a persistent command queue, shell-side
              batching, OS background sync
```

**The shell's contract** (`mobile/lib/core/bridge_core_client.dart`,
`mobile/lib/sync/sync_clock.dart`): `BridgeCoreClient` answers ordered
commands in send order (B130's contract narrows to that lane); the
transfer's `Accepted` answers at once, so nothing Dart holds queues
behind an upload, which also closes the Android 11-and-older loss of a
command queued in the isolate behind a pass. The clock keeps one action
per kind in flight and re-arms after the status read that shows the
transfer ended.

**A slow link never uploads a large picture.** B144 bounds each of the
transfer pass's network phases so a pass cannot hold the core for ever;
an upload's phase gets 2 minutes. A 10 MiB picture on a link under
about 85 kB/s never finishes inside that, and since it is always the
oldest pending picture, every pass spends its 2 minutes on it and
nothing behind it goes up. The old client had the same limit. The fix
is a limit that grows with the bytes being sent, and it belongs here:
while the pass holds the core, a long limit is a long freeze; once the
pass is parked, a long limit costs the person nothing.

**The guard is the compiler, and a held-response test proves the
loop.** With the pass as steps, no future the actor holds borrows the
session, so a borrow across an await does not compile rather than
panicking when a command lands. What the compiler cannot see is
whether the loop serves its inbox while a call is out: a held-response
test (the actor's `HeldSink` pattern, on the server side) holds the
response the transfer awaits while a keystroke is dispatched, and
asserts the keystroke is answered.

## Answered in preparation (2026-09-26), for the maintainer to read

The plan (`30-plan.md`, "Decisions") carries the argument and the SD of
both shapes; what it answers, in one line each:

```yaml
borrow:      the transfer as steps (sans-IO): a step is a plain
             &mut call that runs its transaction and returns the next
             request or the end; the request goes out as a 'static
             future that holds nothing of the session, and its answer
             comes back as an envelope in the same inbox. The shared
             cell was the report's first choice and is the rejected
             alternative: every command's dispatch would hold the cell
             across its own awaits, so the parked pass could never be
             spawned, which the browser worker's event loop cannot
             promise. RECOMMENDED; it reverses the report, so it is
             the maintainer's to confirm
worker:      it constrains the choice, and settles it: the worker's
             mailbox takes the answer as an envelope, which is the
             shape above; the worker itself is F099's phase 3
reply:       Reply::Accepted; CoreEvent::PassFinished { command_id,
             ended: PassEnded }; Reply::TransferFinished goes
truth:       Schedule.next_transfer_at is absent while a transfer is
             in flight, and the end moves it back (StatusChanged)
budget:      wall time on the engine's clock, 2 s -> 30 s; its reason
             is now how long a picture attached mid-pass waits behind
             the downloads, not how long a command waits (open to veto)
stall_wait:  unchanged here: a drawing's AttachmentBytes still holds
             the core until F151 parks it, and the wait is what keeps
             a stalled picture from holding it on every draw; F151
             re-sizes it once nothing it protects is held
activity:    the transfer's per step: Uploading while an upload is
             out, Downloading when a picture lands (ADR-0032 §4);
             the "after the pass" trap narrows to the record pass
             and F151 deletes it (open to veto)
```

## Found in B144's execution and review (2026-09-26), not yet above

The stall wait and the 2 s budget are answered above. Two findings
from `B144`'s Follow-up are not:

```yaml
dead_pooled_connection: >-
  reqwest keeps an idle keep-alive connection for 90 s. One that died
  with a network change skips the connect phase, so B144's 10 s
  connect bound never applies to it, and an upload on it waits the
  full picture-phase bound (2 min, or the grown bound this task
  writes) before it is Unreachable. Parked, that wait holds no
  command, but it still holds the pass and every picture behind it.
  This task may shorten pool_idle_timeout on NativeHttp's client.
uploads_starve_downloads: >-
  The budget is checked after each upload and each download, and
  uploads go first. While owed uploads spend the whole budget, a pass
  makes no download: pictures other devices added wait until this
  device's upload backlog clears. The 30 s budget above is argued
  from the other direction (an attached picture waiting behind
  downloads); whether each direction gets a share is open.
```

# Goal

While a transfer pass uploads or downloads a picture, every command the
person sends is answered as if no pass were running, and the pass's end
reaches the shell as an event it confirms by reading the status.

# Acceptance Criteria

- The actor is an async loop over an async inbox; an ordered command is
  served while a transfer pass is parked at the network. Through the
  actor, an `Edit` sent while a download's response is held is
  answered before the response is released. Red at the base (the edit
  waits for the pass).
- At the session, each await of the transfer pass in turn (an upload,
  a download, the storage read after a 507) is held while an `Edit`
  is dispatched: the edit is answered, and the pass then ends with the
  rows, events and ending an unheld pass leaves.
- `TransferPass` answers `Accepted`; exactly one
  `CoreEvent::PassFinished` carrying the command's id and how it ended
  follows each accepted pass, a cancelled one included; the schedule
  names no transfer while one is in flight and names one again after
  it. A second `TransferPass` while one is parked is answered
  `Accepted`, sends nothing and raises no `PassFinished` of its own.
- `Background`, `GoingAway` and sign-out cancel a parked transfer: its
  completed steps stay, the rest is owed, the exit flush runs; an
  answer that arrives after the cancel writes nothing and raises
  nothing, after a sign-out included. Each tested.
- A command that writes a note (a `DeleteForever`, an `Edit` whose
  operation is `RemoveAttachment`) or a record pass dispatched between two transfer
  steps converges: no picture is lost and no delete is left unsent.
- An upload's time limit grows with its bytes: over a local socket
  that reads an upload slower than the fixed picture bound allows
  (bounds scaled down for the test), the upload finishes; one slower
  than the rule's floor rate is `Unreachable` within the grown bound.
  The rule is written in `RequestBounds` and the sync page's bounds
  trap, where B144 wrote the fixed one.
- The shell: `transferPass()` reads `Accepted`, the clock is free at
  once, and it asks for the next transfer only once a schedule read
  names one again. A unit test over a fake core shows it.
- The transfer suite of the sync crate (`tests/attachments.rs`) passes
  unedited; `live_attachments` passes against a backend of one's own,
  through the session's parked path as well as the account's.
- The bindings are regenerated; `core/CLAUDE.md`'s and
  `mobile/CLAUDE.md`'s gates are clean; the core's application API
  page, the attachments and sync pages, the bindings page and the
  shell's sync page say what changed; ADR-0038's `built_note` says the
  transfer pass waits at the network without holding the core.

# Evidence

- The design note `doc/design-notes/2026-09-26-sync-off-the-command-path.md`
  ("What is there now", "Why B", "Settled with the maintainer,
  2026-09-26") and the maintainer's decisions of 2026-09-26
- The design report behind it: "B — one actor, the pass parked at the
  network", "The path" (phase 1), "Risks, ranked" (1 and 3)
- `core/bindings/flutter/src/actor.rs` `serve`;
  `core/crates/keepclone-sync/src/transfer.rs:119` `transfer_pass`;
  `core/crates/keepclone-core/src/application/messages.rs:515`
  (`PassFinished` as a reply today)
- `mobile/lib/core/bridge_core_client.dart`, `mobile/lib/sync/sync_clock.dart`
- `B130` (the ordered queue), `B033` (sign-out racing a pass)
- `B144`'s `30-plan.md` Risks (`slow_link_upload`, 2026-09-26): the
  2-minute upload phase, 10 MiB at about 85 kB/s
- Depends on: `B144` (a parked pass without a bound holds the guard for
  ever; this task rebuilds its transfer.rs loops), `D022` (the founding
  rule first), `T027` (the maintainer's order, not a need of this
  design: the index before the parking; both edit
  `application/sync.rs` and `tests/application_sync.rs`, and T027 is
  what makes the transfer's one held step of any size, the free's
  walk, cheap)
