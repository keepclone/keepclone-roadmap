# Log: T052

## Preparation (2026-10-09, at f3c63e77)

The task was filed when a sync pass ran inside its command and held the
mailbox to the end. Since F150 and F151 a pass answers `Accepted` and
waits on the network outside the mailbox, so a re-subscribe waits for
one step, not a sync. Since B137 the shell sends nothing before
`start()` answers, so no command from the new isolate meets the lock.
The Goal and the criteria were rewritten around a measurement, with a
bar that decides whether the code changes.

Freeing the lock cannot make any command answer sooner: a command past
the lock posts behind the same envelope and waits there. What it would
save is a runtime worker blocked for the hold, per command that meets
the lock. That is why the plan expects the docs-only outcome.

- 2026-10-09 lead: readied. Rows 1 to 10 are the lead's decisions, open to veto. The preparer reported that the premise (every command waits for the whole sync) no longer holds since B137, F150 and F151; the lead takes row 1 (measure on emulator-5554 over 20 hot restarts, then 2A docs-only unless a dispatch waits 16 ms or more) rather than cancelling, since the task exists to put those figures on record. Not an RFC: no user is affected either way. Runs after F124; needs a core slot (the probe build) and the emulator, one agent on it at a time.

## Execution (2026-10-10, branch test/T052-restart-holds-up-every-command from d2f62a40)

Under a lead: the lead started the task, holds the emulator lock and
puts the task up for review; this session committed in the repository
on the lead's permission and wrote nothing else in the store.

Assumptions, checked against d2f62a40:

- `actor_slot()` is called only from `start()` and `dispatch()`: held
  (actor.rs:194, :213).
- `BridgeCoreClient` chains every send, the three outside the lane
  included, on `start()`'s answer: held (bridge_core_client.dart:38-42,
  :124-138).
- Nothing in `mobile/lib` spawns an isolate or a background runner:
  held (grep for `Isolate.`, `compute(`, workmanager finds none).
- `start` is `wrap_normal` and `dispatch` `wrap_async`: held
  (frb_generated.rs:537, :261).

### Measurement

The probe (removed, never committed) wrote to a file beside the
database, read with `run-as`: per `start()`, the lock wait, the
re-subscribe and the hold; per `dispatch`, a line when it waited 50 µs
or more for the lock or when `start()` held it at entry. Build: the
release core library from d2f62a40 plus the probe, through `cargo ndk`
into `jniLibs`, under `fvm flutter run --debug`; an account made on a
stack of this task's own (`keepclone-t052`, port 8152, `adb reverse`).

The figures that count, 20 restarts at least 11 s apart, each sent
3 s into typing a new note with the app's sync running (the server's
highest sequence number went from 9 to 84 over the runs, so pushes
happened):

```yaml
hold per restart:  median 0.16 ms, longest 0.38 ms
dispatches meeting the lock while start() held it: 0
longest any dispatch waited for the lock: 0.20 ms, start() not holding
dispatches per restart cycle: 105-145 (the typing landed every time)
```

Verdict: no dispatch reached 16 ms, none met the hold at all. 2A.

Dead end, kept because it costs the next measurer time: typing through
the moment of the restart raises Android's not-responding dialog. A
key event in flight when the isolate is swapped is never answered;
after 5 s Android reports the app as not responding (logcat: "Input
dispatching timed out ... Waited 5000ms for KeyEvent"), and from then on
input is lost. The first run typed through the restart: 9 restarts went
clean, then the dialog came, and the 33 restarts after it were taken
with little or no typing landing (host load about 9). Those 42 still
count for the lock: longest hold 11.9 ms, 0 dispatches meeting it, the
longest lock wait 3.5 ms with `start()` not holding it. The run that
counts stops typing 0.3 s after the signal, more than a second before
the swap (flutter reported each restart at 1.1 s or more).

### Decision and change

2A: `core/doc/architecture/bindings.md` only. The section "`start()`
is idempotent" gains the figures, the three reasons no command meets
the lock, and why freeing it answers nothing sooner; its trap now binds
`actor.rs` too, since `start()` is in that file and B047 will edit it.
The sentence at :606-613 no longer names T052; it says why the case is
not reached.

Branch tip: bfe1e0bf.
