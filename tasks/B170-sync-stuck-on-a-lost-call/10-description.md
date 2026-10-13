# Stop a sync getting stuck when a network call crashes or never ends

# Abstract

If a network call inside a sync crashes or never finishes, the app's
core never hears its answer, so that sync counts as running until the
app is left or the person signs out. Until then no next sync of that
kind is scheduled, every Sync now waits on the stuck one, and a picture
download or device list waiting on its call is never answered. It is
unlikely today, since every request has a time limit and no such crash
has been seen; this is hardening.

# Context

Found in `F150`'s review (its `50-result.md`, "Findings to file",
`call_that_never_posts`).

```yaml
core/bindings/flutter/src/actor.rs (0119513b):
  471-500  follow_the_calls: spawn_local(async move { let arrival =
           call.await; ... inbox.send(Envelope::Arrived(arrival)) }),
           one task per ticket: the record pass, the transfer pass, each
           parked command. The JoinHandle is kept only to abort()
  165-178  the actor thread's own panic is handled: it drops the inbox,
           and every command answers Stopped (test
           a_panic_on_the_actor_thread_answers_rather_than_hanging).
           A panic inside a spawned call is not that: tokio keeps it in
           the JoinHandle, the loop goes on, and only the call's answer
           is missing
```

What the person sees today when a call panics:

```yaml
record pass:  the schedule says a pass is in flight and names no next
              one; Sync now on the sync screen spins until the app goes
              to the background; edits made meanwhile stay on the phone;
              if the lost call was a push, the status says Uploading
transfer:     no picture goes up or comes down until the app is left
device list:  the devices screen never fills
picture:      the tile keeps its placeholder; two lost downloads take
              both drawing slots, so no picture on screen downloads,
              and while one is out a transfer downloads nothing
```

Why it is unlikely today: `B144` bounds every phase of every request
(`core/doc/architecture/sync.md`, "Every request is bounded by phase"),
so a call that never resolves needs a bug in the HTTP adapter. A panic
needs a bug in code the call runs (`reqwest`, `hyper`, `rustls`, the
adapter), and none has been seen. This goes in v2.1 because it is a
hardening, not a limit an ordinary phone meets.

Decided (open to veto, `30-plan.md`):

- A call that panics is reported to the core as lost, by its ticket. A
  pass ends `PassEnded::Refused` with `Failure::Internal`, counted as a
  failed attempt that arose on this device, not as offline. A parked
  command is answered `Refused` with `Failure::Internal`.
- What the pass had not finished stays owed, as after a cancel, and the
  next pass sends it again.
- The panic's message goes nowhere: neither the reply nor the log
  carries it. It may name the server's address, which the log never
  carries.
- A call that never ends is left to the request bounds. No outer limit
  is added: one long enough for a slow picture would never fire for
  anything else.

# Goal

A call that panics ends its pass, or answers its parked command, with
a refusal. Nothing waits on it for the rest of the time in the
foreground, and the next pass of that kind runs on its schedule.

# Acceptance Criteria

- A record pass or a transfer whose call panics ends refused at once.
  The next one of its kind starts as a new pass rather than being
  coalesced into it.
- A parked command whose call panics (a device list, a revocation, a
  picture's download) is answered with a refusal. A lost download
  frees its slot for the next picture.
- What the lost pass had not sent stays owed and goes on the next
  pass, stored once.
- A lost call reads as a failed attempt on this device, not as
  offline, in the status and in the log.
- The core's messages, the generated binding and the mobile shell do
  not change.
- `core/doc/architecture/bindings.md` says what a call that panics
  ends as, and why a call that never ends needs nothing more.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `F150`'s `50-result.md`, "Findings to file", `call_that_never_posts`
- `core/bindings/flutter/src/actor.rs:471-500` and `:165-178` (0119513b)
- `core/crates/keepclone-core/src/application/calls.rs:365-384`
  (`arrived` routes by ticket) and `:569-579` (`lost_call`, a reply for
  a parked command whose call is gone)
- Depends on `F150` (the spawned call) and `F151` (one call per ticket,
  and the parked commands); both done
