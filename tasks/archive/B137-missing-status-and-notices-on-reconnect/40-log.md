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

## Review round 1, 2026-10-09

Reviewer under the lead, fresh context, own worktree detached at
`8b1c660e`; base `40764c99` (main's tip). Outputs in the reviewer's
scratchpad, prefixed `B137-review-`.

```yaml
criteria:
  - criterion: AC1, no command before start() answered, cold start and
      re-subscribe; a shell test that fails at 4c3c7f6b
    shown: yes
    by: bridge_core_client.dart is identical at 4c3c7f6b and 40764c99,
      so the old lane put back is the old client. Lane started at once
      (Future.value(), logging kept) -> the three tests of "no command
      reaches the core before start() has answered" fail ("Expected: an
      empty iterable / Actual: [1]" twice, "Expected: [1] / Actual:
      [1, 1]"). The literal "at 4c3c7f6b" cannot compile against a
      Future seam; the result says so plainly
  - criterion: AC2, the first Command.start's events reach the new
      stream through the real bindings; the base race is logged
    shown: yes
    by: own stack keepclone-b137r (:8237), fresh release .so and
      second_device; tool/measure +5 all passed, the re-subscribe test
      among them (it checks phaseChanged(noAccount) on the new stream,
      the old one closed, no error). V5's 3-of-3 at the base is in the
      log and stated as "not forced"
  - criterion: AC3, a failed start leaves nothing uncaught, no error on
      events, commands still throw CoreUnavailable
    shown: yes
    by: onError dropped -> the start-failure test fails ("unhandled:
      [CoreUnavailable]"); catchError dropped from events -> same test
      fails the same way
  - criterion: AC4, bindings.md and the Dart doc comments say what is
      ordered
    shown: yes
    by: read against frb 2.13.0: api_impl_body.rs:60-68 reads as cited;
      RustStreamSink sets up the port in callFfi and listenAndBuffer()s
      it; frb_generated.rs blob 412094d4 at base and tip. No "used to"
      narration; B049 is the only task still citing the stream's error
  - criterion: AC5, regenerated, only start changes, gates clean
    shown: yes
    by: generated twice; md5 lists of tip, run 1 and run 2 identical;
      git status clean; 4 collisions, perl line prints nothing
mutations:
  lane_started_at_once: 3 tests of the new group fail
  onError_dropped: the start-failure test fails
  refusal_on_events: the start-failure test fails
  asBroadcastStream_removed: "every listener attached before it
    answered" fails ("Stream has already been listened to")
  beside_lane_dispatched_at_once (own): "a command answered by its own
    call waits for it as well" and the attach-then-bytes test fail
gate:
  cargo fmt --check: clean
  cargo clippy --all-targets -D warnings: clean
  cargo test --no-fail-fast: 1571 passed, 0 failed, 55 ignored
  cargo build -p keepclone-flutter: exit 0
  package fvm flutter test: +19 (KEEPCLONE_CORE_LIB set to the shared
    target; the default relative path has no library in a worktree)
  mobile dart format: 221 files, 0 changed
  mobile flutter analyze: no issues
  mobile flutter test: +1875 all passed
  tool/measure: +5, own stack, taken down with down -v
  cairn adr check / arch check: no findings / no findings
  T115's three awk lines: print nothing
  import grep: 1
boundaries: diff touches api.rs, the generated Dart, core_bindings,
  bridge_core_client, core_client (doc only), the test and bindings.md.
  No main.dart, actor.rs, messages.rs, backend or frontend; dispatch
  still pub async fn; CoreClient's members keep their types
findings:
  - severity: low
    what: 50-result.md "## Device check" summarises the plan's steps and
      drops two things the maintainer needs - "debug build" (a hot
      restart needs one) and "a pending copy review is offered again"
      after back at the root, which is the notice this task is about.
      30-plan.md "## Device check" has the followable form
noticed:
  - CoreClient.events "never carries an error" now holds because the
    Rust side adds none (no add_error in the binding), not because the
    client filters; a Dart decode failure on a mismatched library would
    reach a listener, where handleError used to drop it silently
exit: accept
```
- 2026-10-09 lead: review round 1, exit accept, 1 finding (low, store text only: the result's Device check lost "debug build" and the copy-review step; the lead copied the plan's section into the result), no signal; the reviewer ran every probe but a device, including tool/measure on its own stack. Rebased onto 31194dff (B147; no shared file); the reviewer re-runs every gate on the rebased tip, see below.
- 2026-10-09 reviewer, rebased tip eb990918: range-diff 40764c99..8b1c660e 31194dff..eb990918 both "="; bindings generated twice, md5 tip = run 1 = run 2, tree clean, 4 collisions, perl prints nothing; cargo fmt clean, clippy clean, cargo test 1581 passed 0 failed 55 ignored, build keepclone-flutter exit 0; package test +19; mobile format 221 files 0 changed, analyze no issues, flutter test +1876; adr check and arch check no findings; T115's three awk lines print nothing; import grep 1; tool/measure +5 on own stack keepclone-b137r with a fresh release .so, taken down with down -v. Outputs prefixed B137-review-r2-.
