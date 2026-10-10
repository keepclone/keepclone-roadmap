# Log

## Assumptions, checked at 7a590648

```yaml
only try in main.dart, called from the two loops alone:
  held: grep "try {" finds line 230 only; "_attempt()" is called at
        200 (_startTryingAgainAlone) and 221 (_tryAgain)
FakeCoreClient answers start and throws on phase:
  held: answering is a plain function; "a core that is not there"
        already throws from it, so a switch can throw on Command_Phase
probe only at sync_presence.dart:82 and auth.md:22:
  held: grep -rni probe mobile/lib mobile/doc, those two lines
no other mobile/doc page says the start's catch covers the draw:
  held: app.md's "A start the keystore did not answer is sent again"
        is the only page on the refused start; auth.md's catch row
        (line 404) is about the account screens' handlers
```

## Evidence for AC 1

The guard-removed run alone (mutation A) cannot show the second start
or the sentence: the route is already gone in the only test where
settling throws. So a second mutation (B) throws a keystore-looking
refusal right after `_settle` while the route is mounted, with a probe
test that is not shipped. Each mutation was run on the branch and on
the base `main.dart`; `50-result.md` has the outputs and the probe.
The toolbox lists `fvm flutter test` with no path, so every run was
the whole suite.

## Rebase onto 52a4a96a

At the lead's request, `git rebase 52a4a96a` (main after B128, T082,
T080, T061 and B226). No conflicts. Still one commit; new tip
`27ff015f`.

```yaml
fvm dart format .:   0 of 261 files changed
fvm flutter analyze: No issues found!
fvm flutter test:    All tests passed, 2247
```

The mutation runs were not repeated: the rebase changed neither
`_attempt` nor `phase_route_test.dart`.

## Under the lead

The lead's brief took over `roady task start` and `roady task review`
and the store commit; no roady status command was run here. The worked
repository's commit is made on the task branch, with the lead's
permission.
- 2026-10-11 review round 1 at 27ff015f (a first reviewer at 1fadd4c8 stalled without a report and was stopped): exit accept, 0 findings, 1 note (the result's Tests section says 2244; the count after the rebase is 2247), no RFC. The reviewer ran its own probes.
- 2026-10-11 lead rebased the branch onto main 1de4f4ee with no conflict; new tip 061fb618. Rerun in agent1: dart format 0 changed, analyze no issues, flutter test +2254 all passed.
