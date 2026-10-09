# Log

- 2026-10-09 lead: prepared with no signal, readied; kept its own task, not folded into T031. Order: T032 runs before T031 in the core slot (it is one parameter and a test; T031 rebases its comment edit over it). The nit at application-api.md:1257 ("So sync_pass now brings...", history narration) rides in T032's doc edit.

## Execution (core slot, branch fix/T032-open-note-misses-its-sync from 69dc4fa2)

Assumptions under "Definition of done", checked at 69dc4fa2:

- `seal_open_records` is called only from `pass.rs` `refetched`: held
  (grep finds pass.rs:429 and the definition, engine.rs:871).
- It reads the clock once, at its top, and nothing else in it depends on
  the time: held (engine.rs:872; the rest loops over `open_records`).
- `Device` and `Engine` in tests/support/mod.rs are typed to that file's
  `ManualClock`, a tuple struct over `Rc<Cell<i64>>`: held (mod.rs:51,
  :94-103). No test reads its `.0` field, so it became a struct with
  named fields without touching any test file.
- `Device::pass` runs `sync_pass`, not the exit flush: held (mod.rs:236).
- A note created, opened and typed into with no clock advance is not due
  by the cadence: held; the new test fails on the old code (below).
- The trap is in application-api.md and binds pass.rs and engine.rs:
  held (:1257; `cairn context` names it for both files).

The new test on the unchanged engine (clock ticking 1 ms per reading):

```text
test an_open_notes_edit_goes_out_with_the_pass_that_brought_it_due ... FAILED
thread 'an_open_notes_edit_goes_out_with_the_pass_that_brought_it_due'
  panicked at crates/keepclone-sync/tests/cadence.rs:85:5:
assertion failed: !server.rows_of(&note_id).is_empty()
test result: FAILED. 6 passed; 1 failed
```

After the change the same command passes 7 of 7, so the tick does not
trip another time rule in the pass (plan risk 2).

- 2026-10-09 lead: executor tip aea760ac, one commit over 69dc4fa2 (main); no signal. Review waits for a free core slot (agent3 holds T033).

- 2026-10-09 lead, review round 1: exit accept, 0 blocking findings, 1 note (the doc paragraph on seal_open_records was added, as the plan asks), no RFC; the reviewer ran every probe itself in the agent3 slot. Tip aea760ac, one commit over 69dc4fa2 (main); accepted.
