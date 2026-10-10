# Result

## Commit

Made on the task branch `fix/B177-tell-a-refused-start-from-a-later-error`
at `27ff015f`, base `52a4a96a` (rebased from `7a590648` with no
conflicts), with the lead's permission:

```text
fix(mobile): log and retry only a refused start, not an error drawing it

The start route caught everything after the start, including settling
the phase it read. An error there would have been logged as a refused
start and, if it looked like a keystore error, sent the start again.
The catch now covers the start and its phase read alone.

Also drops the last two mentions of the start probe B048 removed: the
readStatus comment and the open phase in auth.md's diagram.

Closes B177
```

## Summary

`_attempt` in `mobile/lib/main.dart` reads the phase inside the `try`
into a `final Phase` and settles it after the `try`, under the same
`mounted` guard. A refused start (the start or its phase read) is
handled as before; an error while settling is no longer caught, so it
is not logged as a refusal, not retried and not drawn as a start
sentence. It reaches Flutter's uncaught-error reporting instead. Two
stale "probe" mentions and the slice page are corrected.

## Acceptance Criteria

```yaml
AC1 settling is outside the catch:
  evidence: two mutation runs of `fvm flutter test`, each on the base
            code and on the branch (below). Both differ between base
            and branch
  showed:   base logs the error as "a start was refused" and, for a
            keystore-looking error, sends 3 starts; the branch sends 1
            start, logs nothing under PhaseRoute and shows no start
            sentence; the error comes out as an uncaught exception
AC2 a failed phase read is that start's refusal:
  evidence: new test "a phase read that fails after a landed start is
            that start's refusal" (phase_route_test.dart, group "a
            start the core refuses"): Command.phase throws
            CoreUnavailable; checks the no-core sentence, 1 start, one
            WARNING starting "a start was refused"
  can fail: with the phase read moved out of the try (mutation C),
            that test fails: "The following CoreUnavailable was thrown
            running a test" (B177-mutC-branch.txt, line 2345)
  base:     the test passes on the base code too; it pins veto 1, it
            does not show a change
AC3 B048's claims unchanged:
  evidence: git diff --numstat 52a4a96a HEAD -- phase_route_test.dart
            is "36 0": additions only; full suite passes
AC4 readStatus comment:
  evidence: sync_presence.dart:80-84 now says a core that will not
            answer is said, in coreIsGone's words, by the screen whose
            own read or command meets it. No probe
AC5 diagram:
  evidence: auth.md:22-23, Phase_Open() column reads "NotesListScreen
            / under SyncRunning" (main.dart:386-388 draws exactly that)
AC6 no probe in mobile/lib or mobile/doc:
  evidence: grep -rni probe mobile/lib mobile/doc -> no output (exit
            1); at 7a590648 it found sync_presence.dart:82, auth.md:22
AC7 analyze and test:
  evidence: fvm flutter analyze -> "No issues found!";
            fvm flutter test -> "03:50 +2247: All tests passed!" (at
            27ff015f, after the rebase)
```

### The mutation runs, to repeat

These runs were made before the rebase, at base `7a590648`; the rebase
changed neither `_attempt` nor `phase_route_test.dart`.

Each run is `cd mobile && fvm flutter test` over the whole suite, with
output to a file, then the files restored with `git checkout`. "Base
code" means `git checkout 7a590648 -- mobile/lib/main.dart` on the
branch, so the test file is the branch's.

```yaml
A, the mounted guard removed (settling then throws "setState() called
   after dispose()" in the existing test "a start that lands after the
   route is gone draws nothing"):
  base:   that test fails on its check "a start that landed was not
          refused": records is not empty, the setState error was
          logged as a WARNING refusal. 2244 pass, 1 fails
  branch: that test fails only by "EXCEPTION CAUGHT BY FLUTTER TEST
          FRAMEWORK ... setState() called after dispose()", stack
          _settle <- _attempt <- _startTryingAgainAlone; its records
          check passed. 2243 pass, 1 fails
B, settling made to throw CoreRefused(Failure.secureStoreUnavailable)
   right after `_settle(phase)`, inside `if (mounted)`, plus the probe
   test below appended to the group "a start the core refuses":
  base:   probe fails "Expected: <1> Actual: <3> Reason: no second
          start" (the route retried the start twice)
  branch: probe fails only by the uncaught "CoreRefused(
          Failure_SecureStoreUnavailable)" from _attempt; its checks
          (1 start, no PhaseRoute record, no keystore sentence, the
          connect screen drawn) all held
C, phase read moved out of the try: see AC2
```

The probe test (not shipped):

```dart
testWidgets('B177 probe: an error while settling the phase', (
  tester,
) async {
  final records = <LogRecord>[];
  final listening = Logger.root.onRecord
      .where((record) => record.loggerName == 'PhaseRoute')
      .listen(records.add);
  addTearDown(listening.cancel);
  final harness = CoreHarness(core: _startingAfter(refusals: 0));

  await harness.pump(
    tester,
    (core) => PhaseRoute(
      core: core,
      themeChoice: _systemTheme(),
      onAppLog: _noLog,
    ),
  );
  await tester.pump(const Duration(seconds: 5));
  await tester.pumpAndSettle();

  check(_starts(harness.core), because: 'no second start').equals(1);
  check(records, because: 'not logged as a refused start').isEmpty();
  expect(find.text(_keystoreSilent), findsNothing);
  expect(find.text('Server address'), findsOneWidget);
});
```

## Changes

```yaml
mobile/lib/main.dart:               _attempt catches the start and its
                                    phase read only, settles after the
                                    try; its doc comment says so
mobile/test/phase_route_test.dart:  one test, AC2
mobile/lib/sync/sync_presence.dart: readStatus's doc comment only
mobile/doc/architecture/auth.md:    the SC diagram's Phase_Open column
mobile/doc/slices/app/app.md:       one sentence after "Each refused
                                    start is logged once": a refused
                                    start is the start or its phase
                                    read, nothing after
```

## Tests

- `fvm dart format .`: 0 changed.
- `fvm flutter analyze`: no issues.
- `fvm flutter test`: 2244 passed.
- Mutations A, B, C above; nothing on a device (the plan names none).

## Documentation

`app.md` and `auth.md` updated as above. No trap added: the change
removes the surprise rather than recording one.

## Steps the lead took over

`roady task start`, `roady task review` and the store commit; the
worked-repository commit was made here with the lead's permission.

## Follow-up

None.

Accepted tip after the lead's rebase onto `1de4f4ee`: `061fb618` (the reviewed change, unchanged in content). The suite count after the rebase is 2254.
