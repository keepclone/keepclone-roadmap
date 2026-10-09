# B137 — result

Branch `fix/B137-missing-status-and-notices-on-reconnect`, cut from
40764c99. Tip: `eb990918f68f589afa40864b19e006759f2b2a23`.

Under a lead. The lead took over: the status changes (`roady task
ready`, `start`; `review` is not run here), the store commit (this file
and the log stay uncommitted), and the commit in keepclone, with
permission for this branch only.

## Commit

Two commits on the branch:

```text
19920815 fix(mobile): send nothing to the core before it has started or re-subscribed
         ... Closes B137
eb990918 doc(core): say the shell orders start() and that its refusal is thrown
         ... Part of B137.
```

## Summary

`start()` is a job on frb's thread pool and `dispatch` a task on its
runtime, and the shell sent `Command.start` without waiting for
`start()`. Now `#[frb(stream_dart_await)]` on `start` makes the Dart
call `Future<Stream<CoreEvent>>`. That future answers once
`actor::start` has returned: the new sink installed, or the slot filled.
`BridgeCoreClient` starts its lane from that future, so no command (the
three beside the lane included) reaches the bindings before it.
`BridgeCoreClient.starting` stays synchronous, and `events` exists at
once. It is fed from the stream once the future answers. A failed
`start()` is handled: it is logged at `WARNING`, `events` closes with no
error, and each command after it throws what `dispatch` answers
(`NotStarted`). Where to look: `bridge_core_client.dart`'s constructor.

Folded in: the `WARNING` log line for a failed start. Before, the
uncaught async error was the only trace of the start's own reason. With
that error now handled, the log is the only place the reason reaches.

## Acceptance Criteria

1. **No command reaches the bindings before `start()` has answered,
   on a cold start and on a re-subscribe.**
   `test/core/core_client_test.dart`, group "no command reaches the core
   before start() has answered". It has three tests: a cold start, a
   re-subscribe (a second client over the same bindings while the first
   has already answered), and the three commands beside the lane. Each
   holds `start()`'s answer and reads what reached the bindings before
   giving it. The client at 4c3c7f6b does not compile against a `Future`
   seam. So the failing run is this client with its one line put back as
   it was there, `_lastAnswered = Future.value()`: all three fail
   (`B137-mutation-old-lane.txt`): "Expected: an empty iterable /
   Actual: [1]" twice, and "Expected: [1] / Actual: [1, 1]". The same
   run also fails the start-failure test (no log line).
2. **On a re-subscribe through the real bindings, the first
   `Command.start`'s events reach the new stream.**
   `tool/measure`, "a second start re-subscribes and closes the first
   stream", passed in a full run of the root (5 of 5,
   `B137-measure-2.txt`). It ran over the release library, against a
   backend of this task's own on :8137. The race at the base: the base's
   Dart over the same library (`frb_generated.rs` is byte-identical) ran
   this test 3 times and passed 3 of 3 (`B137-measure-base-{1,2,3}.txt`).
   The race was not forced, per V5; the log says why.
3. **A failed `start()` leaves no uncaught async error and no error on
   `events`, and commands after it still throw `CoreUnavailable`.**
   It is the rewritten "a core that will not start ..." test, run in
   `runZonedGuarded`. It checks: nothing unhandled, nothing seen,
   `events` closed, the command threw `CoreUnavailable(notStarted)`, and
   the warning was logged. Mutations: dropping the lane's `onError`
   fails it with "unhandled: [Instance of 'CoreUnavailable']"
   (`B137-mutation-no-onerror.txt`). Building `events` from `started`
   without `catchError` fails it the same way
   (`B137-mutation-error-on-events.txt`).
4. **`bindings.md` and the Dart doc comments say what is ordered.**
   - "It does not order `start()`" is now "The shell hands over no
     command before `start()` has answered".
   - The section "`start()` answers a `Stream`, and the error is its
     first event" is now "`start()` answers a `Future` of its `Stream`,
     and throws its refusal". It says how the refusal arrived before:
     on the unawaited future, uncaught.
   - The "untested by design" sentence about a `send()` racing the
     first `start()` is now a paragraph of its own. It names
     `a_command_before_the_first_start_is_core_unavailable` and says
     the shell makes no such call.
   - The T052 sentence in "A parked command holds no thread" says that
     only a dispatch the previous isolate handed over can block on the
     lock.
   - Doc comments now say the same in five places: `api.rs` `start`,
     `CoreBindings.start`, `BridgeCoreClient` with its `starting` and
     `send`, the start-refusal handler that replaced
     `_theVerdictOnStart`, and `CoreClient.events`.
   - A grep for `handleError`, `_theVerdictOnStart`, "error on that
     stream" and `Stream<CoreEvent> start` over `mobile/` and the docs
     finds nothing.
