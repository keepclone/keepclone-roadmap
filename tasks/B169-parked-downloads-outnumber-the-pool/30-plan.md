# Plan: B169

## For the lead: one shape, taken as the default, vetoable

```yaml
default:  (b) dispatch becomes an async frb function; a parked command
          holds no thread. frb 2.13's default handler already has the
          async runtime and runs `pub async fn` on it: no hand-written
          handler, no new dependency, no new thread
veto_to:  (a) a cap on off-lane sends in BridgeCoreClient
why_not_a_fork: (b) is what the old Dart client had (a download was a
          future and held nothing) and what ADR-0038 already says ("a
          picture's bytes ... answered outside the ordered lane, so
          nothing in that lane waits behind it"); (a) keeps a wait the
          person can see, and has to guess a number the core owns
```

Re-read this plan against F151's landed sha before the first edit:
it was written against `feat/F151-park-the-record-pass` at `e73c8372`.

## Analysis

### The mechanism

```text
SD  F151's tip on a 4-core phone: six tiles whose pictures are not here,
    then a keystroke. The pool is threadpool::ThreadPool::default(),
    num_cpus workers, one FIFO queue.

 Dart (lane / beside)   frb pool: w1 w2 w3 w4 + queue    actor        server
  bytes t1..t6 -------> w1..w4 run t1..t4: post,         park t1..t4 -> GET x4
                        then block on reply.recv()                   (slow)
                        queue: [t5 t6]
  Edit (a keystroke) -> queue: [t5 t6 Edit]
                        t1 answers -> w1 takes t5, blocks again
                        t2 answers -> w2 takes t6, blocks again
                        t3 answers -> w3 takes Edit -> served in ms
  <- Edited ----------- after the THIRD download has answered
  every later keystroke waits in the Dart lane behind this one
```

```yaml
N:            num_cpus::get() (threadpool 1.8.1 src/lib.rs:687-691,
              via SimpleThreadPool's Default, flutter_rust_bridge 2.13.0
              src/thread_pool/io.rs, boilerplate.rs:209-223)
the_hold:     api.rs `dispatch` is a plain fn -> wrap_normal ->
              execute_normal -> thread_pool.execute (executor.rs);
              actor.rs Actor::dispatch blocks on std mpsc `reply.recv()`
              until the parked command is answered
what_a_keystroke_waits: with P downloads handed over before it and N
              workers, until P - N + 1 of them have answered; on a
              stalled link that is the picture bound, 120 s
              (keepclone-sync ports.rs:92), and tiles drawn meanwhile
              queue ahead of the next lane command again
who_parks:    Devices, RevokeDevice, AttachmentBytes (application/
              calls.rs serve; BridgeCoreClient._answeredByItsCall).
              SyncPass and TransferPass answer Accepted: no hold
how_many:     BlobImage._decoded asks per tile, unbounded; an 8-core
              phone needs nine pictures not on the device, one screen
              of a photo-note grid
```

### What frb 2.13 already offers (read, not guessed)

```yaml
async_fn:     `pub async fn` in api.rs is generated as wrap_async ->
              SimpleExecutor::execute_async -> async_runtime.spawn
              (executor.rs); feature `rust-async` is in frb's default
              set and the binding's Cargo.toml keeps the defaults
the_runtime:  DefaultHandler::new_simple builds SimpleExecutor with
              SimpleAsyncRuntime::default(), a tokio multi-thread
              Runtime::new() (rust_async/io.rs). It exists today, idle:
              (b) adds no thread and no handler
bound:        the future must be Send (TaskRetFutTrait, handler.rs:91-93
              on non-wasm), so a std MutexGuard held across the await
              does not compile
order:        spawn order is not poll order on a multi-thread runtime,
              so layer 2 stays unordered; BridgeCoreClient's lane is
              what orders, as now
```

### The options, from the person's side

