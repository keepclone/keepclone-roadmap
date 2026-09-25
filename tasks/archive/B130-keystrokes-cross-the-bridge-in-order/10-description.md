# Prove that two unawaited edits reach the core in the order they were sent, or make them

# Abstract

The editor's typing path rests on one claim: two `Edit`s sent one
after the other, neither awaited, are applied by the core in the order
they were sent. Each one's offsets are computed against the text as
if the previous one had landed. The shell says the claim twice and
denies it twice, and nothing in the bindings enforces it. If it does
not hold, a person typing fast gets characters in the wrong order or
the wrong place, and the reconcile draws the core's version over the
field. Preparation read frb's sources and found it does not hold;
this task makes it hold, in the shell's client.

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

## Settled in preparation: the order is not guaranteed

Read from the sources at b29e8dd (frb 2.13.0, `threadpool` 1.8.1;
`30-plan.md` carries every file:line). Three layers:

```yaml
1 Dart to frb — ordered:
  every step from BridgeCoreClient.send to the job entering frb's
  pool queue runs synchronously on the isolate's thread, before the
  generated Future is returned: the typed extension, send, the
  generated crateApiDispatch, executeNormal's callFfi, the FFI call
  frb_pde_ffi_dispatcher_primary, the decode, execute_normal, and
  ThreadPool::execute's jobs.send. Jobs are queued in program order.
2 frb's pool — NOT ordered:
  the default handler is a SimpleThreadPool of num_cpus workers (8 on
  the S23). A worker dequeues FIFO under a mutex, releases it, and
  only then runs the job, so job k and job k+1 run at once on two
  workers. Between dequeue and actor.rs's commands.send each body
  crosses catch_unwind, the ACTOR mutex (std, not fair) and a channel
  allocation; a worker pre-empted anywhere in there is overtaken.
3 the actor's mailbox — faithful, but to the wrong order:
  std mpsc delivers sends in the order they happened, and the actor
  serves one envelope at a time; it applies layer 2's order. The
  replies go back on a port per call, from different workers, so
  they are not ordered either.
```

**The race is on every keystroke, not only fast typing.** One body
change sends its operations and then a `HoldCaret` in the same Dart
turn (`open_note_editor.dart:425-428`), and every `Edit` of one turn
names the same `view`: the core cannot tell a swapped pair from an
intended one and applies it (`application/editor.rs` `edit`). A
swapped insert pair misplaces a character; a `HoldCaret` ahead of its
edit anchors the caret one keystroke early. Unobserved on a device,
which says the window is narrow, not that it is closed.

## The fix, and the fork left to the maintainer

`BridgeCoreClient` sends one command at a time: a command is handed
to the bindings once the previous one has answered, in the order
`send` was called; the id is still minted at `send` and `Sent` still
answers at once. No message change, no core change, nothing the web
worker needs (its binding already serves its mailbox in order,
`doc/design-notes/2026-09-20-the-same-slice-through-a-worker.md`).
The alternative is a one-worker frb handler in the binding crate.
`30-plan.md`'s veto table weighs both against `#[frb(sync)]` and a
re-sequencing actor; the maintainer picks.

## Neighbours

`B131` (back during an attach lets `CloseNote` overtake
`AttachPicture`) is this race on another path. The fix orders a
`CloseNote` after an attach already sent, so B131's race half goes
with this task; what stays is the refusal said after the screen is
gone, and the pictures of a pick not yet sent (`B132`).

# Goal

Commands the shell sends without awaiting reach the core, and answer,
in the order they were sent, by a mechanism a test pins; and every doc
and comment says where that order comes from.

# Acceptance Criteria

- Two commands sent through `BridgeCoreClient` one after the other,
  neither awaited, are applied by the core in send order and answer
  in send order; a unit test with no core library fails when the
  ordering is removed.
- Over the real library on the host, a burst of at least 1000
  unawaited edits, each counted as if the previous had landed, reads
  back as the text they spell.
- A command that throws (`CoreUnavailable`) or is refused does not
  hold up the ones behind it.
- What a burst of unawaited edits costs, first send to last answer,
  is measured on a release library before and after and stated in the
  result.
- `core/doc/architecture/bindings.md` carries a trap stating that two
  frb `dispatch` calls are not ordered and why (frb's pool, with its
  file:line), binding `actor.rs` and `bridge_core_client.dart`, and
  naming the client as what orders them.
- `open_note_editor.dart`, `editor.md` and `notes-list.md` say the same
  thing about ordering: none denies the order the client now gives,
  and none claims it for a reason that is not the client.
- The mobile gate is clean; nothing under `core/` but the one doc
  page changes.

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
- Preparation, 2026-09-25: the three-layer reading of frb 2.13.0's
  sources and the generated halves (`30-plan.md`, Analysis)