5. **The bindings are regenerated, only `start`'s generated code
   changes, and both gates are clean.**
   - Regenerated twice. The md5 sums after the first and second runs
     are identical. Against the base, `api.dart` and
     `frb_generated.dart` changed and `frb_generated.rs` did not
     (`90ff1f28...` before and after).
   - `git diff` of the generated Dart: `start`'s signature, its doc
     comment, and `unawaited(...)` becoming `await ...` in an `async`
     body. Nothing else changed.
   - The "randomly pick one" row reports 4 collisions, and its perl
     line prints nothing.
   - The gates are listed under Tests.

## Changes

```yaml
core/bindings/flutter/src/api.rs:
  '#[frb(stream_dart_await)]' on start; its doc comment says when the
  Dart future answers and that the shell's order rests on it
mobile/packages/keepclone_core/lib/src/rust/api.dart,
mobile/packages/keepclone_core/lib/src/rust/frb_generated.dart:
  regenerated; start answers Future<Stream<CoreEvent>> and awaits the call
mobile/lib/core/core_bindings.dart:
  CoreBindings.start and GeneratedCoreBindings.start answer the Future
mobile/lib/core/bridge_core_client.dart:
  takes start()'s future; the lane starts from it; events is fed from
  the stream once it answers; a failed start is logged, closes events,
  and leaves the lane going
mobile/lib/core/core_client.dart:
  events' doc comment: a start that failed closes it
mobile/test/core/core_client_test.dart:
  both fakes answer a Future (the held one can hold it); four new tests;
  the start-failure test rewritten for the Future; the lane tests build
  the client over a start that has answered (mechanical)
core/doc/architecture/bindings.md:
  the sections named under criterion 4
```

## Tests

All output is under
`/tmp/claude-1000/{keepclone}-agent1/48355f8a-3b6e-4d49-935b-c5a81e780aca/scratchpad/`.

| Check | Result | Output |
| --- | --- | --- |
| `flutter_rust_bridge_codegen generate`, two runs | exit 0 both times; md5 identical; only `start` changed | `B137-generate-1.txt`, `B137-generate-2.txt` |
| "randomly pick one" row | 4 reported, perl line prints nothing | over `B137-generate-2.txt` |
| `cargo fmt --check` | clean | `B137-cargo-fmt.txt` |
| `cargo clippy --all-targets -- -D warnings` | clean | `B137-clippy.txt` |
| `cargo test --no-fail-fast` | 1571 passed, 0 failed, 55 ignored (the same as main) | `B137-cargo-test.txt` |
| `cargo build -p keepclone-flutter` | exit 0 | `B137-build-flutter.txt` |
| package `fvm flutter test` | +19 all passed | `B137-package-test.txt` |
| package `fvm flutter analyze`, `fvm dart format .` | no issues; 0 changed | `B137-package-analyze.txt`, `B137-package-format.txt` |
| `fvm dart format .` (mobile) | 221 files, 0 changed | `B137-format-2.txt` |
| `fvm flutter analyze` (mobile) | No issues found | `B137-analyze.txt` |
| `fvm flutter test` (mobile) | +1875 all passed (4 new) | `B137-flutter-test.txt` |
| `fvm flutter test tool/measure`, release lib, private stack | +5 all passed | `B137-measure-2.txt` |
| import gate, three greps | 1, 0, 1 | run inline |
| `cairn adr check`, `cairn arch check` | no findings, no findings | `B137-adr-check.txt`, `B137-arch-check.txt` |
| T115's three `awk` lines | print nothing | run inline |

`B137-measure.txt` is a first `tool/measure` run that failed. It ran
over a stale release library, and the log says why. The cargo test
`a_tick_costs_the_same_late_in_a_session` passed in the full run.

## Device check

Not run: this session has no phone or emulator. The two steps are open
for the next APK batch. The race cannot be forced on a phone, so the
phone shows no regression, not the fix:

- Debug build on a phone: cold start, then a hot restart. Each time
  the first screen draws its phase, and the status line appears
  without a sync or an edit.
- Android 11 or below (or the emulator at API 30): open the app, back
  at the root, open it again. The status line appears, and a pending
  copy review, if one is waiting, is offered again.

## Documentation

`core/doc/architecture/bindings.md` is updated as under criterion 4.
`mobile/doc/architecture.md` ("the answer to it is another `start()`")
and `mobile/doc/slices/core/core.md` are still true and were left
alone. No ADR changed.

## Follow-up

- B049's context still says the start's refusal arrives on the stream.
  After this task it is the future's error, handled by the client and
  logged. Its preparer re-reads it, as the description says.
- Noticed: `doc/toolbox.md`'s `tool/measure` row lists the two
  `--release` builds as separate lines. Running only the `--examples`
  line leaves the cdylib stale, and nothing says so until frb's decoder
  panics.
