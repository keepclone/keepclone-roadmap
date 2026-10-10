# Plan: B047

The description's Context names the actor, a dead actor, the slot,
`start()` and `dispatch()`, and says what the code does at 6f0ea8a6.
Read it first.

## Open to veto

Defaults taken while preparing under a lead. Each is open to veto.

| # | Default | Rejected alternative |
| --- | --- | --- |
| 1 | One `start()` over a dead actor spawns a fresh core in the same call. The shell asked for a start, and every command since the death already answered `Stopped`, so the new session is not silent | (a) Keep two calls and answer a new `CoreUnavailableKind` that says "call again": an `api.rs` enum change and a regeneration (F154 regenerates now), and every shell still calls twice. (b) The shell calls `start()` twice on `Stopped`: the knowledge moves into each shell |
| 2 | The fresh core opens the database path this call gives | Keep the first call's path in the slot: one more piece of state; the Flutter shell passes the same path every time |
| 3 | If the thread dies after the re-subscribe was posted and before it was served, `start()` answers `Stopped` and leaves the slot empty, as today; the next `start()` spawns | Respawn there too: the sink and the store were dropped with the mailbox, so there is nothing to hand the fresh core |
| 4 | The slot's code runs over a slot the test owns; `ACTOR` is one instance of it; the executor picks the shape (T052's row 8) | Tests on the static slot behind a shared test lock: every test on the static must take it, and one that forgets races `a_command_before_the_first_start_is_core_unavailable` |
| 5 | `start()` keeps the slot's lock through the respawn, as for any cold start | Free it: T052 measured no command meeting it, and a free lock lets the slot change under `start()` |
| 6 | No shell change; `B218` owns whether the app starts a stopped core again on its own | Add a restart on `Stopped` to the shell: new behaviour, outside v2.1 |
| 7 | `impact` 5 to 3: no release build reaches the path (Context, "Where a shell meets it") | Keep 5 |

## Analysis

```yaml
start()       actor.rs:189-202   take, resubscribe, `?` on Stopped
resubscribe   actor.rs:151-163   moves sink and store into the envelope
post          actor.rs:168-172   send fails on a dropped mailbox; the
                                 envelope, sink and store with it, is
                                 dropped by map_err
spawn         actor.rs:109-129   cold start; answers once the database
                                 opened or was refused
dispatch()    actor.rs:209-217   clones the actor out of the slot
actor_slot()  actor.rs:219-224   the static's lock
tests on the static: a_command_before_the_first_start_is_core_unavailable
              (:1172), a_start_over_storage_without_the_log_... (:1185)
              and refusal_of_start's callers (:1195-1229); each needs
              the slot empty
a dead actor in a test: FakeStore::falling_over() panics the thread on
              its first store read (a_panic_..., :1159)
```

## Implementation strategy

1. A seam: the slot's logic (`start`, `dispatch`, the lock) runs over
   a slot passed in, and the module-level `start`/`dispatch` call it
   with `ACTOR`. Their signatures stay, since `api.rs` calls them.
2. `start()`: when the actor in the slot is dead before the
   re-subscribe is posted, spawn a fresh one with this call's path,
   sink and store, and fill the slot only if it opened. The executor
   picks how the dead actor is told apart, and how the sink and store
   stay usable (checked before the post, or handed back by a failed
   post).
3. A live actor re-subscribes exactly as today.

## Files to modify

```yaml
core/bindings/flutter/src/actor.rs:
  start(), dispatch(), actor_slot(), Actor::resubscribe/post as the
  seam and the respawn need; the doc comments on ACTOR and start();
  the tests module
core/doc/architecture/bindings.md:
  :728-733, the paragraph on recovering from a dead actor
```

## Task checklist

1. Check the assumptions below against the tree.
2. Build the seam (strategy 1). The existing tests keep their claims.
3. Change `start()` (strategy 2).
4. Tests, over a slot the test owns. Each must fail on 6f0ea8a6's
   `start()`, or on a `start()` that always respawns, as marked:
   - one `start()` over a dead actor answers `Ok`, and a command
     dispatched through the slot afterwards is answered by a live core,
     not `Stopped` (fails on 6f0ea8a6);
   - that fresh core's events reach the sink this `start()` handed
     over (fails on 6f0ea8a6);
   - a `start()` over a live actor keeps its session and opens nothing
     at the path it is given (fails on an always-respawn);
   - a fresh start over a dead actor that the database refuses answers
     that refusal, and the next `dispatch` answers `NotStarted` (fails
     if the dead actor is put back).
5. `bindings.md:728-733`: one `start()` recovers; the race of row 3,
   and that it answers `Stopped`; why a respawn is not a silent new
   session (row 1); the tests that cover it. Drop "untested by
   design". Keep the `NotStarted` paragraph after it true.
6. `actor.rs` comments on `ACTOR` and `start()`: what a call does on a
   dead actor.
7. Run the product checks.

## Boundaries

- Do not edit `api.rs`. Its doc comments are copied into the
  generated Dart (`mobile/packages/keepclone_core/lib/src/rust/api.dart`),
  so an edit needs a regeneration, and F154 regenerates now. Its
  `CoreUnavailable` doc becomes true as it stands.
- Do not touch `frb_generated.rs`, `mobile/`, `keepclone-core` or any
  other crate.
- Do not touch the loop (`Serving::run`, `Serving::serve`), the
  `Envelope` variants or the mailbox's order: the re-subscribe stays
  behind what was sent before it (T052).
- `start()` holds the slot's lock for the whole call; `dispatch()`
  still drops the guard before it awaits.
- No test leaves the static `ACTOR` filled.
- A new type in the crate takes a bare name that is in neither `api.rs`
  nor `keepclone-core` (bindings.md, "A type's bare name has to be
  unique across everything scanned").
- A hung actor (alive, not serving) is out of scope: `start()` still
  waits on it.

## Definition of done

Product checks:

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
```

No mobile check, no regeneration: no Dart and no `api.rs` change. No
device step: on a phone the path is reached only by a core panic
followed by a hot restart, and the slot tests drive the same code.

Assumptions about the tree, to check before the first edit:

- `actor_slot()` is called only from `start()` and `dispatch()`.
- `api.rs` reaches the slot only through `actor::start` and
  `actor::dispatch`.
- The Dart side calls the bindings' `start` only from
  `BridgeCoreClient.starting`, once per isolate.
- No `[profile]` in `core/Cargo.toml` sets `panic = "abort"`, so a
  panic ends the actor thread and not the process.
- A panicked actor thread has dropped its mailbox by the time a test's
  next post is made (`a_panic_on_the_actor_thread_answers_rather_than_hanging`).

## Risks

- The fresh core opens the database while the dead thread's connection
  may still be closing: the mailbox can drop during the unwind before
  the session does. A refused or flaky open in the first test would
  show it.
- A dead actor in a test prints its panic to stderr; that is not a
  failure.
- T055 (executing) changes no actor or bindings file by its plan; a
  rebase over it should not conflict here.
