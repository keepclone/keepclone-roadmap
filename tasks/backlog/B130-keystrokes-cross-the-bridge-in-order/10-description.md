# Prove that two unawaited edits reach the core in the order they were sent, or make them

# Abstract

The editor's typing path rests on one claim: two `Edit`s sent one
after the other, neither awaited, are applied by the core in the order
they were sent. Each one's offsets are computed against the text as
if the previous one had landed. The shell says the claim twice and
denies it twice, and nothing in the bindings enforces it. If it does
not hold, a person typing fast gets characters in the wrong order or
the wrong place, and the reconcile draws the core's version over the
field. This task settles which it is.

# Context

Found during `B120`'s preparation and execution, 2026-09-25. Nobody
has seen a reorder: `U009`'s and `F113`'s device runs typed fast and
saw none. That is weak evidence on a race whose window is two pool
threads posting within microseconds of each other.

## The claim, at f39b230

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  498-502 _sendEdit: "Ordering is what makes the offsets correct:
    `send` puts the command on the bridge synchronously, so the core
    applies them in the order the keystrokes made them."
  504-517 the Edit is sent with unawaited(...)
  141-149 _answeredCaret: "The bridge answers in the order it was
    asked, so the last answer read is the newest operation's"
mobile/doc/architecture/editor.md:
  54-61 SD one keystroke: "edit (not awaited, but ordered)"
```

## The denial, at f39b230

```yaml
mobile/doc/architecture/notes-list.md:685-709 (F149's trap, "A new
  note's label goes on before its editor opens"): "each `dispatch` is
  an ordinary frb call run on the worker pool, and each posts to the
  actor's mailbox from its own pool thread ... so `AddLabel` and the
  editor's `OpenNote` can reach the actor in either order"
mobile/doc/architecture/editor.md:400-405 (B120): "every dispatch is
  its own frb call on the worker pool ... Only an awaited answer
  orders two commands"
mobile/lib/notes/editor/open_note_editor.dart:289-291 _holdsNoPicture:
  "the bridge does not order two dispatches, only an awaited answer
  does"
```

## What the code does

```yaml
mobile/lib/core/bridge_core_client.dart:64-71 send: mints the id and
  calls _bindings.dispatch(...) — a generated async frb call
core/bindings/flutter/src/api.rs:72-77 dispatch: a plain (not
  #[frb(sync)]) fn, so frb runs it on its executor's worker pool
core/bindings/flutter/src/actor.rs:
  150-158 dispatch: locks ACTOR, clones the Actor, calls its dispatch
  82-93 Actor::dispatch: posts Envelope::Dispatch through an
    std::sync::mpsc Sender, then blocks on the reply
  111-117 post: commands.send(envelope)
```

An `mpsc` channel is FIFO for sends ordered by happens-before. Two
posts made from two pool threads are ordered only by whichever thread
gets to `send` first; the `ACTOR` mutex taken in `dispatch` (150-158)
serialises the clone, but it is released before the post, and nothing
says the pool starts tasks in submission order or runs them to that
point in order.

## Open questions

- Does frb 2.13's default executor hand tasks to a pool of more than
  one thread, and can a later task reach `post` before an earlier
  one? A stress test in the bindings (many dispatches from one Dart
  isolate, unawaited, each carrying its sequence) answers it on the
  host; a device run answers it where it matters.
- If it can: serialise in the shell (a queue in `BridgeCoreClient`
  that sends the next only after the previous posted — which needs a
  post acknowledgement the bridge does not give — or after it
  answered, which costs a round trip per keystroke), or in the
  bindings (post on the calling thread: `#[frb(sync)]` for the post
  with the answer awaited separately, or a sequence number the actor
  reorders by). Each has a cost on the typing path.
- If it cannot: which docs are wrong — F149's trap and B120's section
  then overstate the risk, and `B131`'s race may not exist either.

## Neighbours

`B131` (back during an attach lets `CloseNote` overtake
`AttachPicture`) is the same fact on another path; its answer follows
this one's.

# Goal

Whether two unawaited dispatches reach the actor in send order is
established with evidence, and the shell's docs and comments say the
one answer; where the answer is no, the typing path no longer depends
on it.

# Acceptance Criteria

- A test or measurement, named in the result, that shows whether two
  unawaited dispatches from one isolate can reach the actor out of
  order, run on the host and on a device.
- If they can: dispatches the editor sends unawaited reach the core in
  send order, by a mechanism in the shell or the bindings, with a test
  that fails when the mechanism is removed; the cost per keystroke is
  measured and stated.
- If they cannot: the guarantee is written once, on
  `core/doc/architecture/bindings.md`, with its evidence and what it
  rests on (frb's executor, the post on the calling thread), as a
  trap binding the files that rely on it.
- `open_note_editor.dart`, `editor.md` and `notes-list.md` say the same
  thing about ordering; no comment claims an order the bindings do not
  give, and none denies one they do.
- The mobile and core gates are clean.

# Evidence

- Source: `B120`'s preparation and execution, 2026-09-25.
- `mobile/lib/notes/editor/open_note_editor.dart:141-149, 289-291,
  498-517` (at f39b230)
- `mobile/lib/core/bridge_core_client.dart:64-71`
- `core/bindings/flutter/src/api.rs:66-77`,
  `core/bindings/flutter/src/actor.rs:82-117, 150-158`
- `mobile/doc/architecture/editor.md:54-61, 400-405`
- `mobile/doc/architecture/notes-list.md:685-709` (`F149`'s trap)
- `U009`, `F113`: device runs that saw no reorder
