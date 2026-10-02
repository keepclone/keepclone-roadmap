# B130 — result

## Commit

```text
fix(sync): hand the core one command at a time, so unawaited edits land in order

frb runs each dispatch on its own pool worker, and two of them race to
the actor's mailbox and their replies race back. The editor sends
every keystroke unawaited and counts the next one's offsets as if the
last had landed, so the order it relied on was not one anything kept;
a burst over the real library showed replies completing out of order.

BridgeCoreClient now hands the bindings a command only once the
previous one's reply has completed. The id is still minted at send and
Sent still answers at once. The docs that denied or misexplained the
order name the client as what keeps it.

Closes B130
```

## Summary

The three-layer reading from preparation holds, and the host shows
its third layer: before the fix, two runs of six had a reply to a
1000-edit burst complete ahead of one sent before it. No edit was
seen applied out of order (6000 edits), which does not close the
race. Fix (c): `BridgeCoreClient.send` chains each `dispatch` on the
last command's reply, completed with a value or an error, so one
command at a time crosses frb's pool. No core source, message or
bindings change. The cost is the lost overlap: a 1000-edit burst went
from 786–889 ms to 1164–1353 ms on a release library, about one
awaited keystroke per edit.

Where to look: `bridge_core_client.dart` (the lines of the queue in
`send`), then the trap in `core/doc/architecture/bindings.md`.

Branch `fix/B130-keystrokes-cross-the-bridge-in-order`, one commit,
03ba6f2, on b29e8dd.

## What (c) trades away

**A command queued behind one in flight lives as long as the Dart
isolate, not the process.** At b29e8dd `send` put the job on frb's
pool at once, and a job there is served while the process lives. Now
a command waiting behind another is Dart memory and goes with the
isolate.

```yaml
scenario:
  Android 11 and below: back at the root finishes FlutterActivity (and
  its engine) while the process and the actor thread keep running
  1 a SyncPass is in flight
  2 the person pins a note from the list, then presses back
  3 hidden sends Background, detached sends GoingAway
    (sync_running.dart:103-130)
at b29e8dd: the pin, Background and GoingAway are pool jobs, applied
  after the pass
with (c):   all three are queued in Dart behind the pass and never
  reach the core
not affected: the editor's own edits — _leave awaits leave(), which
  awaits CloseNote's answer
```

