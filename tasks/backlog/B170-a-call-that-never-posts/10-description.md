# End a pass whose spawned call never posts its answer

# Abstract

Since `F150` the actor behind the Flutter binding spawns every call a
pass waits on as a local tokio task. When the call resolves, the task
posts `Envelope::Arrived` back to the actor's inbox. Since `F151` a
parked command's call works the same way. If the call panics, tokio
keeps the panic in the task's `JoinHandle`. The actor only ever
aborts that handle and never awaits it, so nothing is posted. The same
happens if the call never resolves. Either way the pass stays in
flight until `Background`, `GoingAway` or a sign-out cancels it. For
the rest of that time in the foreground:

- the schedule names no pass of that kind;
- every *Sync now* is coalesced into a pass that will not end;
- a parked `Devices` or `AttachmentBytes` is never answered, which
  holds its frb worker for good (see `B169`).

# Context

Found in `F150`'s review (its `50-result.md`, "Findings to file",
`call_that_never_posts`).

```yaml
core/bindings/flutter/src/actor.rs (84607642):
  387-412  follow_the_call: spawn_local(async move { let arrival =
           call.await; if let Some(inbox) = poster.upgrade() { let _ =
           inbox.send(Envelope::Arrived(arrival)); } }); the handle is
           kept only to abort()
  154-156  the actor thread's own panic is handled: "A thread that
           panicked has dropped the inbox and every answer" (and the
           test a_panic_on_the_actor_thread_answers_rather_than_hanging)
           - a panic inside a spawned call is not that: the loop goes
           on, and only the call's answer is missing
core/bindings/flutter/src/actor.rs (F151):
  427-452  follow_the_calls: the same spawn, one per ticket, for the
           record pass, the transfer pass and each parked command
```

Why it is unlikely today: `B144` bounds every request (connect,
headers, body, the picture's bound), so a call that never resolves
needs a bug beyond the HTTP port. A panic needs a bug in code the
call runs (decoding an answer, the fake clock), and none has been
seen. This goes in v2.1 because it is a hardening, not a limit an
ordinary phone meets.

## Shapes (for preparation)

```yaml
catch_in_the_task:
  the spawned task wraps call.await in catch_unwind (FutureExt) and
  posts an Arrived carrying a failure the session maps to a refused
  step (or, for a parked command, CoreUnavailable/Internal)
watch_the_handles:
  the loop polls its JoinHandles beside the inbox and treats one that
  finished without posting as a failed arrival for its ticket
outer_bound:
  a deadline per call above the request bounds, as a last resort for
  one that never resolves; the request bounds may already make this
  redundant
```

## Open questions

- What a failed arrival looks like to the session: a refused step
  (`PassEnded::Refused` with an internal failure) for a pass, and a
  refusal for a parked command. Which `Failure` it carries.
- Whether the panic's message reaches the log. Core logging is plain
  data only, and ADR-0001 means no note content.

# Goal

A call that panics ends its pass (or answers its parked command) with
a refusal the shell can show. Neither is left in flight for the rest
of the foreground time.

# Acceptance Criteria

- A test in `actor.rs` over a stand-in session whose call panics: the
  pass's `PassFinished` (refused) reaches the sink within the tests'
  bound, and the next `SyncPass` starts a new pass rather than being
  coalesced. Red on F151's tip.
- The same test for a parked command: it is answered, not left
  waiting.
- `bindings.md` (or the actor's module doc) says what a call that
  panics ends as.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `F150`'s `50-result.md`, "Findings to file", `call_that_never_posts`
- `core/bindings/flutter/src/actor.rs:154-156, 387-412` (84607642),
  `:427-452` (F151's branch)
- Depends on `F150` (the spawned call) and `F151` (the calls it rewrote
  into one per ticket, and the parked commands)