| | What the person sees | For | Against |
|---|---|---|---|
| **(a)** cap off-lane sends at N-1 in `BridgeCoreClient`, queue the rest in Dart | typing never stalls; on a slow link pictures fill in batches of N-1, a picture behind a stalled one waits its whole bound before it even starts | Dart only; no regeneration | N is guessed: `Platform.numberOfProcessors` is online cores (sysconf), `num_cpus` reads affinity at pool creation, and Android hot-plugs cores; a guess too high brings the stall back. A queued request dies with the isolate (acceptable: the next draw asks again). Treats the symptom; every command F152 parks needs the same list |
| **(b)** `dispatch` async; the actor answers on a tokio oneshot | typing never stalls; every tile downloads at once, as the old client's did | removes the cause for every parked command, F152's included; frb's own mode; ADR-0038's lane sentence becomes true on the phone | a core change and a regeneration: api.rs and the generated halves are a serial merge point (bindings.md), so it lands alone |
| **(c)** a larger pool | typing stalls later, on a longer list | one number | a hand-written handler for it; moves the limit, keeps it |
| **(d)** AttachmentBytes answers Accepted + an event with the bytes | as (b) for pictures only | no binding change | the message set changes on both bindings; megabytes on a broadcast stream every listener receives; a tile correlates by hash; Devices and RevokeDevice keep the hold |

Take **(b)**. (a) has one thing (b) lacks, a ceiling on concurrent
downloads, but the old client had none either, and the ceiling (a)
gives is set by the thread count, not by the network.

### What stays as it is

```yaml
BridgeCoreClient: the lane, _answeredByItsCall and send are unchanged;
  only its class comment names the pool
the actor loop: events pushed before the answer is sent; a parked
  command's reply kept by its parked id; resubscribe and start stay
  blocking (start is not dispatch; B137, T052)
```

## Implementation Strategy

1. `Actor::dispatch` becomes `async`: it posts the envelope as now and
   awaits a `tokio::sync::oneshot` (the `sync` feature is declared).
   `Envelope::Dispatch.answer` and `Serving.replies` hold the oneshot
   sender; a dropped sender is `CoreUnavailable::stopped()`, as a
   dropped mpsc sender is now.
2. `actor::dispatch` and `api::dispatch` become `async`; the slot's
   guard is dropped before the await (the Send bound enforces it).
3. Regenerate. The Dart signature stays `Future<Reply> dispatch(...)`;
   the generated Rust switches `dispatch` to `wrap_async`.
4. Documentation says what holds now; the "leave no worker" paragraph
   goes.

Rejected on the way: making only the parked commands async (a second
entry point, `dispatch_parked`): two paths into the actor for one
contract, and the lane gains nothing from holding a worker.

## Files to Modify

```yaml
core/bindings/flutter/src/actor.rs: Actor::dispatch and dispatch async
  over a oneshot; replies map's sender type; the module comment if it
  names the blocking wait; test helpers that dispatch in the background
  drive the future; the new test (below); the stand-in parks more than
  one command at once
core/bindings/flutter/src/api.rs: `pub async fn dispatch`; its doc says
  a parked command holds no thread while it waits
core/bindings/flutter/src/frb_generated.rs: regenerated
mobile/packages/keepclone_core/lib/src/rust/**: regenerated, if moved
core/doc/architecture/bindings.md: "Two dispatch calls are not ordered
  by frb" layer 2 (the async runtime, still unordered) and layer 3; the
  parked-worker paragraph replaced by what prevents it; the one-worker
  handler sentence and "It does not order start()" re-read, since
  dispatch is no longer a pool job
mobile/lib/core/bridge_core_client.dart: class comment only ("runs each
  dispatch on its own pool worker")
```

## Task Checklist

1. Re-read api.rs, actor.rs, bindings.md and bridge_core_client.dart at
   F151's landed sha; a difference from the Analysis is a re-plan.
2. Write the test first. Claim: on an executor with fewer threads than
   parked commands, a lane command is answered while none of more
   parked commands than threads has been answered, and each parked
   one is answered with its own reply once its call is released. Log
   that the same scenario over F151's blocking dispatch does not
   answer the lane command (it cannot be kept as a test: the signature
   changes).
