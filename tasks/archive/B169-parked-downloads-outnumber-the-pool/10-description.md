# Keep the lane's commands moving while more pictures download than the phone has cores

# Abstract

The core answers `Devices`, `RevokeDevice` and `AttachmentBytes` when
the network does: it parks each on its call and serves every other
command meanwhile. The binding does not. Its `dispatch` is a
synchronous `flutter_rust_bridge` function that blocks the pool worker
running it until the reply comes, and the pool has `num_cpus` workers.
A screen of tiles whose pictures are not on the phone asks for more
bytes than a 4-core phone has workers. The ordered lane's next command
then queues in the pool behind the downloads that did not get a
worker. It runs only once enough downloads have answered to free a
worker past them: the third, with six pictures on four cores. That
command can be a keystroke, a pin or `Background`, and the wait can be
a picture's whole bound, 2 minutes.

# Context

Found in `F151`'s review; written on its branch as a known cost in
`core/doc/architecture/bindings.md` ("A parked command holds one of
frb's pool workers until the network answers"). Read on
`feat/F151-park-the-record-pass` (tip `2e0e72f8`; prepared against
`e73c8372`, to be re-read at F151's landed sha).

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

## The shape (preparation, 2026-09-26; the maintainer may veto)

`dispatch` becomes an async frb function that awaits the actor's
reply on a oneshot, so a parked command holds no thread. Read in frb
2.13.0: a `pub async fn` is generated as `wrap_async` and spawned on
the default handler's own tokio runtime, which already exists. So
there is no hand-written handler, no new dependency and no new
thread. The lane in `BridgeCoreClient` still orders, because spawn
order is not poll order. `30-plan.md` has the options table. The
fallback if vetoed is a cap on off-lane sends in `BridgeCoreClient`.
It leaves pictures filling in batches, and the cap would be a number
guessed from Dart for a pool the core owns.

`B137`: with `dispatch` off the pool, a one-worker frb pool no longer
orders `start()` against `dispatch`, and it would no longer make this
worse either. Its preparation re-reads option (d).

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

- A binding test sets up more parked commands than the executor
  running the dispatches has threads. A lane command (a keystroke) is
  answered while none of them has been answered, and each parked one
  is answered with its own reply once its call is released. The log
  records that the same scenario over F151's blocking dispatch does
  not answer the keystroke.
- The generated `dispatch` is `wrap_async`. `BridgeCoreClient`'s lane
  and its tests are unchanged.
- `bindings.md` says what now keeps a parked command from holding a
  thread, and its layer-2 reading names the async runtime. No "leave
  no worker" remains, and no comment in `mobile/lib/core/` says
  `dispatch` runs on a pool worker.
- The core gate, the binding package's gate and the mobile gate are
  clean (`30-plan.md`, Definition of done).
- On the next APK batch: a fresh device with a note of eight or more
  pictures, a throttled link, and typing in another note meanwhile.
  Every keystroke shows at once.

# Evidence

- `F151`'s `50-result.md`, "Findings to file", `frb_pool_workers`
- `core/doc/architecture/bindings.md:522-539, 577-585`,
  `core/bindings/flutter/src/api.rs:72-77`,
  `mobile/lib/core/bridge_core_client.dart:96-120`,
  `core/crates/keepclone-sync/src/ports.rs:92` (all on F151's branch)
- Depends on `F151`: the off-lane send and the doc exist only there
- frb 2.13.0 (vendored): `thread_pool/io.rs`,
  `for_generated/boilerplate.rs:209-223` (the default handler),
  `handler/implementation/executor.rs` (`execute_normal` on the pool,
  `execute_async` on the runtime), `rust_async/io.rs`
  (`SimpleAsyncRuntime`, a tokio multi-thread runtime),
  `handler/handler.rs:91-93` (the future must be `Send`); threadpool
  1.8.1 `src/lib.rs:687-691` (`num_cpus` workers)
