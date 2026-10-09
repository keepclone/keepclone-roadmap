# Plan — T088

Prepared under a lead, without the maintainer, at main `31194dff`.
Nothing was built or run; every figure below is quoted from the docs.

## Open to veto

| # | Default taken | Why | The alternative |
| --- | --- | --- | --- |
| V1 | **Ignore and pin**: both guards get `#[ignore]` and assert only in the keystroke measurement row; the ordinary run holds each claim by a count of note rows decoded. | The maintainer decided it on 2026-10-03. Of the shapes weighed below, it is the only one that keeps a claim provable in the gate and cannot go red on load. | A ratio against a baseline taken in the same run (see the table under Implementation Strategy). |
| V2 | **The existing decode pins carry the claims** (Analysis). The task proves each red with the kept copy bypassed, and writes a test only for a claim whose pin stays green. A new pin goes in `application_index.rs`. | Both claims are already pinned by `note_rows_decoded`, through the application. `application_sync.rs` is B136's file (in progress). | Write a dedicated pin in `keystroke_over_a_session.rs` beside each guard, on the guard's own setup. |
| V3 | **The reopen guard keeps 1.3x** and its arm. | It already runs only in the row, whose ±30% advice covers a loaded host. T085's plan keeps the file's guards and thresholds as they are. | Loosen it to 1.5x, or read it against the load. |
| V4 | **A reason string of the guards' own**, e.g. `#[ignore = "a wall-clock ratio a loaded host breaks: doc/toolbox.md runs it with the measurement"]`. The existing reason strings stay as they are. | A reader of `--list --ignored` sees why a guard is not in the gate. T085 copies the measurement arms' string for its arms. | Reuse the reopen guard's string. |
| V5 | **`request_bounds.rs` stays.** Its `took < 2 s` asserts check that a 300 ms timeout fires at all; none has failed. | AC1 is about comparing one timing with another, which is what failed. | Move those asserts out of the gate too. |
| V6 | **The rule is one sentence in `doc/toolbox.md`'s `cargo test` row**: a test that compares timings is ignored and run by its measurement row, and its claim is held in the gate by a count. | The row already lists what is ignored and why. No ADR covers test placement. | An ADR, or a grep in the toolbox gate that refuses `Instant` in a non-ignored core test. |
| V7 | **The keystroke row says to read the load** (`uptime`) beside a guard that fails, and to run it again at a lower load before calling it a regression. The guards print nothing new. | Three of the observed failures were read at loads 11-18; the row already gives a ±30% band. | Each guard prints `/proc/loadavg` itself (Linux only). |
| V8 | **Order with T085**: T088 lands first and T085 rebases onto it. Whichever lands second rebases. | T088 is small and fixes the gate every executor runs. T085 waits for a phone. | T085 first; T088's edits rebase onto its new arms and row text. |

## Held for the maintainer

Nothing. The fork with weight (ignore and pin) was his on 2026-10-03.

## Analysis

The two guards, both not ignored, at the account, in memory, one note,
1,650 keystrokes in a debug build:

```yaml
the_count_a_keystroke_runs_costs_the_same_late_in_a_session:
  where:  keystroke_over_a_session.rs:405-436
  times:  attachments_not_on_device after each keystroke
  asserts: median of keystrokes 1600-1650 <= 2.0 x 0-50
a_tick_costs_the_same_late_in_a_session:
  where:  keystroke_over_a_session.rs:438-461
  times:  sync_pass + transfer_pass every 33 keystrokes
  asserts: median of ticks 44-48 <= 2.0 x ticks 1-5
a_reopened_note_types_as_fast_as_one_never_closed:
  where:  :463-490, already ignored; its gate pin is
          keepclone-document tests/reopened_for_editing.rs
```

Both ratios compare two windows of one run, so a load spike during
one window and not the other moves the ratio. That is why a same-run
baseline does not remove the failure (table below).

