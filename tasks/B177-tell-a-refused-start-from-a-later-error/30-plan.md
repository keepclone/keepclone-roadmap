# Plan: tell a refused start apart from an error after the start

## Open to veto

```yaml
1:
  chosen:   the phase read stays in the try with the start
  rejected: a failed phase read as its own case, logged apart and
            not retried
  why:      the core never refuses Command.phase (session.rs:166);
            only the bridge fails it, which is the CoreUnavailable
            row already. A separate case is a branch nothing reaches
2:
  chosen:   readStatus's comment says the screen whose own read or
            command meets a core that will not answer says so, in
            coreIsGone's words (lib/shared/shared_words.dart)
  rejected: name a new surface, or log the failed read
  why:      true today (notes_list_screen.dart:1013,
            sync_screen.dart:389 and others); a log line is a
            behaviour change outside this task
3:
  chosen:   AC 1 says what changes, without "a test red at dcb097be"
  rejected: keep the red-at-base test in the criterion
  why:      while the mounted guard holds nothing in _settle can
            throw, and build runs in a later frame outside the try;
            no test through the route can be red at main. The
            evidence is the executor's to pick (Risks)
4:
  chosen:   one sentence in mobile/doc/slices/app/app.md saying the
            refused start is the start and its phase read, not the
            draw
  rejected: leave the slice doc alone
  why:      the page describes the refused start; where its catch
            ends is part of that
```

## Analysis

- `mobile/lib/main.dart:229-241`, `_attempt`: one `try` around
  `startSession()`, `phase()` and `if (mounted) _settle(phase)`. The
  `on Object` catch logs `a start was refused` at WARNING and returns
  `StartStop.of(refusal)`; `_startTryingAgainAlone` (198-213) sends the
  start again when that case `triesAgainAlone`, `_tryAgain` (216-225)
  shows the sentence.
- `_settle` (277-286) calls `setState`, then for a move into open
  schedules the kit offer after the frame. Its only synchronous throw
  is `setState` after `dispose`, which the guard prevents.
- Once settling is outside the `try`, an error there leaves `_attempt`
  as a thrown error. Both callers are unawaited from `initState` or a
  button, so it reaches Flutter's uncaught-error reporting (logcat).
  No zone handler feeds the phone's log on purpose (`F154`: framework
  errors can quote widget text), so this is reported, not silent.
- `mobile/test/phase_route_test.dart:858-` already holds "a start that
  lands after the route is gone draws nothing" (no record, two
  commands); it stays as it is.
- `sync_presence.dart:78-83` and `auth.md:22-23` are the two stale
  probe mentions; `grep -rni probe` over `mobile/lib mobile/doc` finds
  only those two at `7a590648`.

## Implementation Strategy

`_attempt` reads the phase inside the `try` into a `final Phase`
declared before it, returns the stop from the catch, and settles after
the `try`, under the same `mounted` guard. The pattern is the one
`readStatus` uses. Rejected: a record or sealed result returned to the
callers (more code, same effect); moving the phase read out (veto 1).

## Files to Modify

```yaml
mobile/lib/main.dart:               _attempt's body only; its doc line
                                    may say the catch covers the start
                                    and the phase read
mobile/test/phase_route_test.dart:  the new claims, inside the group
                                    'a start the core refuses'
mobile/lib/sync/sync_presence.dart: readStatus's doc comment only
mobile/doc/architecture/auth.md:    the SC diagram's Phase_Open column
mobile/doc/slices/app/app.md:       one sentence beside "Each refused
                                    start is logged once"
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Change `_attempt` as the strategy says.
3. Add the tests the claims below name.
4. Show AC 1 with evidence that can fail; see Risks.
5. Fix the `readStatus` comment, the diagram and the `app.md` line.
6. Format, analyze, test.

Claims the tests must prove:

- A phase read that fails after a landed start is logged once as `a
  start was refused` and drawn with the sentence `StartStop.of` gives
  that failure.
- `B048`'s existing claims pass with no edit to their bodies.

## Boundaries

- `lib/start_screen.dart` is not touched: the sentences and
  `StartStop.of` are `B048`'s table, and `B049` rewords it.
- `_startTryingAgainAlone`, `_tryAgain`, `_pauses`, `_settle`,
  `_followed`, `build` and `_described` keep their behaviour: no retry
  count, pause, sentence or log line moves.
- No way off the refused screen (`B176`) and no new reason on it
  (`B049`).
- No zone or `FlutterError.onError` handler: what reaches the phone's
  log is `F154`'s decision.
- `readStatus` keeps its code; only its comment changes.
- Nothing under `lib/core/`, `lib/auth/` or `test/support/`.

## Definition of done

Product checks (`doc/toolbox.md`):

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

Assumptions about the tree:

- `_attempt` is the only `try` in `main.dart` and is called from
  `_startTryingAgainAlone` and `_tryAgain` alone.
- `FakeCoreClient(answering: ...)` can answer `Command.start` and
  throw on `Command.phase`.
- "probe" occurs in `mobile/lib` and `mobile/doc` only at
  `sync_presence.dart:82` and `auth.md:22`.
- No other doc in `mobile/doc` says the start's catch covers the draw.

## Risks

- **AC 1 has no thrower to drive.** While the guard holds, a test
  through the route cannot make settling throw. Evidence that can fail
  is still needed: what would show it is the error a guard-less
  `setState` raises coming out as an uncaught error and not as a
  `PhaseRoute` WARNING with a second start. Record the run in the
  result; do not ship a test seam into `main.dart` for it.
- **Merge order with `B049` and `B176`.** All three edit `main.dart`
  and `phase_route_test.dart`; this task's change is a few lines in
  `_attempt`, so landing it first costs the others the least.
