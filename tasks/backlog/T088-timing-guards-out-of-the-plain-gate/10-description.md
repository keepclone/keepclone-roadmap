# Keep the shared host's load from failing the plain cargo test gate

# Abstract

`core/crates/keepclone-core/tests/keystroke_over_a_session.rs` has two
guards that are not `#[ignore]`d and so run in every `cd core && cargo
test`: the tick guard (B117) and the count guard (B109). Both assert a
wall-clock ratio, late in a session against early, in a debug build. The
host is shared with other agents' builds, and under load the ratio goes
past its bound while the code is unchanged: the plain gate turns red for
a reason that is not the change being gated. Make the ordinary suite
deterministic again.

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

## Open questions

- **Ignore or loosen** (the maintainer's call):

  | Option | For | Against |
  | --- | --- | --- |
  | `#[ignore]` both, as B118's reopen guard; deterministic pins carry the gate | The gate never answers the host's load; matches the existing precedent | A regression in cost shows only when someone runs the measurement row; each claim needs a pin that fails when the kept copy is bypassed |
  | Loosen the bound (e.g. 2x -> 3-4x) and keep them in the gate | Still catches a gross regression (B117's base was 3.49x) | Still load-dependent, just less often; a looser bound may no longer catch the regression it was written for |

  A third is possible — keep them in the gate but retry once, or read
  the load and skip above a threshold — at the price of a test that
  sometimes does not test.
- **The reopen guard's bound in the measurement row** (1.3x) failed at
  load 18: in scope, or left to the row's ±30% advice?

# Goal

`cd core && cargo test` answers only for the code: no test in the
ordinary suite asserts a wall-clock ratio that the shared host's load can
push past its bound, and each claim those guards made is still held
somewhere that fails when it breaks.

# Acceptance Criteria

1. No non-ignored test in the core's ordinary suite asserts a wall-clock
   bound that load alone can break — or, if loosening is chosen, the
   bound is one the observed loaded runs (table above) stay inside, with
   the margin stated.
2. Each guard's claim — the tick decodes nothing of the open note late in
   a session; the count after a keystroke reads the open note from the
   kept copy — has a deterministic test in the ordinary suite, seen red
   with the kept copy bypassed.
3. `doc/toolbox.md`'s keystroke row says which guards run in the gate and
   which assert only when the row is run.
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
