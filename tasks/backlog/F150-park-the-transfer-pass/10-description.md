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
   loop { select! {
     envelope = inbox.recv()   -> dispatch: an ordered command runs its
                                  storage steps and answers; an I/O-class
                                  command starts, answers Accepted, parks
     response = pending.next() -> resume the parked pass: its next step
                                  (one transaction), park again, or end:
                                  PassFinished { command_id, outcome }
   } }
   one Storage connection, the kept copy, open_records: as today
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

**The guard is a test harness.** A borrow held across an await is a
runtime panic ("already borrowed") when a command lands, and the
ordinary suite never dispatches during a fake server's wait. A
held-response harness (the actor's `HeldSink` pattern, on the server
side) holds each response the transfer awaits while a keystroke is
dispatched, and asserts the keystroke is answered.

## Open (for preparation, with the maintainer)

- How the borrow is kept off each await: dropped before every await
  over a shared cell (small; runtime-checked, a panic if missed), or
  the pass as a state machine with re-entry points (compiler-checked; a
  rewrite). The design note leaves it open; the report recommends the
  first, with the harness as the guard, and the state machine proved on
  this pass later.
- Whether the web worker's shape (F099, Phase 3) constrains any choice
  here; it should not, since the worker already serves a mailbox.

# Goal

While a transfer pass uploads or downloads a picture, every command the
person sends is answered as if no pass were running, and the pass's end
reaches the shell as an event it confirms by reading the status.

# Acceptance Criteria

- The actor is an async loop over an async inbox; an ordered command is
  served while a transfer pass is parked at the network.
- A held-response test holds every await of the transfer pass in turn
  (each upload, each download, the storage read) and dispatches an
  `Edit` meanwhile: the edit is answered, and the pass then ends
  correctly. Red at the base (the edit waits for the pass).
- `TransferPass` answers `Accepted`; `CoreEvent::PassFinished` carries
  the command's id and the outcome; the status read after it says the
  pass ended. A second `TransferPass` while one is parked is coalesced.
- `Background`, `GoingAway` and sign-out cancel a parked transfer: its
  completed steps stay, the rest is owed, the exit flush runs; sign-out
  cancels before it clears. Each tested.
- The shell: `BridgeCoreClient` serves the ordered lane in send order
  with no command behind a transfer; the sync clock and "Sync now"
  resolve on the next status read, not on the event. Widget or unit
  tests over a fake core show both.
- The bindings are regenerated; `core/CLAUDE.md`'s and
  `mobile/CLAUDE.md`'s gates are clean; the core's application API page
  and the shell's sync page say what changed.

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
- Depends on: `B144` (a parked pass without a bound holds the guard for
  ever), `D022` (the founding rule first), `T027` (the maintainer's
  order: the index before the parking)
