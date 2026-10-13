# Result — B184

## Commit

Committed on `fix/B184-start-screen-recentres` at `558094d1`, on main
`d7065f1f`, with the maintainer's permission passed on by the lead.

```text
fix(mobile): keep the start and opening screens' lines still as they change

Both screens centred their column, so the slow keystore line, a stop's
sentence and its buttons, and Try again each re-centred it and moved
the spinner, the words and the buttons. They now hang from the top in
the connect screen's shape, and gain the SafeArea and scroll view the
opening screen lacked. The trap is written beside the scroll-view one.

Closes B184
```

Steps the lead took over: `roady task start` and `roady task review`
were not run (the lead commits the store); the commit was made here
on the task branch.

## Summary

The start screen and the opening screen now use the connect screen's
shape: `SafeArea > SingleChildScrollView(padding 24) > Align(topCenter)
> ConstrainedBox(maxWidth 420)`. Their first line — the spinner,
"Opening your account…", or a stop's sentence — is always at the top
of the column, and the slow line and the buttons are added under it
without moving it. No sentence, button or command changed. A trap
section in `mobile/doc/architecture.md` says why. Where to look:
the two `build` methods, the two new test groups, the trap section.

## Acceptance Criteria

All positions on B063's phone view (1080x2400 at 2.625), in dp.

| criterion | evidence | at base (`4a0acbfe` layout) |
|---|---|---|
| Start: spinner and "Starting…" do not move when the slow line appears | `phase_route_test.dart` "the spinner and Starting… do not move when the slow line appears": passes | fails: spinner 417.1 -> 397.1 |
| Start: a stop's sentence starts where the spinner started | "a stop's sentence starts where the spinner started, with Try again" and "…, with no button" (keystoreSilent, deviceFull): pass | fail: 401.1 and 407.1 vs 417.1 |
| Start: after Try again the spinner is back at that place | "after Try again the spinner is drawn where it was first drawn, and where the sentence started": passes | fails on the sentence half: spinner 417.1, sentence 401.1. The first half holds at base, as the plan's Analysis says |
| Start: the same stop again draws its sentence and Try again where they were | "the same stop after Try again draws its sentence and Try again where they were": passes | holds at base by design. Fails under a mutation that draws the stop 40 dp lower once Try again was pressed: sentence 24 -> 64 (run alone) |
| Opening: "Opening your account…" does not move when the slow line appears | `opening_screen_test.dart` ""Opening your account…" does not move when the slow line appears": passes | fails: 447.1 -> 427.1 |
| Opening: a refusal's sentence starts where the opening line started | "a refusal's sentence starts where "Opening your account…" started": passes | fails: 343.1 vs 447.1 |
| Opening: after Try again the line is back; the same refusal draws its sentence, Try again and Sign out where they were | "after Try again the opening line is back at that place, and the same refusal draws its sentence and both buttons where they were": passes | fails: opening line 447.1 vs sentence 343.1. The final positions check fails under the 40 dp mutation: sentence at y 64 |
| Both screens have the connect screen's shape | `start_screen.dart` `StartScreen.build`, `opening_screen.dart` `_OpeningScreenState.build`: the same five wrappers as `connect_screen.dart:379-386` | `Center` in both |
| `mobile/doc` says in one place why | `mobile/doc/architecture.md` "A centred column moves everything in it when it changes height", a trap binding both files; `cairn context mobile/lib/start_screen.dart` lists it; `cairn arch check`: no findings. `auth.md`'s connect-screen trap points at it in one sentence | absent |
| No sentence, button, or what a button sends changes | `git diff d7065f1f 558094d1 -- mobile/lib`: only the wrappers in the two `build` methods and one comment paragraph each; every existing test in both files passes unchanged | — |
| analyze and test clean | `fvm flutter analyze`: No issues found. `fvm flutter test`: 2290 passed (base 2282; 8 new) | — |

Mutation runs, with the committed tests:

```yaml
layout put back to centred (both lib files from 4a0acbfe):
  7 of 8 new tests fail; the start screen's "same stop" test passes
  output: the run in the scratchpad, B184-mutation-centred.txt
a stop 40 dp lower once Try again was pressed:
  start screen "same stop" test, run alone: fails, sentence (24, 24)
    -> (24, 64), Try again (142.3, 102) -> (142.3, 142)
  opening screen's Try again test: fails on the final positions,
    sentence at y 64
both lib files restored with `git checkout HEAD --` after each run
```

## Changes

