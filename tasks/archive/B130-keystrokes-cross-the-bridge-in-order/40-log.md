# B130 — log

Branch `fix/B130-keystrokes-cross-the-bridge-in-order`, cut from `main`
at b29e8dd. Status is not touched here: the store's writing commands
are the lead's.

## Baseline at b29e8dd, before the first edit

```yaml
fvm flutter analyze:  No issues found! (ran in 14.3s)
fvm flutter test:     00:58 +1500: All tests passed!
cargo build --release -p keepclone-flutter:             Finished (18.90s)
cargo build --release -p keepclone-flutter --examples:  Finished (13.46s)
  # CARGO_TARGET_DIR={keepclone}/keepclone/core/target,
  # so the library and second_device are read from there, not from
  # the worktree's ../core/target (KEEPCLONE_CORE_LIB and
  # KEEPCLONE_SECOND_DEVICE name them)
fvm flutter test tool/measure:   00:01 +3: All tests passed!
  Command.phase, 200 samples, release: median 240us, mean 246us,
    slowest 1179us
  one keystroke, 200 samples, release: median 1625us, mean 1681us,
    slowest 6077us
cairn arch check:  10 findings (unused) — notices only
grep "the bridge does not order two dispatches" open_note_editor.dart:
  nothing
grep "puts the command on the bridge synchronously" open_note_editor.dart:
  nothing
grep "not ordered at all" notes-list.md:     700 (expected: to go)
grep "Only an awaited answer" editor.md:     404 (expected: to go)
```

**Two of the gate's greps cannot fail.** Both editor phrases are
wrapped across two comment lines at b29e8dd (313-314, 526-527), so a
one-line grep finds nothing before the change as after it. The gate
runs them as written and adds a fragment of each that does sit on one
line: `does not order` and `on the bridge synchronously`.

## The burst probe against today's client

`burstEdits` (`tool/measure/support/measure.dart`): a fresh note, 1000
`insertText`s sent at once and none awaited, each at the offset the
one before would have left, all naming one view — the editor's shape.
It counts refusals, replies completed before one sent ahead of them,
and compares the text read back. Six runs at b29e8dd plus the probe,
release library, a 12-core host:

```yaml
run 1: 856789us  0 refused  0 out of order  text as spelled
run 2: 792247us  0 refused  0 out of order  text as spelled
run 3: 888894us  0 refused  0 out of order  text as spelled
run 4: 834779us  0 refused  1 out of order  text as spelled   # red
run 5: 857009us  0 refused  2 out of order  text as spelled   # red
run 6: 785527us  0 refused  0 out of order  text as spelled
```

**The replies reorder; the applies were not caught doing so.** Layer
3's half of the proof shows on the host in two runs of six: a reply
completing ahead of one sent before it, which is exactly the hole in
`_answeredCaret`'s "the last answer read is the newest operation's".
No edit landed out of order in 6000 — every text spelled back. That
does not refute layer 2: an overtake needs one worker pre-empted
between its dequeue and its `commands.send` while the next is not, a
narrower window than two replies crossing on their way back. It is
recorded as what it is — one window seen open, the other not seen.

Burst cost before the fix: 786–889 ms for 1000, 785–888 us an edit.
The awaited single keystroke read 998 us median in run 1 and 1625 us
in the baseline run.

## The fix, and the unit tests red first

Four tests in `test/core/core_client_test.dart` over a `_HeldBindings`
fake that holds every reply until the test gives it. Against
b29e8dd's `send`, all four red, and the adjusted first test with them:

```yaml
a command is given an id before its reply lands:  Expected [1], Actual [1, 2]
a second command is handed ... once the first has answered:
                                                  Expected [1], Actual [1, 2]
ids are minted at send ... while only the first has reached the bindings:
                                                  Expected [1], Actual [1, 2, 3]
a command that throws, is refused or cannot be called does not hold up
the next:          Bad state: the library was never loaded — thrown out
                   of send itself, at _HeldBindings.dispatch
replies complete in the order the commands were sent:
                                                  Expected [1, 2], Actual [2, 1]
```

**The first existing test changed as the plan intended**: its
`commandIds deepEquals [1, 2]` pinned the pipelining; it now reads
`[1]`, because the second waits for the first. It also gains a
`pumpEventQueue()` before its checks: `send` hands even an unqueued
command over one microtask later (it is chained on the last answer,
which starts completed), where b29e8dd's called `dispatch` inside
`send`. Nothing in `lib/` reads the bindings synchronously after a
send; the id and `Sent` are still answered inside it.

A synchronous throw from the generated call (`RustLib` never loaded)
now becomes that command's error, since the call runs inside a
`then`; before it escaped `send` itself.

## The probe after the fix

Same six runs, release library, same host:

```yaml
run 1: 1188466us  0 refused  0 out of order  text as spelled  keystroke median 1028us
run 2: 1247116us  0 refused  0 out of order  text as spelled  keystroke median 1057us
run 3: 1175801us  0 refused  0 out of order  text as spelled  keystroke median  997us
run 4: 1164431us  0 refused  0 out of order  text as spelled  keystroke median  994us
run 5: 1172905us  0 refused  0 out of order  text as spelled  keystroke median  997us
run 6: 1353445us  0 refused  0 out of order  text as spelled  keystroke median 1015us
```

