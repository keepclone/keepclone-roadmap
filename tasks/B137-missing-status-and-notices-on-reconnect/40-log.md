- 2026-10-09 lead: readied after reading the veto table, Boundaries and Definition of done. V1 to V6 are the lead's defaults, not reviewed. Lands in the message slot after B183 (both regenerate the bindings).

## Execution, 2026-10-09

The lead's decisions, as the lead's: V1 to V6 stand as written. This
task holds the message slot: regenerate twice, compare md5, run the
"randomly pick one" row, never edit or merge a generated file by hand.
`tool/measure` runs on a stack of the executor's own, never on the
shared `:8080` one. No message change, no migration, no ADR edit. The
branch is cut from 40764c99 (main, with B183, T115, B187), not from
`main` by name; the lead ran `roady task ready` and `start`, and takes
`roady task review` and the store commit.

The brief named `mobile/doc/architecture/bindings.md`; there is no such
file. The page is `core/doc/architecture/bindings.md`, read in full.

Assumptions, checked at 40764c99:

- held: `bindings.start` is called in `bridge_core_client.dart` alone;
  `CoreBindings` is implemented by `GeneratedCoreBindings` and the two
  fakes in `test/core/core_client_test.dart` alone (grep over
  `mobile/lib`, `mobile/test`, `mobile/tool`). `tool/measure` builds
  clients through `BridgeCoreClient.starting` only.
- held: `actor::start` (`actor.rs:189-202`) returns `Ok` only after
  `resubscribe` has had its answer from the loop, or after the slot is
  filled with a spawned actor whose database opened.
- held: frb is 2.13.0 on all three sides (codegen `--version`,
  `Cargo.toml` `=2.13.0`, `pubspec.yaml` `2.13.0`), and
  `api_impl_body.rs:60-68` in the registry copy reads as the plan says.
  `stream_dart_await` takes effect only with `dart_async`, which `start`
  has by the generator's default (`real/mod.rs:230`).
- held: B183 (f350cebc) did not touch `api.rs`, `core_bindings.dart` or
  `bridge_core_client.dart` (`git show --stat`); it regenerated
  `frb_generated.rs` and the Dart, which this branch regenerates over.
- held: nothing in `mobile/lib` listens to `CoreClient.events` with an
  `onError`; only `tool/measure`'s re-subscribe test does, to assert it
  stays empty.

Risk "events built from a future could drop events": closed by reading
`RustStreamSink` (flutter_rust_bridge 2.13.0, `stream_sink.dart`): the
stream is `listenAndBuffer()`ed from the moment the sink is serialised,
before the call returns, so nothing raised before the first listener is
lost.

Folded in (one line in the result): a failed `start()` is now logged
once, at `WARNING`, by `BridgeCoreClient`. Before, its only trace was
the uncaught async error this task removes; without the line the start's
own reason (`CannotOpen` and its message) would reach nothing, since
every command then throws `NotStarted` (B049's subject, unchanged).

The test that must fail at 4c3c7f6b: the client at 4c3c7f6b does not
compile against a seam whose `start` answers a `Future`, so the failing
run is the new tests over the new client with one line put back as it
was there, `_lastAnswered = Future.value()` (the lane starting at
once). Four tests fail; the output is in the result.

The real-bridge race at the base (V5: not forced). The base's Dart
(40764c99, the same client as 4c3c7f6b) was run over this branch's
release library, which is valid because `frb_generated.rs` is
byte-identical on both: `tool/measure`'s re-subscribe test alone, three
times, on the private stack. 3 of 3 passed: `start()` won each time, so
the race did not show. What forces it is frb's scheduling, which no
test here controls; the ordering now lives in the client, where a fake
holds it.

Dead end, my own: the first `tool/measure` run panicked in frb's SSE
decoder (`sse.rs:129`, `left: 8, right: 12`) on the first `dispatch`
after `Command.start`. The release `.so` was from 2026-09-27: `cargo
build --release -p keepclone-flutter --examples` builds the examples
and does not relink the cdylib; the toolbox row runs the line without
`--examples` first, which I had skipped. With it, 5 of 5 passed.

The stack: `keepclone-b137` (compose project names are lowercase, so
not `keepclone-B137`), ports 8137 and 9137, taken down with `down -v`
afterwards; no container or volume of it is left.
