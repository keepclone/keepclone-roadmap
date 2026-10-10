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

## Under the lead

The lead's brief took over `roady task start` and `roady task review`
and the store commit; no roady status command was run here. The worked
repository's commit is made on the task branch, with the lead's
permission.