Burst cost after: 1164–1353 ms for 1000, 1.16–1.35 ms an edit — about
1.4x before, and about one awaited keystroke per edit, which is what
one command at a time is. At a person's typing rate (a keystroke every
100 ms or more) the queue is empty when the next one comes; only a
burst of commands in one turn waits, and the field is drawn already.

## Done gate

```yaml
cd mobile && fvm dart format .:   Formatted 215 files (0 changed)
cd mobile && fvm flutter analyze: No issues found! (ran in 3.1s)
cd mobile && fvm flutter test:    01:00 +1504: All tests passed!
  # 1500 at the baseline + the four new tests
cargo build --release -p keepclone-flutter:             Finished (0.46s)
cargo build --release -p keepclone-flutter --examples:  Finished (0.32s)
  # CARGO_TARGET_DIR={keepclone}/keepclone/core/target
fvm flutter test tool/measure (KEEPCLONE_CORE_LIB and
  KEEPCLONE_SECOND_DEVICE naming that target dir):  +3: All tests passed!
  Command.phase: median 208us, mean 225us, slowest 812us
  one keystroke: median 1028us, mean 1061us, slowest 1758us
  burst: 1248297us first send to last answer, 1248us per edit;
    0 refused, 0 answered out of order, text as spelled
cairn arch check:  10 findings (unused) — as at the baseline
cairn context mobile/lib/core/bridge_core_client.dart:
  traps  Two `dispatch` calls are not ordered by frb
git diff --stat b29e8dd -- core/crates core/bindings mobile/packages:  empty
git diff --stat b29e8dd -- core:  core/doc/architecture/bindings.md | 47 +
grep "the bridge does not order two dispatches":     nothing
grep "puts the command on the bridge synchronously": nothing
grep "not ordered at all" notes-list.md:             nothing
grep "Only an awaited answer" editor.md:             nothing
grep "does not order\|on the bridge synchronously" open_note_editor.dart:
                                                     nothing
```

## Review round 2

The reviewer confirmed bde50bf and asked for four changes. `main` is
still b29e8dd, so there was no rebase.

1. **A queued command lives as long as the isolate, not the process.**
   This is now written in three places: the trap's Flutter paragraph in
   `bindings.md`, the (c) and (d) "Failure mode" cells of the plan's
   veto table, and a "What (c) trades away" section in 50-result.md.
   No code change inside (c) removes it. I checked the scenario's
   ground: `lifecycleEventFor` maps `hidden` to `background` and
   `detached` to `goingAway` (`sync_clock.dart:31-36`), and
   `sync_running.dart`'s `_moved` sends it unawaited. I also checked
   the reviewer's `start()` finding: `wire__crate__api__start_impl`
   goes through `wrap_normal` (`frb_generated.rs:546-552`). The trap
   now says the queue does not cover `start()`.
2. **The swallowed error.** Round 1's `_lastAnswered = reply.then(...,
   onError: ...)` attached a handler to the future it handed back. A
   new test sends a command, never awaits it, fails its reply, and
   expects the error to reach the zone as unhandled. It was red
   against round 1's `send`:
   ```text
   Expected: [Instance of 'CoreUnavailable']
   Actual: []
   Which: has too few elements
   ```
   `send` now chains on a `Completer<void>` of its own, completed with
   `whenComplete`. With that fix, the round-1 test "a command that
   throws, is refused or cannot be called does not hold up the next"
   went red with an unhandled `CoreUnavailable`: it read the thrown
   reply only after failing it, and the old handler had been hiding
   that. It now listens to every reply from the start through a
   `_settled` helper, and it asserts the same things.
3. **Narration.** editor.md now reads "The wait keeps the decision
   on…" and notes-list.md reads "`_writeANewNote` awaits…".
4. **`Burst.refused`** now counts `CoreRefused` only
   (`catchError(test:)`). Any other error fails the burst.

### Done gate, round 2

```yaml
cd mobile && fvm dart format .:   Formatted 215 files (0 changed)
cd mobile && fvm flutter analyze: No issues found! (ran in 2.4s)
cd mobile && fvm flutter test:    01:00 +1505: All tests passed!
  # 1500 at the baseline + five new tests
cargo build --release -p keepclone-flutter:             Finished (0.64s)
cargo build --release -p keepclone-flutter --examples:  Finished (0.23s)
fvm flutter test tool/measure:    +3: All tests passed!
  Command.phase: median 264us, mean 274us, slowest 1012us
  one keystroke: median 1082us, mean 1097us, slowest 1709us
  burst: 1225222us first send to last answer, 1225us per edit;
    0 refused, 0 answered out of order, text as spelled
  # a first run made while the unit suite was still running read
  # 2780 ms and a 2295 us keystroke. It is discarded as contended
  # and was not quoted.
cairn arch check:  10 findings (unused), the same as the baseline
cairn context mobile/lib/core/bridge_core_client.dart:
  traps  Two `dispatch` calls are not ordered by frb
git diff --stat b29e8dd -- core/crates core/bindings mobile/packages:  empty
git diff --stat b29e8dd -- core:  core/doc/architecture/bindings.md | 64 +
grep "the bridge does not order two dispatches":     nothing
grep "puts the command on the bridge synchronously": nothing
grep "not ordered at all" notes-list.md:             nothing
grep "Only an awaited answer" editor.md:             nothing
grep "does not order\|on the bridge synchronously" open_note_editor.dart:
                                                     nothing
grep "wait stays\|still awaits" editor.md notes-list.md:  nothing
```
