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