Nothing inside (c) removes it: the queue has to hold a command until
the previous one answers, and only Dart can hold it. **(d), a
one-worker frb handler in the binding, keeps the process lifetime**
(the queue is frb's pool) and would also order `start()` against the
first `dispatch`, which (c) does not (Findings). The plan's veto table
carries both in its "Failure mode" row; the trap in `bindings.md`
states the lifetime. This is the maintainer's to weigh against (d)'s
cost: a hand-written handler, a `threadpool` dependency and
`frb_generated.rs` regenerated.

## Changes

```yaml
mobile/lib/core/bridge_core_client.dart:
  send mints the id, answers Sent at once, and hands the command to the
  bindings once the last command's reply has completed; a synchronous
  throw from the generated call becomes that command's error. The chain
  runs on a completer of its own, so no handler is attached to the
  reply handed back and a failed send nobody awaits is not swallowed.
  The class and send doc comments say why and name the one rule
  (nothing the core does may wait on a later command)
mobile/lib/core/core_client.dart:
  CoreClient.send's contract: served and answered in send order,
  awaited or not; BridgeCoreClient keeps it over the bridge.
  FakeCoreClient already answers with Future.value in send order —
  checked, unchanged
mobile/test/core/core_client_test.dart:
  five tests over a _HeldBindings fake (the second command reaches the
  bindings only once the first answered; ids minted at send in order
  while only the first has reached the bindings; a thrown, refused or
  uncallable command does not hold up the next; a failed reply nobody
  awaited still surfaces its error; replies complete in send order).
  The first existing test's [1, 2] now reads [1]
mobile/tool/measure/support/measure.dart:
  burstEdits and Burst: 1000 unawaited inserts, each counted as if the
  last had landed, one view; counts CoreRefused (any other error fails
  the burst) and replies out of order,
  reads the text back, times first send to last answer
mobile/tool/measure/core_bridge_test.dart:
  the slice runs the burst on a fresh note and checks all three;
  prints its cost with the build
core/doc/architecture/bindings.md:
  trap "Two `dispatch` calls are not ordered by frb", binding actor.rs
  and bridge_core_client.dart: the three layers with frb 2.13.0 and
  threadpool 1.8.1 file:line, what the host showed, the client as
  what orders them, that a queued command lives as long as the
  isolate (the scenario above), and that start() is not covered
mobile/doc/architecture/editor.md:
  the keystroke SD names the client; a paragraph under it says why the
  offsets need the order and who keeps it; B120's "a read sent while an
  attach is out" says the client would order it and what the wait
  keeps the decision on; the _answeredCaret paragraph names the client
mobile/doc/architecture/notes-list.md:
  F149's trap: the order is the client's; the await keeps it off the
  transport alone and says a refusal before the editor opens
mobile/lib/notes/editor/open_note_editor.dart:
  comments only: _answeredCaret, _holdsNoPicture, _sendEdit
doc/toolbox.md:
  the tool/measure row lists the burst and says it prints its cost
```

## Tests

```yaml
unit, red first (40-log.md quotes each):
  four ordering tests and the adjusted first one against b29e8dd's
  send; the swallowed-error test against round 1's send; green after
done gate, round 2 (quoted in 40-log.md):
  dart format: 0 changed · analyze: No issues found · flutter test:
  +1505 all passed · both release builds: Finished · tool/measure:
  +3 all passed, burst 1225 ms, 0 refused, 0 out of order, text as
  spelled · arch check: 10 notices, as at baseline · cairn context
  lists the trap · no diff under core/crates, core/bindings,
  mobile/packages; under core/ only bindings.md · every gate grep and
  the narration grep: nothing
host probe, release library, six runs each:
  before: 786–889 ms a burst; replies out of order in 2 runs (1, 2);
          text as spelled in all
  after:  1164–1353 ms a burst; 0 out of order, 0 refused, text as
          spelled in all
```

**For the maintainer's device batch (not a gate):** an S23 typing
smoke on a build with this change — fast typing, an autocorrect
replacement, a paste, returns in a checklist; watch for felt lag and
anything misplaced. Not run here (no device in this session); run on
2026-09-25, see Device check. A
reorder not seen on a device proves nothing either way; the smoke is
for latency.

## Documentation

Updated as listed under Changes. Left alone: the design notes (they
record the reasoning of their day), `mobile/doc/slices/core/core.md`
(its `send` paragraph says nothing about order; the contract is on
`CoreClient.send` and the trap binds the client), and `frontend/`.

## Deviations from the plan

- The gate's two editor greps cannot fail: both phrases were wrapped
  over two lines at b29e8dd. Run as written, plus a one-line fragment
  of each.
- `send` hands even an unqueued command over one microtask later than
  before (it chains on a completed future); the first existing test
  gains a `pumpEventQueue()` for it. Nothing in `lib/` depends on the
  call being synchronous.
- The probe was run six times on each side rather than once, to say
  how often; the host has 12 cores.
- `CARGO_TARGET_DIR` is the main checkout's `core/target`, so the gate
  names the library and `second_device` by that path
  (`KEEPCLONE_CORE_LIB`, `KEEPCLONE_SECOND_DEVICE`) rather than the
  worktree's `../core/target`.

## Findings to file

- **The editor's own tests answer out of send order.** `_Core` in
  `open_note_editor_test.dart` can hold one command back and answer
  the ones behind it (B120's "back while the attach is unanswered"),
  which `CoreClient.send`'s contract now rules out. The tests stay
  meaningful for the wait they pin, but they drive the editor through
  an order the real client never produces.
- T052's lock hazard, B131 and B132 are untouched and unchanged by
  this: B131's race half (CloseNote overtaking AttachPicture) is now
  closed by the client's order; its refusal-after-the-screen-is-gone
  half and B132 remain. B131 wants re-reading against this branch
  when it is prepared.
- A command that never answers now holds later ones in Dart instead
  of in the mailbox or on T052's lock — the same wait in a different
  place. A dead actor still answers every call `Stopped` (its answer
  channels drop), so the chain moves on. Worth a line in B047's and
  T052's preparation; no timeout was added (plan boundary).
- **`start()` is not ordered against the first `dispatch`** (the
  reviewer's). Both are pool jobs (`frb_generated.rs:552`,
  `wrap_normal`), and the queue orders dispatches only. On a
  re-subscribe (hot restart, a recreated activity) `Command.start` can
  reach the `ACTOR` mutex before `start()` does and raise its phase,
  status and notices into the sink being dropped. Predates B130; (d)
  would close it; the trap says it does not cover `start()`.
- **A queued command dies with the isolate** — "What (c) trades
  away" above; the maintainer's to decide against (d).

## Follow-up

- The S23 smoke above: run on 2026-09-25, see Device check.
- (d), a one-worker frb handler inside the binding, remains the
  alternative if the maintainer wants the guarantee below the shell as
  the web binding has it; not built.

## Device check

```yaml
date:    2026-09-25
by:      the maintainer (the S23 smoke); the lead's agent (the
         emulator burst)
build:   a debug build of main at 26eabe0, APK sha256
         461aac5d51116b3d16fdd98ba1a854e723551fb84fd4b0cfcb24a382c685bcdd
devices: the Galaxy S23 with SwiftKey; emulator-5554
frames:  {keepclone}/screenshots/26eabe0
```

- **The S23 smoke: PASS.** Fast typing for a few lines, an autocorrect
  replacement from the strip, a pasted line, and returns at the end of
  several checklist items: the text read as typed, nothing landed out
  of place, and typing felt no slower than on e6a87a6.
- **Emulator burst: PASS, order only.** An 82-character
  `adb input text` burst read back exactly as spelled. Latency is the
  phone's to show. Frame: `B130-burst-as-spelled.png`.
