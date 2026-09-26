# B169 log

## Base

```yaml
branch: fix/B169-parked-downloads-outnumber-the-pool
base:   38031365 (main; F151 landed)
tip:    0607bb0f
```

## Baseline (before the first edit)

```yaml
cargo fmt --check:            clean
cargo test --no-fail-fast:    1383 passed, 0 failed, 53 ignored
                              (keepclone-flutter lib: 12)
wrap_async dispatch count:    0   (dispatch is wrap_normal, frb_generated.rs:276)
reply.recv() in actor.rs:     1   (line 141)
"leave no worker|holds one of frb's pool workers": bindings.md 577, 581
"pool worker" in bridge_core_client.dart: line 18
mobile fvm flutter analyze:   No issues found
mobile fvm flutter test:      1608 passed
```

## The plan re-read against F151's landed code (38031365)

No difference that changes the plan. api.rs `dispatch` is at 72-77 as
written; actor.rs `Actor::dispatch` blocks on std mpsc `reply.recv()`
(130-142) and the module `dispatch` clones the actor out of the slot
(197-206); `Envelope::Dispatch.answer` and `Serving.replies` hold std
`Sender<Reply>`. bindings.md's paragraphs sit at 511-590 (plan: 522-539,
577-585 on F151's branch, the same text). bridge_core_client.dart
96-120 as described; the class comment names the pool at line 18.
frb 2.13.0 as vendored: `wrap_async` at handler.rs:114-133,
`execute_async` at executor.rs:104-137, `SimpleAsyncRuntime::default`
a tokio `Runtime::new()` at rust_async/io.rs:17-23.

## Decisions

- Shape (b): `dispatch` is a `pub async fn` awaiting a tokio oneshot,
  run by frb's `wrap_async` on its existing runtime; no handler, no
  dependency, no concurrency limit; `start()` and the re-subscribe stay
  blocking; `BridgeCoreClient`'s lane code and tests untouched.
  Source: the lead, confirming the plan's default; open to the
  maintainer's veto at accept.

## The red test, and the blocking scenario

`a_keystroke_is_answered_while_more_downloads_park_than_threads`
(actor.rs): four `AttachmentBytes` dispatched as tasks on a two-worker
tokio multi-thread runtime (`Executor`, standing in for frb's), then a
keystroke on the same runtime. The test was written first and run
against the base's blocking `Actor::dispatch`, the only difference
being the `.await` the async signature later needed:

```text
test actor::tests::a_keystroke_is_answered_while_more_downloads_park_than_threads ... FAILED
assertion `left == right` failed: the keystroke waited
  left: None
  right: Some(Done)
test result: FAILED. 12 passed; 1 failed; ... finished in 10.00s
```

Only two downloads (one per worker) reached the actor; the other two
and the keystroke queued behind them. That is the blocking scenario the
acceptance criterion asks the log to record; the red form cannot stay
as a test, since the signature changed. After the change: 13 passed,
0.46 s.

The `Executor` shuts its runtime down with `shutdown_background`, so a
regression that blocks a worker fails the test rather than hanging it
at drop.

## Deviations

- The stand-in's `Held` gained `Download(u8)` and `parked` became a
  count (`parked_within`), replacing `wait_until`: the plan's "the
  stand-in parks more than one command at once". `a_parked_command_…`
  now asserts one parked rather than waiting on a flag.
- bindings.md: the sentence quoting "about one run in three, and no
  pair applied out of order in six thousand edits" was measured over
  the pool, which dispatch no longer uses, so the numbers went; the
  claim that the race exists stays, by the reading. The "one-worker
  frb handler would keep the order" sentence was rewritten: a
  one-worker thread pool no longer orders `dispatch`.
- Cargo.toml untouched: the test's `new_multi_thread` needs tokio's
  `rt-multi-thread`, which frb's default `rust-async` feature turns on
  for this crate already (frb 2.13.0 Cargo.toml, non-wasm tokio
  dependency).

## Gate (tip)

```yaml
cargo fmt --check:                       clean
cargo clippy --all-targets -D warnings:  clean
cargo test --no-fail-fast:               1384 passed, 0 failed, 53 ignored
cargo ndk -t x86_64 clippy -p keepclone-flutter -D warnings: clean
codegen, second run:                     moved nothing (diff stat unchanged)
collision check:                         prints nothing
wrap_async dispatch count:               1
reply.recv() in actor.rs:                nothing
"leave no worker|holds one of frb's pool workers": nothing
"pool worker" in bridge_core_client.dart: nothing
cargo build -p keepclone-flutter:        ok
package fvm flutter test:                18 passed, 1 failed (pre-existing, below)
package fvm flutter analyze / format:    clean / 0 changed
mobile tool/measure core_version_test:   passed
mobile tool/measure (whole root):        4 passed, 1 failed (no second-device binary)
mobile fvm dart format / analyze / test: 0 changed / clean / 1608 passed
cairn arch check:                        10 notices, no findings (as at base)
```

- The package test's failure is not this change's:
  `storage a meta row survives closing and reopening the file` expects
  `migrate()` to answer `_schemaVersion = 5` and gets 8; storage has had
  eight migrations since before 38031365 and nothing here touches it
  (not re-run at the base: the diff touches neither storage nor the
  test).
  Run with `KEEPCLONE_CORE_LIB` naming the shared target's library.
- The whole `tool/measure` root ran against the machine-wide backend
  that was up: dispatch through the generated async Dart enrolled,
  answered 200 keystrokes, a burst of 1000 unawaited edits
  (0 refused, 0 out of order, text as spelled), keystrokes during an
  8 MiB upload and a 500-note push. It failed only where it needs the
  release `second_device` example, which is not built on this target.

Review (d3a18e5d): accept, doc nits only. The lead rebased onto 63da9fb5
(U016), joined two orphan lines in bindings.md and added the re-subscribe
exception (T052) to its parked-command paragraph; tip 0607bb0f.
