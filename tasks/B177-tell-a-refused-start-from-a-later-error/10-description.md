# Tell a refused start apart from an error after the app has started

# Abstract

The app's start screen treats any error as a refused start, including
one raised after the start has succeeded, while drawing the phase it
settled. Such an error would be logged as "a start was refused" and,
if it looked like a keystore error, would make the app send the start
again; today nothing there throws, but the catch would not tell them
apart if something did. Separately, two lines in `mobile/` still name
the start check `B048` removed: a comment in `sync_presence.dart` and
the phase diagram in `auth.md`.

# Context

Found in `B048`'s execution (its `50-result.md`, Findings to file, 0,
1 and 2). `B048` was tests-and-docs in its last round and left the
code as it was. Still true at `7a590648`: the two latest auth commits
(`7a590648`, `02de26ec`) change the opening screen, not the start
route.

```yaml
mobile/lib/main.dart, at 7a590648:
  198-213 _startTryingAgainAlone: final stop = await _attempt();
  216-225 _tryAgain:              final stop = await _attempt();
  229-241 _attempt:
    231 await widget.core.startSession();
    232 final phase = await widget.core.phase();
    233-235 if (mounted) _settle(phase);
    237-240 on Object catch (refusal): WARNING 'a start was refused',
      return StartStop.of(refusal)
  277-286 _settle: setState, then the kit offer after the frame
```

What reaches the catch today besides a refused start:

- **settling the phase.** The `mounted` guard holds, so nothing throws
  there now: `setState` after `dispose` is the only synchronous throw
  `_settle` has, and a widget's `build` runs in a later frame, outside
  the `try`. `B048`'s round-1 mutation (the guard removed) showed that
  throw logged and classified as a refusal.
- **the phase read.** `Command.phase` reads the settled value and no
  store (`session.rs:166`), so the core never refuses it; only the
  bridge can fail it, with `CoreUnavailable`.

The two stale mentions, both in `mobile/` and both `B048`'s findings:

- `mobile/lib/sync/sync_presence.dart:78-83`, `readStatus`'s comment:
  "a core that will not answer at all is what the route's own probe
  says". The route has no probe; the start screen draws only before a
  phase. Mid-session, the screen whose own read or command meets a
  core that will not answer says so, in `coreIsGone`'s words
  (`lib/shared/shared_words.dart`).
- `mobile/doc/architecture/auth.md:22-23`, the phase diagram (SC):
  `Phase_Open()` draws "a probe, until F112's list". `F112` is done and
  `main.dart` draws `NotesListScreen`, under `SyncRunning`, there.

They are folded in here rather than into `D034`: both are `mobile/`
files, one is a Dart comment that goes through the Flutter gate this
task runs anyway, and `D034` is the repository-root toolbox.

## Decisions taken here

- The start's own refusals keep today's handling: the sentence table,
  the retries and the one WARNING per refusal are `B048`'s and do not
  move.
- Decided: the phase read stays inside the `try` with the start. A
  start is only useful with the phase it settled, the core never
  refuses the read, and the bridge failing it is the `CoreUnavailable`
  case the table already covers. Only settling the phase leaves.
- Decided: the `readStatus` comment names what is true mid-session —
  the screen whose own read or command meets a core that will not
  answer says so — and no new surface. Whether a status that silently
  keeps its last answer is a gap is not this task's to settle.

## Neighbours

- `B049` (say why the notes would not open) changes what a refused
  start says; `B176` (start over when notes will not open) adds a way
  off the refused start screen. All three touch `main.dart` and
  `phase_route_test.dart`; `B177` changes only `_attempt`'s body there.
  No dependency either way; whichever lands later rebases.

# Goal

A refused start is the only thing `_attempt` logs, classifies and
retries as one, and no line in `mobile/` names the start probe.

# Acceptance Criteria

- Settling the phase after a landed start is outside what `_attempt`
  catches: an error raised there is not logged as `a start was
  refused`, sends no second start and puts no start sentence on
  screen.
- A phase read that fails after a landed start is handled as that
  start's refusal: logged once, drawn with its sentence.
- `B048`'s claims in `mobile/test/phase_route_test.dart` still pass
  unchanged.
- `sync_presence.dart`'s `readStatus` comment names no probe and says
  what reports a core that will not answer mid-session.
- `auth.md`'s diagram draws `NotesListScreen` under `Phase_Open()`.
- No line in `mobile/lib` or `mobile/doc` names the start probe.
- `fvm flutter analyze` is clean and `fvm flutter test` passes.

# Evidence

- `B048`'s `50-result.md`, Findings to file, 0, 1 and 2, and its
  round-1 mutation "no mounted guard before the phase's setState"
- `mobile/lib/main.dart:229-241, 277-286` (7a590648)
- `mobile/lib/sync/sync_presence.dart:78-83` (7a590648)
- `mobile/doc/architecture/auth.md:22-23` (7a590648)
- `core/crates/keepclone-core/src/application/session.rs:166`
  (7a590648): `Command::Phase` answers the settled value
