# Keep the lane's commands moving while more pictures download than the phone has cores

# Abstract

The core answers `Devices`, `RevokeDevice` and `AttachmentBytes` when
the network does: it parks each on its call and serves every other
command meanwhile. The binding does not. Its `dispatch` is a
synchronous `flutter_rust_bridge` function that blocks the pool worker
running it until the reply comes, and the pool has `num_cpus` workers.
A screen of tiles whose pictures are not on the phone asks for more
bytes than a 4-core phone has workers. The ordered lane's next command
then has no worker to run on until the first download answers. That
command can be a keystroke, a pin or `Background`, and the wait can be
a picture's whole bound, 2 minutes.

# Context

Found in `F151`'s review; written on its branch as a known cost in
`core/doc/architecture/bindings.md` ("A parked command holds one of
frb's pool workers until the network answers"). Read on
`feat/F151-park-the-record-pass` (tip `2e0e72f8`).

```yaml
core/bindings/flutter/src/api.rs:72-77 (F151):
  pub fn dispatch(command_id, command) -> Result<Reply, CoreUnavailable>
  a plain (not async) frb function: one pool job, which waits on the
  actor's reply channel for as long as the command is parked
core/doc/architecture/bindings.md (F151):
  522-539  the three layers; frb_generated_default_handler!() is a
           SimpleThreadPool of num_cpus workers (flutter_rust_bridge
           src/thread_pool/io.rs:7-8, threadpool src/lib.rs:687-691)
  577-585  "as many parked commands as the phone has cores, all waiting
           on a slow server, leave no worker for the lane's next command
           until one answers. A screen of tiles whose pictures are not on
           this device can ask for more than that"
mobile/lib/core/bridge_core_client.dart (F151):
  96-113   send: a command _answeredByItsCall is handed to the bindings
           once the lane before it has answered, and nothing waits on it;
           every other command waits for the one before it
  115-120  _answeredByItsCall: Devices, RevokeDevice, AttachmentBytes
core/crates/keepclone-sync/src/ports.rs:92 (F151): picture: 120 s, the
  bound a stalled download waits before it answers
```

F151's result calls this "no worse than a download in the lane, which
held everything". That is true of the bridge before `F151`: at
`84607642` `BridgeCoreClient` sends every command in the lane, a
download included, so one slow download holds every command behind
it. But this app
has to be as usable as the old Dart client was. There a download was a
Dart future and held no thread, so a list of cards drawing pictures
never held up a keystroke. A phone with 4 or 8 cores and a list of
more pictures than that is the ordinary case, not an edge. That makes
it a production limit on an ordinary phone, so it goes in version 1.

## Shapes (for preparation)

```yaml
cap_off_lane_sends:
  BridgeCoreClient hands the bindings at most (workers - 1) off-lane
  commands at once and queues the rest in Dart; the lane always has a
  worker. Dart only, no binding change. It needs the worker count,
  which frb does not expose (Platform.numberOfProcessors is the same
  num_cpus on Android, to be checked). A queued download also waits
  for the ones before it, so tiles fill in batches
async_dispatch:
  dispatch becomes an async frb function awaiting the actor's reply on
  a oneshot, so a parked command holds no worker. Whether frb 2.13's
  async runtime keeps layer 1's ordering, and how it sits beside the
  Dart lane, has to be read in frb first. This is a core change
  (bindings, api.rs, the generated halves)
a_worker_pool_of_its_own:
  a handler with more workers than any screen parks. It moves the
  limit without removing it
```

## Open questions

- Which shape. The cap is cheap and local. The async dispatch removes
  the cause, and it bears on `B137`.
- Does `B137`'s "one-worker frb handler" (which would order `start()`)
  make this worse? One parked download would then hold every command.
  If B137 takes that shape, it needs this task's answer first.

## Neighbours

- `B137` (start before the first dispatch): the same pool, the other
  direction.
- `F152` (park the passphrase, recovery-kit and API-key commands): more
  parked commands, the same pool; unless this task lands first, each
  one F152 parks is another worker held.
- `B149`, `B166`: a stalled download, a slow one. Both lengthen how
  long a worker is held.

# Goal

However many parked commands are waiting on the network, a command in
the ordered lane is answered as soon as the core has served it, never
after a download's answer.

# Acceptance Criteria

- A test over the real `BridgeCoreClient` or the bindings, with more
  `AttachmentBytes` parked than the pool has workers: a later lane
  command (a keystroke) answers without any parked command having been
  answered. Red on F151's tip.
- `bindings.md`'s paragraph on a parked command holding a worker says
  what now prevents it, or is removed; no "leave no worker" remains.
- A download beyond whatever cap is chosen still comes, in order, once
  earlier ones answer (if the cap shape is taken).
- The mobile gate (`fvm dart format .`, `fvm flutter analyze`, `fvm
  flutter test`) is clean, and the core gate too if the bindings
  change.

# Evidence

- `F151`'s `50-result.md`, "Findings to file", `frb_pool_workers`
- `core/doc/architecture/bindings.md:522-539, 577-585`,
  `core/bindings/flutter/src/api.rs:72-77`,
  `mobile/lib/core/bridge_core_client.dart:96-120`,
  `core/crates/keepclone-sync/src/ports.rs:92` (all on F151's branch)
- Depends on `F151`: the off-lane send and the doc exist only there
