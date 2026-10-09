# Result — T088

## Commit

Branch `test/T088-busy-machine-fails-core-tests`, cut from main
`eb990918`; tip `e29d5ae6`. Committed by the executor under the lead's
permission, for the task branch only.

```text
test(sync): keep a busy host from failing the core's ordinary test run

The two keystroke guards compared a late timing with an early one and
went red on a loaded host with the code unchanged: at loads of 9 to 30
they failed gates, and made a reviewer's mutation look caught.

Both are now ignored and assert when the keystroke measurement's row
runs them, as the reopen guard already did. Each claim stays in the
ordinary run through the tests that count note rows decoded, each seen
red with the kept copy bypassed. The toolbox and application-api pages
say so.

Closes T088
```

## Under a lead

The lead took over: `roady task ready` and `start`, the branch base
(main's hash, not `main` by name), `roady task review` (not run here),
and the commit (made here, under the lead's permission). Log and result
are left uncommitted in the store.

## Summary

Two `#[ignore]` attributes and comments in
`keystroke_over_a_session.rs`, and the pages that described the guards
as running in every `cargo test`. No new test: the existing
decode-count pins each went red under every bypass of the kept copy
that bears on its claim. No production code changed; four mutations of
it were run and reverted.

## Acceptance Criteria

1. **No non-ignored ratio of timings in the ordinary suite.**
   `the_count_a_keystroke_runs_costs_the_same_late_in_a_session` and
   `a_tick_costs_the_same_late_in_a_session` carry
   `#[ignore = "a ratio of timings a busy host breaks: doc/toolbox.md
   runs it"]`. On the base `eb990918` neither is ignored (`git diff
   eb990918` shows the two attributes added). The other `Instant` users
   (`request_bounds.rs`, `editor_write_cost.rs`,
   `show_checkboxes_cost.rs`, `attachments.rs`) are untouched (V5).
   The gate's count drops by two passed and rises by two ignored
   against main's 1581 / 55: 1579 passed, 0 failed, 57 ignored.
   In release, run by name with `--ignored`, all three guards assert
   and pass (load 12.2 before, 20.4 after): reopen 0.89 (bound 1.3),
   tick 2.43 -> 1.53 ms, 0.63 (bound 2.0), count 59 -> 66 us, 1.12
   (bound 2.0).
2. **Each claim held by a deterministic test, seen red with the kept
   copy bypassed.** Four mutations, each reverted; pins run with
   `--no-fail-fast` over `application_index`, `application_sync`,
   `account_sync`:

   | Mutation | Claim | Red |
   | --- | --- | --- |
   | `attachments_not_on_device`'s walker `kept: None` (`engine.rs`) | count | `a_steady_keystroke_decodes_no_note_row` 2 vs 0 |
   | `transfer_start`'s walker `kept: None` (`transfer.rs`) | tick | `a_tick_decodes_an_open_note_many_devices_wrote_not_at_all` [1, 1]; `a_tick_that_moves_nothing_decodes_the_open_note_not_at_all` 1; `a_tick_that_moves_nothing_decodes_no_note_row_once_filled` 1 |
   | `Sealer::kept_copy_of` answers `None` (`seal.rs`) | tick | the same three: [1, 1], 1, 1 |
   | `kept_note_is_current` answers false (`engine.rs`) | tick | the same three: [8, 8], 15, 14 |

   Each red is an `assert_eq!` on a count, so load cannot produce it.
   Outputs: scratchpad `T088-mutation-{count,transfer,seal,refresh}.txt`.
3. **The pages.** `doc/toolbox.md`'s keystroke row says the file's
   three guards assert only when the row runs them, with a table of
   each guard, its bound and the ordinary-suite tests that hold it, and
   says to read a failing guard beside `uptime` and rerun at a lower
   load (V7). The `cargo test` row lists the keystroke measurement and
   its guards among what is ignored and carries the rule (V6). The
   module comment and both guards' comments name their pins.
   `application-api.md`'s two passages say the guards assert only in
   the row and name the pins. A grep for "run in every `cargo test`"
   and the guard names over `*.md`, `*.rs`, `*.yml` finds no page
   that still says they run in the plain suite.
4. **Gates.** See Tests.

## Changes

- `core/crates/keepclone-core/tests/keystroke_over_a_session.rs`: the
  two guards ignored with a reason of their own (V4); their comments
  name the pins; the module comment says all three guards assert only
  in the row. Bounds, windows, setups and the reopen guard's reason are
  unchanged.
- `doc/toolbox.md`: the `cargo test` row's ignored list and V6's
  sentence; the keystroke row's guard table and V7's load advice.
- `core/doc/architecture/application-api.md`: the count's and the
  tick's passages on the guard.

## Tests

| Check | Answer | Output |
| --- | --- | --- |
| `cargo fmt --check` | clean | `T088-fmt.txt` |
| `cargo clippy --all-targets -- -D warnings` | clean | `T088-clippy.txt` |
| `cargo test --no-fail-fast` | 1579 passed, 0 failed, 57 ignored (main: 1581 / 55); load 17.7 during | `T088-test.txt` |
| release, the three guards by name | 3 passed; ratios 0.89, 0.63, 1.12; load 12.2 -> 20.4 | `T088-release-guards.txt` |
| release, the whole keystroke row | 12 passed, 1 failed: the tick guard, 2.08x (1.23 -> 2.56 ms), load 11.6 after, 13-14 over 5 and 15 min; reopen 0.45, count 0.58 | `T088-release-row.txt` |
| release, the tick guard alone, rerun | passed, 1.13x; load 10.3 -> 9.5 | `T088-release-tick-rerun1.txt` |

The row's one failure is the tick guard at a load of 11-14, green
alone straight after. In the same row the tick's measurements decode 0
note rows late in the session, and the gate's decode pins are green, so
it is the load failure this task moves out of the gate, met in the row
where V7's advice (read `uptime`, run again at a lower load) applies.
The bound was not loosened (Risks).
| `cairn context` on the test file | slice core/application, ADR-0038, no traps | — |
| `cairn adr check` | no findings | `T088-adr-check.txt` |
| `cairn arch check` | no findings | `T088-arch-check.txt` |
| T115's three awk greps | empty | — |

Output files are in the lead's scratchpad, prefixed `T088-`.

## Documentation

Updated as above. Left alone: ADRs (no decision changed),
`core/doc/architecture/storage.md`, `sync.md`, the reopen guard's own
comment and reason string.

## Follow-up

None filed.

Noticed: in release the tick guard's ticks are about 1 ms and each of
its two windows is five ticks, so one stall of a millisecond decides
the ratio. The row still fails it on a loaded host; it no longer fails
the gate.

Branch tip after the lead's doc commit and the rebase onto 743eb61b: 7284e180 (T088's own commit is e29d5ae6).