What the guards stand for is a mechanism: the open note's row grows
with every keystroke, and its decode with it (0.24 ms -> 3.0 ms over
1,600 keystrokes), so each step must read the engine's kept copy
instead (`application-api.md`, "The count of pictures not on this
device reads the open note from the kept copy" and "A tick reads the
open note from the kept copy"). The engine counts every note-row
decode (`SyncEngine::note_rows_decoded`, `engine.rs:722`), and
these tests already hold the decodes to zero:

```yaml
the tick:
  - application_sync.rs a_tick_that_moves_nothing_decodes_the_open_note_not_at_all
    (pass, transfer, keystroke; the device holds the open note only)
  - application_index.rs a_tick_that_moves_nothing_decodes_no_note_row_once_filled
  - account_sync.rs a_tick_decodes_an_open_note_many_devices_wrote_not_at_all
the count after a keystroke:
  - application_index.rs a_steady_keystroke_decodes_no_note_row
    (every keystroke restates the status, status.rs:121, which runs
    the count; the open note is never in the index, storage.md:311,
    so the count can only read it from the copy or decode its row)
```

Whether each goes red when the kept copy is bypassed is not known;
that is AC2's proof.

The release figures on `application-api.md` put both ratios well
under 2x (count 0.9 -> 1.1 ms; tick stall 13.9 -> 16.0 ms), so
moving the guards to the release row loses no margin.

Pages that say the two guards run in every `cargo test`, or describe
them without saying where they run:

```yaml
doc/toolbox.md:321-326:                        the keystroke row
doc/toolbox.md:128-130:                        the cargo test row's list of what is ignored
keystroke_over_a_session.rs:1-18:              the module comment
keystroke_over_a_session.rs:405-414, 438-445:  the guards' comments
core/doc/architecture/application-api.md:1487-1491 and 1579-1584
```

## Implementation Strategy

Ignore both guards; point each guard's comment, the toolbox rows and
`application-api.md` at the deterministic pin that holds its claim in
the gate; prove each pin red under a bypass of the kept copy; write a
pin only where one stays green.

Shapes weighed (the lead's list), against the claim "a tick costs the
same late in a session":

| Shape | Claim still provable? | Load-proof? | Verdict |
| --- | --- | --- | --- |
| Ignore and pin (V1) | The mechanism, in the gate, exactly; the cost itself, in release, in the row | Yes | Taken |
| Ratio against a same-run baseline | The cost, in debug | No: the guards already compare two windows of one run, and a spike lands in one of them | Rejected |
| Retry once | The cost | No: two runs under the same load fail alike, and a marginal regression passes on the second try | Hides it |
| `cfg` or a skip under load | Not on the busy host, which is where the gate runs | Skips | Hides it |
| Loosen the bound to 3x | Weaker: lets a real doubling through | Only up to the loads seen so far (2.05, 2.43) | Rejected |

## Files to Modify

```yaml
core/crates/keepclone-core/tests/keystroke_over_a_session.rs:
  #[ignore] with V4's reason on the two guards; their comments name
  the pin that holds the claim in the gate (as the reopen guard names
  reopened_for_editing.rs); the module comment no longer says two
  tests run in every cargo test
doc/toolbox.md:
  the keystroke row: three guards assert when the row runs, the pins
  that hold their claims, V7's load advice; the cargo test row: the
  keystroke measurement and its guards in the ignored list, and V6's
  sentence
core/doc/architecture/application-api.md:
  the two passages that describe the guards say they run with the
  measurement and name the ordinary-suite pin
core/crates/keepclone-core/tests/application_index.rs:
  only if a claim's pin stays green under its bypass (V2)
```

## Task Checklist

1. Check the assumptions below against the tree. A broken one is a
   line in `40-log.md`.
2. For each claim, run its pins with the kept copy bypassed, and log
   which go red. The claims:
   - the count's pin goes red when the count after a keystroke
     decodes the open note's row instead of reading the kept copy;
   - the tick's pin goes red when a step of the tick decodes the open
     note's row instead of reading the kept copy.
   Revert each mutation. Run with `--no-fail-fast`; a red under load
   counts only from a test that asserts a count.
3. Where no pin goes red, write one in `application_index.rs` and
   show it red under the same bypass.
4. Ignore the two guards (V4) and rewrite the comments.
5. Update `doc/toolbox.md` and `application-api.md`.
6. Run the keystroke row once in release, or its three guards by
   name, and log their ratios with the load read beside them.
7. Run the product checks.

## Boundaries

- **No guard or arm changes beyond `#[ignore]` and comments.** The 2.0
  and 1.3 bounds, `WINDOW`, `MARKS`, `STROKES`, `STROKES_PER_TICK`,
  the windows read and every setup stay as they are. T085 and B136 cite
  the guards' figures.
- **No existing `#[ignore]` reason string changes.** T085's arms copy
  the measurement arms' string.
- **`application_sync.rs` and `account_sync.rs` are read, not
  edited.** B136 (in progress) edits `application_sync.rs`.
- **No production code.** `blobs.rs`, `engine.rs`, `note_index.rs`,
  `status.rs` and the tick's steps are mutated only for step 2,
  reverted, never committed. B136 edits `engine.rs`.
- **The other timing tests stay**: `request_bounds.rs` (V5),
  `editor_write_cost.rs`, `show_checkboxes_cost.rs`, the ignored
  `attachments.rs` measurement.
- **No ADR is edited.** Nothing here decides how the system behaves.
- **T085, T087, B136 and B137 are not edited.** A finding for them goes
  into the result's Follow-up.
- No `mobile/`, `backend/`, binding, message or migration change.

## Definition of done

The product checks the paths imply (`doc/toolbox.md`):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo test --release -p keepclone-core \
    --test keystroke_over_a_session -- --ignored --nocapture \
    --test-threads=1
cairn context core/crates/keepclone-core/tests/keystroke_over_a_session.rs
```

Assumptions about the tree at `31194dff`, checked before the first
edit:

- `keystroke_over_a_session.rs` is the only core test file with a
  non-ignored test that compares two `Instant` timings
  (`grep -l Instant` over `core/` also finds `request_bounds.rs`,
  `editor_write_cost.rs`, `show_checkboxes_cost.rs`, `attachments.rs`
  and `bindings/flutter/src/actor.rs`).
- `note_rows_decoded` counts every note-row decode the engine makes,
  the count's walk and the tick's steps included (`engine.rs:722`,
  `:185`).
- A keystroke sent to the application restates the status, and the
  status runs `attachments_not_on_device` (`status.rs:121`).
- The note a shell holds open is never written into the note index
  (`storage.md:311`), so a count that skips the kept copy decodes the
  row.
- The guards' helpers (`keystrokes_with_ticks`,
  `keystrokes_with_the_count`, `ticks_median`, `windowed`) stay used
  by the ignored guards, so no dead-code lint appears.
- The pages listed under Analysis are the only ones that describe the
  two guards.

## Shared with work in flight

```yaml
T085 (ready): keystroke_over_a_session.rs (its new arms are in the
  Loro split, far from the guards; the module comment may change in
  both) and doc/toolbox.md's keystroke row paragraph. V8: T085
  rebases onto T088.
B136 (in progress): no shared file on the planned path. Its plan's
  step 4 runs "keystroke_over_a_session.rs's guard"; after T088 that
  guard runs with the row, not with cargo test. application_sync.rs
  is read only here.
B137 (in review): none.
T087 (ready): reads keystroke_over_a_session.rs and runs its row; does
  not edit it.
```

## Risks

- **The gate narrows to the mechanism.** A cost that grows with the
  session and is not a decode — the store's export, T085's subject —
  no longer turns `cargo test` red; only the row shows it, when
  someone runs it. The maintainer accepted this with V1; the row's
  "run it when …" list is what keeps it run.
- **A pin stays green under the bypass**, for example because the
  index or another path answers first. Step 3 covers it; the log says
  which bypass was used.
- **A guard fails in release at a low load.** That is a real finding
  about the code, not load: report it, never loosen the bound here.
- **A rebase onto T085** in the toolbox row's paragraph and the module
  comment. Both are prose; keep each task's sentences.
