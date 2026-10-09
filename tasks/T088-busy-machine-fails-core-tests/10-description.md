# Stop a busy machine failing the core's ordinary test run

# Abstract

Two timing tests in the core's ordinary test run compare how long a step
takes late in a session with early on, and fail when the shared machine
is busy with other builds although the code has not changed. This has
turned an executor's done check red, and made a reviewer's deliberate
break look caught when it was not. The ordinary run should answer only
for the code, with each test's claim still held by a test that does not
depend on timing.

# Context

- **Where the guards are.** `a_tick_costs_the_same_late_in_a_session`
  (late tick <= 2x early) and
  `the_count_a_keystroke_runs_costs_the_same_late_in_a_session` (late
  count <= 2x early). `doc/toolbox.md`'s keystroke row says so: "The two
  tests in the file that are not ignored are the guards ... which run in
  every `cargo test`."
- **The precedent.** B118's reopen guard,
  `a_reopened_note_types_as_fast_as_one_never_closed` (reopened <= 1.3x
  never closed), is already `#[ignore]`d into the measurement row, and
  `reopened_for_editing.rs` in keepclone-document "pins the form that
  decides it in the ordinary suite". A deterministic pin carries the
  claim in the gate; the timing asserts only where the measurement is
  run, in release, with the load read beside it.
- **The deterministic side exists for the tick.** B117 pinned "0 decodes
  a tick" through `note_rows_decoded` (`account_sync.rs`); whether the
  count guard's claim (the open note read from the kept copy, not
  decoded) has an equivalent pin is not checked here.
- **Observed failures**, none caused by the change under test:

  | Task | Guard | Load | Answer |
  | --- | --- | --- | --- |
  | T086 | tick | 11.06 | failed on the base before any edit; passed alone and on the next full run |
  | T084 | tick | 16.2 | "the tick 5.20 ms -> 12.62 ms ... costs 2.43 times"; passed alone and on rerun |
  | T084 | reopen (ignored, measurement row) | 18.2 | "costs 1.54 times"; 0.91 at load 4.0 |

  The third is not the plain gate — that guard is ignored already — but
  it is the same failure in the row that runs it, and the toolbox row's
  own advice is a ±30% band on a shared host.

## Widened, 2026-09-27

A third failure of the tick guard, in a run that is neither of the
above: `T048`'s review ran the suite under a mutation (the `service`
check turned off, which cannot reach the keystroke path), and
`a_tick_costs_the_same_late_in_a_session`
(`keystroke_over_a_session.rs:447-461`, the assert at 456) failed once
with "the tick late in the session costs 2.05 times the first". It
passed in the same review's gate run. The load was not read.

| Task | Guard | Load | Answer |
| --- | --- | --- | --- |
| T048 (review, mutation run) | tick | not read | "costs 2.05 times the first"; passed in the gate run |

What it adds: the guard also answers a reviewer's mutation run, where
a red test is read as "the mutation was caught" — a load failure there
is a false kill, not only a red gate. And 2.05 sits just past the 2x
bound, so a loosened bound would have held this one; the loosen option
has one more data point for it and none against.

## Decided, 2026-10-03

Decided: `#[ignore]` both guards into the measurement row, as B118's
reopen guard, and carry each claim in the ordinary run by a pin that
counts work rather than time (the maintainer, in the workflow retro of
2026-10-03). T024's executor already pinned one such claim by counting
decodes instead of timing. The same failure kept arriving from other
tasks: B050, T072's review, B180 and the B109 measurement each read a
red timing guard at a host load between 9 and 30.

Two more since, both while another cargo build ran on the same host,
both green alone:

| Task | Guard | Answer |
| --- | --- | --- |
| T115 (review round 2, gate) | tick | 1 failed of 1563; passed run alone |
| B183 (review, mutation "every write re-reads") | tick and count | both red under load; both green alone with the mutation in place |

## Decided at preparation, 2026-10-09 (open to veto, `30-plan.md`)

- **The reopen guard's 1.3x bound stays.** It already runs only in the
  measurement row, whose ±30% advice covers a loaded host; T085's plan
  keeps the file's guards and thresholds as they are.
- **Both claims already have a deterministic test**, by the count of
  note rows decoded (`note_rows_decoded`): the tick in
  `application_sync.rs` and `application_index.rs`, the count after a
  keystroke in `application_index.rs`. This task shows each one red
  with the kept copy bypassed, and writes a test only where none is.
- **Only the comparison of one timing with another is in scope.** The
  adapter's `request_bounds.rs` asserts that a 300 ms timeout ends a
  request within 2 s; it has not failed, and it checks that a bound
  fires, not that a cost stays flat.

# Goal

`cd core && cargo test` answers only for the code: no test in the
ordinary suite asserts a wall-clock ratio that the shared host's load can
push past its bound, and each claim those guards made is still held
somewhere that fails when it breaks.

# Acceptance Criteria

1. No non-ignored test in the core's ordinary suite compares one
   wall-clock timing with another; the two timed guards are ignored and
   assert when the keystroke measurement row runs them.
2. Each guard's claim — the tick decodes nothing of the open note late in
   a session; the count after a keystroke reads the open note from the
   kept copy — has a deterministic test in the ordinary suite, seen red
   with the kept copy bypassed.
3. `doc/toolbox.md`'s keystroke row says that its three guards assert
   only when the row is run, and which ordinary-suite tests hold their
   claims; every page that says the two guards run in every `cargo test`
   says so no longer.
4. `cd core && cargo test` passes, and `cargo fmt --check` and `cargo
   clippy --all-targets -- -D warnings` are clean.

# Evidence

At main `2b7ba28`:

- `core/crates/keepclone-core/tests/keystroke_over_a_session.rs:408-428`
  — the count guard, not ignored (added by `e6a87a6`, Closes B109).
- `core/crates/keepclone-core/tests/keystroke_over_a_session.rs:439-455`
  — the tick guard, not ignored (added by `26eabe0`, Closes B117).
- `core/crates/keepclone-core/tests/keystroke_over_a_session.rs:467-486`
  — the reopen guard, `#[ignore = "30-40 s in debug: doc/toolbox.md runs
  it with the measurement"]`.
- `doc/toolbox.md:303-343` — the keystroke measurement row, naming the
  two guards that run in every `cargo test` and the ±30% band.
- T086's `40-log.md`, the gate entry: the tick guard failed on the base
  at load 11.06.
- T084's `40-log.md`, "Gate" (tick guard, load 16.2, 2.43x) and
  "Measurement" (reopen guard, load 18.2, 1.54x; 0.91 at load 4.0).
- T048's `40-log.md`, the review's "Outside T048" (tick guard, 2.05x,
  mutation run; passed in the gate run).

At main `31194dff` the guards have moved:

- `keystroke_over_a_session.rs:405-436` the count guard, `:438-461` the
  tick guard, `:463-490` the reopen guard (ignored); `:1-18` the
  module comment naming the two that run in every `cargo test`.
- `doc/toolbox.md:321-326`, the keystroke row's sentence on the guards.
- T115's `40-log.md`, "gates on the tip" (tick guard, passed alone).
- B183's `40-log.md`, the review's mutations (both guards under load).
