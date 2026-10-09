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

## Review round 1 (2026-10-10, at bfe1e0bf, base d2f62a40)

Exit: back. Two findings, both on the page's description of the run.

Checks run by the reviewer at bfe1e0bf:

```yaml
git diff --stat d2f62a40..bfe1e0bf:  core/doc/architecture/bindings.md alone
cargo fmt --check:                   clean
cargo clippy --all-targets -- -D warnings:  clean
cargo test --no-fail-fast:           1777 passed, 0 failed, 58 ignored
cairn arch check:                    no findings
cairn context core/bindings/flutter/src/actor.rs:
  lists "`start()` is idempotent, and a hot restart is what makes it so"
device measurement:                  not rerun (no device in review)
```

The three reasons, read against actor.rs at bfe1e0bf: true. The loop
awaits `serve` for each envelope before the next `recv` (:383-387).
`dispatch` locks the slot only in its first statement, to clone the
actor (:213-215). `actor_slot()` is called from `start()` (:194) and
`dispatch()` (:213) only. `BridgeCoreClient` chains both the lane and
the three outside it on `_lastAnswered`, which starts as `started`
(bridge_core_client.dart:38-42, :124-138).

Finding 1 (blocks): bindings.md:675-677 describes the 20 counted
restarts as "a new note typed into without pause". This log (:72-73)
says the counted run stopped typing 0.3 s after the signal, more than
a second before the swap. At the moment `start()` ran, nothing was
being typed. The page should say what the run did.

Finding 2 (blocks, same fix): the plan's third Risk names a dispatch
the old isolate sends during its teardown as "what the count
measures". The counted 20 restarts avoided typing at the swap, so that
case rests on the earlier run: 9 restarts typed through the swap, then
33 with little or no input landing. The page lists those 42 only as
"the host loaded". It should say which run typed through the swap,
and why the counted one did not (the not-responding dialog).

Not blocking:

- bindings.md:692 "No command can meet that lock in the app": reason 2
  is an order in time (the task takes the lock within microseconds; the
  new `start()` runs about a second later), not a guarantee. The page
  states it as such; the heading reads stronger than the reason.
- bindings.md:686: 390 ms is the slowest keystroke's wait behind the
  seal step (application-api.md:1963), not the step's own measured
  length. Close enough to stand.
- The probe was removed before review, so its placement is judged from
  this log only: it logged on `start_held_at_entry` or a wait of 50 µs
  or more, and 9 waits outside a hold were logged, so a dispatch inside
  a hold would have shown.

- 2026-10-10 lead: review round 1 at bfe1e0bf, exit back, 2 blocking doc-text findings (the page says the counted restarts typed "without pause" while the log says typing stopped 0.3 s after the signal; the page does not say which run typed through the swap) and 2 wording nits, no RFC; the reviewer could not rerun the device measurement and judged it from the log. Round 2 to the same executor.

## Round 2 (2026-10-10)

Doc text only, amended into the one commit, whose body now says the
same of the runs; new tip 3a45aecd.

- Finding 1: the yaml block now has two runs, each saying what it did.
  Run 1 (the 20 counted) types 3 s, sends the restart and stops typing
  0.3 s later, so no key is typed when `start()` runs.
- Finding 2: run 2 (42 restarts) is the one that typed through the
  swap: 9 restarts so, then the not-responding dialog and 33 with
  little or no typing. The block says why run 1 stopped, and that a
  dispatch from the old isolate during its teardown was measured in
  those 9 restarts only.
- Nit :692: now "No command met that lock in 62 restarts, and the
  timing leaves no room for one in practice"; the heading and the
  sentence at :609 say "in 62 hot restarts" too, and reason 2 says it
  is an order in time, not a guarantee.
- Nit :686: 390 ms is now named as the slowest keystroke's wait behind
  the step that sealed 500 owed notes.

`cairn arch check`: no findings. No device, no stack this round.

## Review round 2 (2026-10-10, at 3a45aecd, base d2f62a40)

Exit: accept. Both findings closed; both nits closed.

```yaml
git diff --stat d2f62a40..3a45aecd:  core/doc/architecture/bindings.md alone
git diff bfe1e0bf 3a45aecd:          bindings.md text only, :609-717
cairn arch check:                    no findings
cairn context core/bindings/flutter/src/actor.rs:
  lists "`start()` is idempotent, and a hot restart is what makes it so"
Rust checks:  not rerun; no Rust file differs from round 1, where fmt,
              clippy and test (1777 passed, 58 ignored) were clean
```

- Finding 1, closed: run 1 now says typing stopped 0.3 s after the
  signal and the swap came 1.1 s or more after it, as this log says
  at :72-73.
- Finding 2, closed: run 2 says 9 restarts typed through the swap, then
  the dialog and 33 with little or no typing, and that the old
  isolate's teardown case rests on those 9 only. Matches :67-71. The
  page puts "host load about 9" on all of run 2; this log puts it on
  the 33 after the dialog. Not blocking.
- Nit :692, closed: "met that lock in 62 restarts", and reason 2 ends
  "an order in time, not a guarantee". True against actor.rs:213-215:
  the lock is taken in `dispatch`'s first statement.
- Nit :686, closed: 390 ms is named as the slowest keystroke's wait
  behind the seal step, as application-api.md:1963 says.

- 2026-10-10 lead: review round 2 at 3a45aecd, exit accept, 0 blocking findings, 1 nit (in the result's Noticed), no RFC; the reviewer could not rerun the device measurement and judged it from the log, which it says. Then rebased by the lead onto 4ce851e0 (T053, other pages) with no conflict; the tip is 6f0ea8a6; docs only, so the lead reran the cairn checks and no test suite. Accepted at 6f0ea8a6. The emulator holds this branch's debug build (the same shell code as main) and an account on a stack that is gone.
