# Log — T105

- 2026-10-13 prepared from main cec38c62 under a lead; depends_on T103 set by the lead (V9). Runs after T103 lands.

## Execution, 2026-10-18

Under a lead. Branch `test/T105-catch-database-deleted-under-open-connection`
cut from d1cc4349 in the agent3 slot. The lead runs `roady task start`
and `roady task review` and commits the store.

### Assumptions, checked at d1cc4349 before the first edit

```yaml
- assumption: T103 has landed; the binding's lib.rs declares the guard
    under #[cfg(test)] and actor.rs's test Database holds it
  held: yes
  shown_by: git merge-base --is-ancestor a3fd0a86 d1cc4349 (exit 0);
    core/bindings/flutter/src/lib.rs:19-21 the #[cfg(test)] #[path]
    module; actor.rs:1665-1684 `file: TemporaryDatabase`,
    `TemporaryDatabase::new("keepclone-actor")`. T103 landed as
    a3fd0a86 (rebased 3f84e811), the only commit on actor.rs or lib.rs
    since cec38c62
- assumption: the guard file is as at cec38c62 (last changed by e2abd23e)
  held: yes
  shown_by: git log on the file at d1cc4349 lists e2abd23e alone
- assumption: the guard is included by #[path] from the eight places in
    Analysis and no other
  held: yes
  shown_by: grep for `temporary_database.rs` in core/**/*.rs finds the
    eight #[path] lines (storage lib.rs and tests/storage.rs; sync
    tests/support/mod.rs; core tests/storage.rs, live_session.rs,
    support/mod.rs, support/two_devices.rs; binding src/lib.rs and
    tests/second_device.rs) and one doc mention in storage_fault.rs
- assumption: no test outside the actor tests holds a Storage or a
    Session on a thread other than the one that drops its guard
  held: yes, including the test files added since cec38c62
    (application_unreadable_settings.rs, live_restore.rs, restore.rs)
  shown_by: grep for thread::spawn, thread::scope, std::thread,
    tokio::spawn and spawn_blocking over core/crates and core/bindings:
    plain_http.rs (a socket server thread, no Storage), redirects.rs
    and request_bounds.rs (tokio tasks serving sockets),
    live_convergence.rs (a sleep), note_index.rs (scoped, product
    code) and actor.rs. None hands a Storage to another thread
- assumption: no actor test fills the process slot ACTOR
  held: yes
  shown_by: `&ACTOR` appears only in `start` and `dispatch`
    (actor.rs:221, 229), the facade api.rs calls; the tests go through
    start_in/dispatch_in with their own slot
- assumption: the plan's references to T103's change (3f84e811,
    actor.rs `mod tests`)
  held: yes, as a3fd0a86; the tree is followed, which matches the plan's
    description
```

### What reading did not find: one V10 site

The first full run with the check had one red binary,
`keepclone-core --test application_view_follows`: 5 of 12 failed with
the guard's message, all through the `Broken` fixture. Its struct
declared `_database: TemporaryDatabase` as the first field. Struct
fields drop in declaration order, so the guard dropped before the
`Shell` holding the connection. Plan's grep for threads could not find
this: the connection is on the same thread, and the order is a field
order, not a `let` order. Fixed as V10 says: the field moved to last,
with a comment saying why; no assertion touched. After the move the
binary passes 12 of 12. A grep for every struct field of type
`TemporaryDatabase` found no other one declared before what opens its
file (rejoin.rs's `database` precedes `phone`, which is a different
device).

The binding's 24 actor tests passed on the first run with the check,
unchanged, as V5 predicted.

### Small departures from the plan

- The message starts with the guard's path, then names the file the
  handle was over: the first run showed the open file found first is
  often the `-wal`, so "the path" in the message is the guard's own.
- Only the test that expects the failure is `#[cfg(target_os =
  "linux")]`. The other two (another thread closes; an unwind) hold on
  any system, so they run everywhere.
- `files_of` was pulled out of `written` in `storage.rs` so the new
  tests name the three files the same way; `written` behaves as before.

### Mutations (each reverted; the slot is clean at the tip)

```yaml
M1 the guard never panics (left_open filtered away):
  a_guard_dropped_under_an_open_connection_fails_once_its_files_are_gone
  FAILED, "expected a panic, and nothing panicked"; 35 passed 1 failed
M2 no wait (the bound compared against Duration::ZERO):
  storage: a_connection_another_thread_closes_soon_after_the_drop_fails_nothing
    FAILED; 35 passed 1 failed
  binding lib: 5 actor tests FAILED (a_start_over_a_live_actor_keeps_its_
    session_and_opens_nothing, a_second_start_re_subscribes_and_re_installs_
    the_store, an_adapter_that_threw_is_a_refusal_and_not_a_panic,
    one_start_over_a_dead_actor_starts_a_core_that_serves_its_sink,
    a_command_puts_its_events_on_the_sink_before_it_answers); 19 passed
M3 the check also runs during an unwind (`false && panicking()`):
  storage binary aborted, "panic in a destructor during cleanup",
  SIGABRT; no test result printed
M4 panic before removing the files:
  the open-connection test FAILED on its files assertion: all three of
  .sqlite, -wal, -shm still present
M5 a real test drops its guard under an open connection
  (a_row_written_before_closing_is_read_after_reopening, `drop(database)`
  after the reopen):
  tip guard: FAILED with the guard's message naming the path
  base guard (d1cc4349): passes, the failure invisible
M6 the view-follows fixture's field order as at the base:
  tip guard: 5 of 12 FAILED (the first full run)
  base guard: 12 of 12 pass, the failure invisible
```

The storage binary takes about 5.4 s at the tip and 5.3 s with the
base guard: the open-connection test's wait overlaps a test that was
already that long, so the suite's time barely moves.
- 2026-10-18 lead, review round 1: exit accept (0 findings; nit: the guard file is included from nine places, not eight). Gates, six mutations and two probes of the reviewer's own rerun; every check could run but a test run off Linux. Tip 28dcc0ac.
