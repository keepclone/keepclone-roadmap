# Plan: T052

The description's Context says what the code does at f3c63e77 and
names the slot, the mailbox and a step. Read it first.

## Open to veto

Defaults taken while preparing under a lead. Each is open to veto.

| # | Default | Rejected alternative |
| --- | --- | --- |
| 1 | Measure before any code change (Phase 1), on `emulator-5554` with a throwaway probe | Decide on the estimate below alone, or cancel the task |
| 2 | The bar: a `dispatch` waiting 16 ms (one frame) or more on the slot's lock, in any of 20 hot restarts, makes the code change (2B); otherwise docs only (2A) | Change the code anyway: about 15 lines, but it buys no faster answer (see Estimate) and adds a race to `start()` |
| 3 | The run: an enrolled account, a note open and typed into without pause, the 5-second sync running, 20 hot restarts at least 3 s apart | Stretch a step on purpose (500 owed notes): its length is already measured in `application-api.md` |
| 4 | 2A ends the task as done, with the figures and the reason in `bindings.md` | Cancel it: loses the figures the task exists for |
| 5 | 2B frees the lock by cloning the actor under the lock and dropping the guard before `resubscribe`; the slot keeps the actor throughout | `take()` then put back without the lock: the slot is seen empty, and a dispatch answers `NotStarted` |
| 6 | 2B: on `Stopped`, `start()` empties the slot only if it still holds the same actor (`UnboundedSender::same_channel`) | Empty it unconditionally: can drop a core another `start()` just put there |
| 7 | 2B: spawning a fresh core keeps the lock, as today | Free it there too: nothing can call during a cold start (B137) |
| 8 | 2B: the slot logic gets a seam a test can own, and `ACTOR` stays one instance of it; the executor picks its shape | Tests on the static: they race `a_command_before_the_first_start_is_core_unavailable`, which needs it empty |
| 9 | The two-call recovery and `NotStarted` stay as they are | Fold B047 in: a contract change of its own |
| 10 | No message, `api.rs` signature or generated file changes | — |

## Estimate

```text
hold = what start() waits for
     = the rest of the envelope in flight + every envelope queued before
       the Resubscribe
  while typing with sync: a keystroke 1-2 ms, a tick's step 10-12 ms,
    the checkpoint 7.5-21 ms        -> about 0-25 ms per restart
  worst measured step: the 500-note seal over the bridge, 390 ms
  worst case: an F152 account command, one network round trip

commands that wait on the lock during the hold
  new isolate: 0      every send is chained on start()'s answer (B137)
  old isolate: 0      a dispatch is spawned on frb's runtime when Dart
                      calls it (frb_generated.rs:261, wrap_async) and
                      takes the lock within microseconds; a hot restart
                      puts hundreds of ms between that and the new start()
  other isolates: 0   none call the bindings

answer time the lock adds to a command that does meet it: 0
  it would post behind the same envelope and wait there (FIFO)
cost per command that meets it: one runtime worker blocked for the hold
```

Expected outcome: 2A.

## Phase 1: measure

- A probe, never committed, records per hot restart how long `start()`
  held the slot, and per `dispatch` how long it waited for the lock and
  whether `start()` held it then. Rust's stderr does not reach `logcat`
  on Android (assumption): the executor picks where the probe writes.
- Build and run with `doc/toolbox.md`'s rows: the release library into
  `jniLibs` (`cargo ndk ... build --release -p keepclone-flutter`), then
  `fvm flutter run -d emulator-5554 --debug --pid-file=...` and
  `kill -USR2` per restart. Take the emulator lock as the lead says.
- Record in `40-log.md`: the hold per restart (median, max), the count
  of dispatches that waited on the lock, the longest such wait, and the
  build measured. Remove the probe.
- Apply the bar (veto row 2). Write the decision in `40-log.md`.

## Phase 2A: no command waited

- `core/doc/architecture/bindings.md`, section "`start()` is
  idempotent": the hold figures, why no command meets the lock (B137's
  chain; the old isolate's dispatches already past it), and why freeing
  it would answer nothing sooner (mailbox order).
- `bindings.md:606-613`: keep the sentence true; replace "(T052)" with
  the reason the case is not reached by the app.

## Phase 2B: a command waited

- `core/bindings/flutter/src/actor.rs` `start()` (:189-202) as veto rows
  5-7; `Actor` gains the identity check row 6 needs.
- Tests prove, each in its own test:
  - a `dispatch` made while `start()` waits on a re-subscribe behind a
    held envelope gets past the lock before that envelope is released;
  - no `dispatch` made during that wait is answered `NotStarted`;
  - a re-subscribe to a dead core still answers `Stopped` and empties
    the slot, and leaves alone a slot another `start()` refilled.
- `bindings.md`: the same figures as 2A; `:606-613` and the
  "`start()` is idempotent" section say the lock is free during the
  wait.

## Files

```yaml
core/doc/architecture/bindings.md:   both outcomes
core/bindings/flutter/src/actor.rs:  2B only: start(), actor_slot(),
                                     Actor, the tests module
shared with B047:  actor.rs start() and its tests; bindings.md
                   "start() is idempotent" (:638-675) and :606-613
shared with T055:  none (it works in keepclone-storage, storage.md,
                   attachments.md, application-api.md)
shared by all three: none
also editing bindings.md: T047 (in progress), F124 (ready)
```

## How T052, B047 and T055 divide

```yaml
T052: whether start() holds the slot's lock during the re-subscribe,
      and the reconnect's figures
B047: what start() does on a dead core; builds the slot's test seam
      if T052 ends in 2A, reuses T052's if 2B. Prepared after T052
      lands, re-reading start()
T055: how long a step holds the mailbox (checkpoint, re-seal), which
      is what the re-subscribe waits behind; no bindings change
F152: the account commands' round trip, the other thing it waits
      behind
```

## Boundaries

- Do not touch the loop (`Serving::run`, `Serving::serve`), `Envelope`,
  or the mailbox's order: the Resubscribe stays behind what was sent
  before it, so the old isolate's events never reach the new stream.
- Do not touch `api.rs` signatures, `frb_generated.rs`, `mobile/`,
  `keepclone-core` or `keepclone-storage`. No message changes.
- Do not change the two-call recovery or `NotStarted`, and do not
  respawn inside `start()` (B047).
- Commit no probe and no measurement file.

## Definition of done

Product checks: on 2B, `cd core && cargo fmt --check`,
`cargo clippy --all-targets -- -D warnings`, `cargo test`. On 2A,
none: the change is one doc page.

Assumptions about the tree, to check before the first edit:

- `actor_slot()` is called only from `start()` (:194) and `dispatch()`
  (:213).
- `BridgeCoreClient` chains every `send`, the three outside the lane
  included, on `start()`'s answer (`bridge_core_client.dart:38-43`,
  `:122-139`).
- Nothing in `mobile/lib` spawns an isolate or a background runner
  that calls the bindings.
- `start` is a `wrap_normal` pool job and `dispatch` a `wrap_async`
  runtime task in `frb_generated.rs`.

## Risks

- No restart lands while a long step runs, so the hold reads small.
  That is the answer for typing with sync; longer steps are already
  measured in `application-api.md`, and the doc names them.
- A probe that writes on every dispatch slows the dispatch it times.
  Write after the lock is taken and released, not while holding it.
- A dispatch spawned by the old isolate during its teardown is the one
  case the estimate cannot rule out; it is what the count measures.