3. Steps 1-2 of the Strategy; `cargo test -p keepclone-flutter` green,
   every existing actor test included (events before the answer, a
   parked command answered when its call comes back, a cancelled
   pass's call dropped).
4. Regenerate; the collision check; confirm `dispatch` is
   `wrap_async` and nothing else moved but its wire.
5. Host bridge: build the debug library and run the package's test and
   `tool/measure` (version only); a dispatch still answers through the
   generated Dart.
6. Documentation (Files to Modify); the bridge_core_client comment.
7. The gates below.
8. `50-result.md` Findings: B137's option (d) premise changes (below).

## Tests

```yaml
core (actor.rs, the stand-in): the claim in checklist step 2; existing
  tests adapted, none removed
mobile: none new. core_client_test's "nothing after it waits for its
  answer" already pins the Dart side and does not change. A cap test on
  the fakes belongs to (a) only
emulator, the next APK batch (lead's): a fresh install signed in to an
  account with a note of eight or more pictures, so none is on the
  device; the emulator's network throttled (GPRS, or a proxy that holds
  blob responses); open the list, and while the tiles are still grey
  open another note and type. Pass: every keystroke shows at once;
  tiles fill in as they arrive, not in batches
```

## Boundaries

```yaml
- B130's lane: BridgeCoreClient.send, its ordering and its tests are
  not changed; this task changes a comment there, nothing else
- no persistent queue, and no queue in Dart (design note 2026-09-26,
  "never")
- the core's crates (keepclone-core, keepclone-sync) are not touched:
  which commands park, and how, is F151's and stays as it landed
- the actor loop's order: events pushed, then the answer sent; a
  parked command's reply delivered by its parked id; unchanged
- start() and resubscribe stay blocking: ordering start() is B137's,
  the lock across the re-subscribe is T052's
- no concurrency limit on downloads is added here (the old client had
  none); a finding if the emulator step shows one is needed
- api.rs and the generated halves land alone (bindings.md, "a serial
  merge point"): not in one commit with F152 or another regeneration
```

## Definition of done

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo ndk -t x86_64 clippy -p keepclone-flutter -- -D warnings
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate   # a second run moves nothing
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate 2>&1 | grep 'randomly pick one' | perl -ne 'my ($k) = /\(key="([^"]+)"/; my %n; $n{$1} = 1 while /"name":"([^"]+)"/g; print "$k\n" if keys %n > 1'   # prints nothing
grep -c 'wrap_async.*debug_name: "dispatch"' core/bindings/flutter/src/frb_generated.rs   # 1
grep -n "reply.recv()" core/bindings/flutter/src/actor.rs          # nothing
grep -n "leave no worker\|holds one of frb's pool workers" core/doc/architecture/bindings.md   # nothing
grep -n "pool worker" mobile/lib/core/bridge_core_client.dart      # nothing
cd core && cargo build -p keepclone-flutter
cd mobile/packages/keepclone_core && fvm flutter test
cd mobile/packages/keepclone_core && fvm flutter analyze
cd mobile/packages/keepclone_core && fvm dart format .
cd mobile && fvm flutter test tool/measure                         # the version, over the debug library
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

## Risks

```yaml
- the tokio multi-thread runtime frb builds is not the actor's
  current-thread one; a oneshot crosses runtimes, which tokio allows.
  A panic "no reactor running" in the dispatch path would show it
- T052: actor_slot()'s std Mutex is locked inside the async dispatch;
  while a re-subscribe holds it, a tokio worker blocks on it rather
  than a pool worker. No worse than now, and T052's to remove
- B137: with dispatch off the pool, B137's option (d), a one-worker
  frb pool, no longer orders start() against dispatch; B137's preparer
  re-reads it (Findings)
- unbounded concurrent downloads: a long list scrolled fast parks
  every picture it drew, as it does in the actor today, but now all go
  out at once where the pool used to meter them. The emulator step is
  what would show a cost; a limit belongs in the core, not the bridge
- the generator writes more than the dispatch wire (a version stamp,
  a hash): a regeneration diff wider than dispatch is read, not waved
  through
```
