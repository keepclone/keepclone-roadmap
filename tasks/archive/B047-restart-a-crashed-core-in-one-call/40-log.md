# Log: B047

## Execution

Executed under a lead, in the slot `agent3`, on the branch
`fix/B047-restart-a-crashed-core-in-one-call` cut from main b47e736e.

### The plan's assumptions, at b47e736e

```yaml
main moved since the plan (6f0ea8a6): no file under core/bindings,
  core/doc/architecture/bindings.md, core/Cargo.toml or the shell's
  start call changed (git diff --stat 6f0ea8a6 b47e736e over those
  paths is empty)
actor_slot() called only from start() and dispatch(): held (grep)
api.rs reaches the slot only through actor::start and actor::dispatch:
  held (api.rs:72, :91 are the only actor:: calls)
the Dart side calls the bindings' start only from
  BridgeCoreClient.starting: held (bridge_core_client.dart:60, through
  core_bindings.dart's start)
no [profile] sets panic = "abort": held (no [profile] in
  core/Cargo.toml or the binding's Cargo.toml)
a panicked actor thread has dropped its mailbox by the next post:
  holds only after a wait. A dispatch can answer Stopped (its reply
  channel dropped during the unwind) before the inbox itself is
  dropped. The tests' dead-actor helper therefore waits until the
  mailbox reports closed before it hands the slot over, rather than
  relying on the order
```

### Choices the plan left to the executor

- How a dead actor is told apart: `UnboundedSender::is_closed()`,
  checked before the re-subscribe is posted (`Actor::is_alive`). The
  other way, taking the sink and store back out of a failed send's
  `SendError`, covers the same window less a few instructions and
  changes `post`'s shape; not worth it.
- The seam's shape (row 4): no new type. `start_in` and `dispatch_in`
  take `&Mutex<Option<Actor>>`; `start` and `dispatch` call them with
  `ACTOR`. `ACTOR` became a plain `static Mutex` (`Mutex::new` is
  `const`), so `OnceLock` went. A new type would have needed a bare
  name unique across `api.rs` and `keepclone-core`.

### Dead end

`dispatched_through`, the tests' bounded dispatch, first built
`tokio::time::timeout` outside the runtime and panicked with "there is
no reactor running". Building it inside `block_on` fixed it.

### The live-actor test's store

With `holding_both` the re-subscribed session raised no event on the
second `Start`: the phase stayed `Enrolled` and a phase is raised only
when it changes. The test uses `holding_nothing`, as
`a_second_start_re_subscribes_and_re_installs_the_store` does, so the
new sink sees the phase move to `NoAccount`.

### Noticed, outside the Boundaries

`api.rs`'s doc on `start` (lines 31-38) still says the core is started
"if this is the first call" and that `database_path` "is read by the
first call only". After this change a call over a dead thread also
starts the core and reads the path. `api.rs` is forbidden (its docs are
copied into the generated Dart). Named under Follow-up in the result.

## Review round 1 — reviewer, 2026-10-10

Reviewed in the slot `agent3`, detached at b5758e1d, base b47e736e.
Exit: **accept**. Two low findings, neither breaks a criterion.

### Gates, run on the final tree

```yaml
cargo fmt --check: clean
cargo clippy --all-targets -- -D warnings: clean (exit 0)
cargo test --no-fail-fast: 1793 passed, 0 failed, 59 ignored, over
  101 test binaries
cargo test -p keepclone-flutter --lib actor: 20 runs, 19 passed each,
  0 failed (some runs in parallel with each other)
```

### Mutations, each a temporary edit of start_in's match, restored

```yaml
base logic (the is_alive guard removed):
  one_start_over_a_dead_actor_...: FAILED, unwrap on CoreUnavailable
    { kind: Stopped }
  a_fresh_start_the_database_refuses_...: FAILED, left: Stopped,
    right: JournalModeRefused
always spawn (guard made false):
  a_start_over_a_live_actor_...: FAILED, "a re-subscribe opened a
    database at /tmp/keepclone-actor-...-10.sqlite"
dead actor put back when the fresh start is refused (the plan's
  mutation for that test):
  a_fresh_start_the_database_refuses_...: FAILED, left: Stopped,
    right: NotStarted
```

### The five cases, from actor.rs at the tip

```yaml
1 dead thread, inbox closed: is_alive is false, spawn; Ok only once
  the database opened. Shown by the first test
2 thread panicked, inbox not yet closed: is_alive is true and the
  re-subscribe is posted. Either the send fails (Stopped) or the
  receiver's drop drains the envelope, which drops its answer channel
  (Stopped). Both leave the slot empty. No Ok over a dead core.
  Probe (temporary test, removed): 300 rounds of a start_in made right
  after the panic's Stopped, without waiting for the inbox: 300
  answered Ok and served Start, 0 answered Stopped; none answered Ok
  over a dead core
3 two starts racing: the lock is held for the whole call; the second
  finds the fresh live actor and re-subscribes it (its sink wins), or
  an empty slot after a refusal and spawns itself
4 dispatch during a fresh start: blocks a runtime worker on the lock
  for the database open, then serves on the fresh actor; one that took
  the lock first answers Stopped from the dead one (plan row 5)
5 fresh start refused: the dead actor was taken out before the spawn,
  so the slot is empty; the next dispatch answers NotStarted, the next
  start spawns again
```

### Boundaries

`git diff b47e736e` touches only `actor.rs` and `bindings.md`;
`api.rs`, `frb_generated.rs`, `mobile/` and `core/crates` are untouched.
The loop, the `Envelope` variants and the mailbox are unchanged.
`dispatch_in` drops the guard before it awaits. No new type. The only
tests on `ACTOR` (`a_command_before_the_first_start_...` and the three
callers of `refusal_of_start`) never fill it. `bindings.md` is true at
the tip, narrates no history, and states the untested window.

### Findings

1. Low. `api.rs:30-37`, the doc on `start` copied into the generated
   Dart, still says `database_path` "is read by the first call only".
   The result names this under Follow-up and says it fits U015 or F154,
   but neither task carries it (`grep -rln "B047\|first call only"`
   over both task directories finds nothing). Outside this task's
   boundaries; it needs a carrier.
2. Low, already true at the base, reasoned from tokio 1.53.1's source
   and not reproduced. `UnboundedSender::send` counts the message
   (`inc_num_messages`) before it writes it (`chan.send`). If the
   receiver closes and drains in between, the envelope stays in the
   channel until the channel itself is dropped. `start_in` still holds
   the actor while `resubscribe` waits on `done.recv()`, so that wait
   never ends and the slot's lock stays held. So in the window of plan
   row 3, `start()` can hang instead of answering `Stopped`, as
   `bindings.md` and `start`'s doc say it does. The window is a few
   instructions wide and needs a panic and a `start()` at the same
   moment.
- 2026-10-10 lead: review round 1 at b5758e1d, exit accept, 2 low findings, neither breaking a criterion: the api.rs doc on start ("read by the first call only") goes to F154's regeneration as a one-line fold; the few-instructions hang window in row 3 (tokio counts a message before it writes it) is at the base too, debug hot restart only, not reproduced: noticed, not filed. No RFC. The reviewer ran the gates, 20 actor runs, three mutations and a 300-round probe in slot agent3.
