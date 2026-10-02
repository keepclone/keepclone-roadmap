# B169 result

## Commit

Committed on `fix/B169-parked-downloads-outnumber-the-pool` as
`0607bb0f`, on base `38031365`:

```text
fix(core): let a keystroke through while more pictures download than the phone has cores

The binding's dispatch was a plain frb function, so each call blocked
one of frb's num_cpus pool workers until the actor answered. A command
the core parks on its call -- a device list, a revocation, a picture's
bytes -- held its worker until the network answered, and a screen of
tiles whose pictures were not on the phone parked more than the pool
had. The lane's next command, a keystroke or a pin, then queued behind
them for up to a picture's two-minute bound.

dispatch is now async and awaits a tokio oneshot; frb runs it on the
async runtime its default handler already has, so a parked command is
a future and holds no thread. start() and the re-subscribe stay
blocking, and BridgeCoreClient's lane is unchanged.

Closes B169
```

## Summary

`api::dispatch`, `actor::dispatch` and `Actor::dispatch` are `async`;
the actor answers on a `tokio::sync::oneshot` kept in
`Envelope::Dispatch.answer` and in `Serving.replies` by parked id. The
regenerated Rust wires `dispatch` through `wrap_async`, so frb spawns
it on the tokio multi-thread runtime its default handler already
builds, and a parked command is a pending future, not a blocked pool
worker. The Dart signature is unchanged (`Future<Reply> dispatch`).
The actor loop's order (events, then the answer; a parked reply by its
id), `start()`, the re-subscribe and `BridgeCoreClient`'s lane are as
they were. No limit on concurrent downloads.

## Changes

```yaml
core/bindings/flutter/src/actor.rs:
  Actor::dispatch and dispatch async over a oneshot; the slot's guard
  dropped before the await (the Send bound frb needs). Tests: the new
  a_keystroke_is_answered_while_more_downloads_park_than_threads; the
  stand-in parks downloads (Held::Download) and counts parked commands;
  test helpers drive the dispatch future (awaited, Executor)
core/bindings/flutter/src/api.rs: pub async fn dispatch; its doc says a
  parked command holds no thread
core/bindings/flutter/src/frb_generated.rs: regenerated; dispatch's
  wire only (wrap_normal -> wrap_async)
mobile/packages/keepclone_core/lib/src/rust/api.dart: regenerated; the
  doc comment only
core/doc/architecture/bindings.md: the mailbox paragraph names who
  posts from where and the oneshot across runtimes; "Two dispatch calls
  are not ordered by frb" reads layers 1-3 over wrap_async and frb's
  async runtime; "A parked command holds no thread while it waits"
  replaces the pool-worker paragraph; the one-worker-handler and
  start() sentences re-read
mobile/lib/core/bridge_core_client.dart: class comment only
```

## Tests

```yaml
new: a_keystroke_is_answered_while_more_downloads_park_than_threads —
  four downloads parked on a two-worker runtime; the keystroke answered
  while none has been; each download answered with its own bytes once
  released. Red at the base (keystroke None after 5 s, only two parked),
  green at the tip
core cargo test: 1383 -> 1384 passed, 0 failed, 53 ignored
core fmt, clippy --all-targets, cargo ndk -t x86_64 clippy: clean
codegen: second run moves nothing; collision check prints nothing
package keepclone_core: analyze and format clean; test 18 passed,
  1 failed, pre-existing (Findings)
tool/measure: core_version_test passed; the whole root, against the
  machine-wide backend, drove dispatch through the generated async Dart
  (1000 unawaited edits, 0 out of order) and failed only for want of
  the release second_device example
mobile: format 0 changed, analyze clean, test 1608 passed (as at base)
cairn arch check: notices only, as at base
```

### On the next APK batch (the lead's)

1. Build and install the APK from this tip (`cargo ndk` row first, so
   the library in `jniLibs/` is this one).
2. Sign a fresh install in to an account that has a note with eight or
   more pictures, so none of them is on the device.
3. Throttle the emulator's network (GPRS profile, or a proxy that holds
   blob responses).
4. Open the list; while the picture tiles are still grey, open another
   note and type steadily.
5. Pass: every keystroke shows at once; tiles fill in as each picture
   arrives, not in batches. A fail is a keystroke that shows only after
   a tile fills.

## Documentation

bindings.md as above; bridge_core_client.dart's class comment. The
mobile slice docs name no pool and were left alone.

## Findings to file

```yaml
B137: with dispatch off frb's thread pool, option (d) — a one-worker
  frb pool — no longer orders start() against dispatch: start() is
  wrap_normal on the pool, dispatch wrap_async on the runtime. Its
  preparation should re-read (d); bindings.md now says so.
T052: actor_slot()'s std Mutex is now locked inside the async dispatch;
  while a re-subscribe holds it across its blocking wait, a tokio
  worker of frb's runtime blocks on it instead of a pool worker. No
  worse than before, and still T052's to remove.
package_test_schema_version: mobile/packages/keepclone_core/test/
  crypto_vectors_test.dart pins _schemaVersion = 5; storage migrates to
  8, so "storage a meta row survives closing and reopening the file"
  fails. Pre-existing, outside this task.
downloads_unbounded: every parked download now goes out at once where
  the pool used to meter them; the emulator step is what would show a
  cost. A limit, if needed, belongs in the core.
```

## Follow-up

The findings above; nothing else left undone.

## Device check

```yaml
date:      2026-09-27
by:        the lead's agent
build:     a debug build of main at dcb097b, APK sha256
           49ddb8285e58a70e77deacd39daff07c54d334b9d2cbab5806b97138aeb924b1
device:    emulator-5554, on the machine-wide stack
slow link: eth0 shaped with tc under adb root to 160 kbit/s; `adb emu
           network speed gprs` does not throttle this emulator
frames:    {keepclone}/screenshots/dcb097b
```

- **Steps 1-3: done.** The APK installed; a fresh join of an account
  with notes of 9 and 6 pictures among others, none of them on the
  device (the sync screen counted 19 pictures not on this device); the
  link shaped.
  Frame: `B169-2-nine-pictures.png`.
- **Steps 4-5, type in another note while the tiles are grey: PASS,
  with a finding.** 40 letters at 2 a second all showed at once and in
  order while every tile was grey. The tiles filled one at a time,
  about one every 80 s, not in batches. But the first tile came about
  4 minutes after the join, and for the first minutes the headline read
  "Offline. Your changes are saved on this device." although the device
  was online. This is `downloads_unbounded` above, seen: `B178` bounds
  the downloads, `B149` carries the headline.
  Frames: `B169-typing-while-downloading.mp4`,
  `B169-4-typing-tiles-grey.png`, `B169-5-list-filling-1.png`,
  `B169-5-list-filling-2.png`, `B169-sync-screen-unreachable.png`,
  `B169-5-count-over-time.txt` (the sync screen's count, every 18 s).