| file | what it does now |
|---|---|
| `mobile/lib/start_screen.dart` | `StartScreen.build` hangs the column from the top in the connect screen's shape; the class comment says why in one sentence |
| `mobile/lib/auth/opening_screen.dart` | `build` takes the same shape around the same `Column`, so it gains `SafeArea` and a scroll view; the class comment says why |
| `mobile/test/phase_route_test.dart` | group "the start screen keeps its lines where they were drawn": five tests through `PhaseRoute`; helpers `_aPhone`, `_pumpStarting`, `_startingPositions`, `_stopPositions` |
| `mobile/test/auth/opening_screen_test.dart` | group "the screen keeps its lines where they were drawn": three tests; helpers `_aPhone`, `_firstFrameOver`, `_refusedThreeTimes`, `_refusalPositions` |
| `mobile/doc/architecture.md` | trap "A centred column moves everything in it when it changes height", after the scroll-view trap |
| `mobile/doc/architecture/auth.md` | one sentence in "A centred column moves every control when the keyboard opens" pointing at it |

## Tests

```yaml
fvm dart format .:      0 changed
fvm flutter analyze:    No issues found (base: the same)
fvm flutter test:       2290 passed at 558094d1 (base 4a0acbfe: 2282)
cairn arch check:       no findings
device:                 none (V7)
```

## Frames

Drawn by a throwaway widget test (Roboto and MaterialIcons from the
pinned Flutter, 1080x2400 at 2.625, a 63 px status bar, light). Before
is `4a0acbfe`. After was drawn at `02fccde6`, the commit before the
rebases; `mobile/lib` and `mobile/test` are the same at `558094d1`
(the rebases brought only D038's and D039's docs). The opening refusal ends in
"not yet": that is the scratch fake's message, which the screen's
keystore sentence appends.

- {keepclone}/roadmap/tasks/B184-start-screen-recentres/artifacts-558094d1/B184-before-start-1-starting.png
- {keepclone}/roadmap/tasks/B184-start-screen-recentres/artifacts-558094d1/B184-after-start-1-starting.png
- {keepclone}/roadmap/tasks/B184-start-screen-recentres/artifacts-558094d1/B184-before-start-2-starting-slow.png
- {keepclone}/roadmap/tasks/B184-start-screen-recentres/artifacts-558094d1/B184-after-start-2-starting-slow.png
- {keepclone}/roadmap/tasks/B184-start-screen-recentres/artifacts-558094d1/B184-before-start-3-stopped-keystore-silent.png
- {keepclone}/roadmap/tasks/B184-start-screen-recentres/artifacts-558094d1/B184-after-start-3-stopped-keystore-silent.png
- {keepclone}/roadmap/tasks/B184-start-screen-recentres/artifacts-558094d1/B184-before-start-4-stopped-device-full.png
- {keepclone}/roadmap/tasks/B184-start-screen-recentres/artifacts-558094d1/B184-after-start-4-stopped-device-full.png
- {keepclone}/roadmap/tasks/B184-start-screen-recentres/artifacts-558094d1/B184-before-opening-1-opening.png
- {keepclone}/roadmap/tasks/B184-start-screen-recentres/artifacts-558094d1/B184-after-opening-1-opening.png
- {keepclone}/roadmap/tasks/B184-start-screen-recentres/artifacts-558094d1/B184-before-opening-2-opening-slow.png
- {keepclone}/roadmap/tasks/B184-start-screen-recentres/artifacts-558094d1/B184-after-opening-2-opening-slow.png
- {keepclone}/roadmap/tasks/B184-start-screen-recentres/artifacts-558094d1/B184-before-opening-3-refused.png
- {keepclone}/roadmap/tasks/B184-start-screen-recentres/artifacts-558094d1/B184-after-opening-3-refused.png

The scratch test is beside them: `B184-frames_test.dart`. To draw them
again, from `mobile/`:
`fvm flutter test <that file> --dart-define=B184_TREE=after
--dart-define=B184_OUT=<directory>`. The task directory's `.gitignore`
keeps `artifacts-*/` out of the store.

## Documentation

- Added: the trap section in `mobile/doc/architecture.md`, binding both
  screens.
- Changed: one sentence in `auth.md`'s connect-screen trap.
- Left alone: `slices/app/app.md` and `slices/auth/auth.md`, which
  describe what the screens say and do, not their layout.

## Follow-up

None filed.

Noticed:

- The opening screen's keystore sentence appends the core's `message`
  (`refusal_text.dart`, `Failure_SecureStoreUnavailable`), while the
  start screen never draws the thrown value. Not this task's.
