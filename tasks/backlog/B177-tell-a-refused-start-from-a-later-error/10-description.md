# Tell a refused start apart from an error after the app has started

# Abstract

The app's start screen treats any error as a refused start, including
one raised after the start has succeeded, while reading which screen to
show or while drawing it. Such an error would be logged as "a start was
refused" and, if it looks like a keystore error, could make the app send
the start again over a session already running; today neither happens,
but the catch would not tell them apart if one did. Separately, two
lines in `mobile/` still name the start check `B048` removed: a comment
in `sync_presence.dart` and the phase diagram in `auth.md`.

# Context

Found in `B048`'s execution (its `50-result.md`, Findings to file, 0,
1 and 2). `B048` was tests-and-docs in its last round and left the
code as it was.

```yaml
mobile/lib/main.dart, at dcb097be:
  145 _startTryingAgainAlone: final stop = await _attempt();
  166 _tryAgain:              final stop = await _attempt();
  174-186 _attempt:
    176 await widget.core.startSession();
    177 final phase = await widget.core.phase();
    178-180 if (mounted) setState(() => _phase = phase);
    182-185 on Object catch (refusal): WARNING 'a start was refused',
      return StartStop.of(refusal)
```

What reaches the catch today besides a refused start:

- **the `setState`.** The `mounted` guard holds, so nothing throws
  there now; `B048`'s round-1 mutation (the guard removed) showed a
  drawing error logged and classified as a refusal. This is the
  finding as `B048` wrote it.
- **the phase read.** The core does not refuse `Command.phase` after a
  landed start today, so this is latent too; if it ever did, the route
  would log a refusal that did not happen and, for
  `secureStoreUnavailable`, send `Command.start` again over a session
  that is already started.

The fix `B048` names: return the phase from the `try` and draw it
after, so the catch covers only what the core answered.

The two stale mentions, both in `mobile/` and both `B048`'s findings:

- `mobile/lib/sync/sync_presence.dart:78-82`, `readStatus`'s comment:
  "a core that will not answer at all is what the route's own probe
  says". The route has no probe; the start screen draws only before a
  phase, so mid-session it says nothing.
- `mobile/doc/architecture/auth.md:22-23`, the phase diagram (SC):
  `Phase_Open()` draws "a probe, until F112's list". `F112` is done and
  `main.dart` draws `NotesListScreen` there.

They are folded in here rather than into `D034`: both are `mobile/`
files, one is a Dart comment that goes through the Flutter gate this
task runs anyway, and `D034` is the repository-root toolbox (`meta`),
one row, with "No other row changes" in its criteria.

## Decisions taken here

- The start's own refusals keep today's handling: the sentence table,
  the retries and the one WARNING per refusal are `B048`'s and do not
  move.

## Open questions

- **The phase read.** Default: it stays inside the `try` with the
  start, since a start is only useful with the phase it settled, and
  only the `setState` leaves. The alternative is a phase read that
  throws being its own case (logged as such, not retried as a start).
  Neither is observable today.
- **What the `readStatus` comment names.** Mid-session nothing draws a
  core that stopped answering; the comment has to say what is true,
  not name a new surface. Whether that silence is itself a gap is not
  this task's to settle.

## Neighbours

- `B176` (the way off a device whose database will not open) reworks
  the same route's refused start; no dependency either way, but
  whichever lands second rebases onto the other's `_attempt`.

# Goal

A refused start is the only thing `_attempt` logs, classifies and
retries as one, and no line in `mobile/` names the start probe.

# Acceptance Criteria

- An error thrown while drawing the phase after a landed start is not
  logged as `a start was refused`, sends no second start and puts no
  start sentence on screen; a widget test over `FakeCoreClient` pins
  it and is red at dcb097be.
- The phase read's handling is the one settled in preparation, and a
  test states it.
- `B048`'s claims in `mobile/test/phase_route_test.dart` still pass
  unchanged.
- `sync_presence.dart`'s `readStatus` comment names no probe and says
  what reports a core that will not answer, or that nothing does
  mid-session.
- `auth.md`'s diagram draws `NotesListScreen` under `Phase_Open()`.
- `grep -rni probe mobile/lib mobile/doc` finds nothing.
- `fvm flutter analyze` is clean and `fvm flutter test` passes.

# Evidence

- `B048`'s `50-result.md`, Findings to file, 0, 1 and 2, and its
  round-1 mutation "no mounted guard before the phase's setState"
- `mobile/lib/main.dart:174-186` (dcb097be)
- `mobile/lib/sync/sync_presence.dart:81` (dcb097be)
- `mobile/doc/architecture/auth.md:22-23` (dcb097be)
