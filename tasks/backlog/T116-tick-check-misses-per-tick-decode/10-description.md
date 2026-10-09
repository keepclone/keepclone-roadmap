# Stop the keystroke measurement's tick check passing when every tick decodes the open note

# Abstract

The keystroke measurement's tick check compares five sync ticks late in
a typing session with five early ones and fails above 2x, yet it passes
the regression it is named for: with every tick rebuilding the open
note from its stored bytes it read 1.39x (once a tick) and 1.20x (eight
times a tick) in release. A tick takes about 1 ms in release, so a busy
machine that adds about 1 ms to the late ticks fails it with the code
unchanged (2.08x at a load of 11 to 14). A developer running the
measurement gets a red that means load and a green that says nothing
about the tick; only the tests that count note rows decoded catch that
regression.

# Context

Terms:

- **The measurement row**: `doc/toolbox.md`'s
  `cargo test --release ... --test keystroke_over_a_session -- --ignored`
  row, file `core/crates/keepclone-core/tests/keystroke_over_a_session.rs`.
  A developer runs it when the status path, the kept copy, the sync
  pass, the transfer or the document encoding changes.
- **A tick**: the `SyncPass` and `TransferPass` the phone runs every
  five seconds while a note is typed in.
- **Decoding the open note**: rebuilding it from its stored row instead
  of reading the in-memory copy the core keeps of it (the kept copy).
- **The tick check**: `a_tick_costs_the_same_late_in_a_session`. The
  median of ticks 44-48 must be at most 2x the median of ticks 1-5, in
  a session of 1,650 keystrokes with a tick every 33.

## Found

In `T088`'s review round 1 (its `40-log.md`, "Review round 1,
2026-10-09", the signal). The reviewer ran the check under two of the
mutations `T088` used to show its decode-count tests red:

| Mutation | Note rows decoded a tick | Release | Debug |
| --- | --- | --- | --- |
| none (`T088`'s review, load 10.9 -> 9.1) | 0 | 1.03x, green | — |
| the transfer's walk does not use the kept copy (`transfer.rs`) | 1 | 1.39x, green | 1.12x, green |
| `kept_note_is_current` answers false (`engine.rs`) | 8 | 1.20x, green | 1.25x, green |

And `T088`'s executor ran the whole row in release with no mutation:
the tick check failed at 2.08x (1.23 -> 2.56 ms) at a load of 11.6,
13-14 over 5 and 15 minutes, and passed alone straight after at 1.13x
(load 10.3 -> 9.5).

What catches the decode is the three tests `T088` names in the row's
guard table, each an `assert_eq!` on a count: `account_sync.rs`'s
`a_tick_decodes_an_open_note_many_devices_wrote_not_at_all`,
`application_sync.rs`'s
`a_tick_that_moves_nothing_decodes_the_open_note_not_at_all`, and
`application_index.rs`'s
`a_tick_that_moves_nothing_decodes_no_note_row_once_filled`. Each went
red under both mutations above.

This was true before `T088`. `T088` only moved the check out of the
plain `cargo test` into the measurement row; the bound, the windows and
the setup are unchanged since `B117` added it.

## Why it passes (read, not measured)

A decode added to every tick is paid in ticks 1-5 and in ticks 44-48
alike. The ratio of the two windows rises only by how much more the
decode costs late in the session, when the note holds 1,600 more
keystrokes of history. So the check sees cost that grows over the
session, not cost that is there from the first tick. That fits the
figures above; no run split the tick into its steps to confirm it.

What the check can still catch, by that reading: a tick cost that grows
with the session and is not a decode, such as the store's export of
the row. `T088`'s plan, Risks, says no ordinary test holds that cost
now; the row is the only place it shows.

## Open questions

- **What the tick check becomes.** Options, not yet weighed:

  | Option | What it buys | Cost |
  | --- | --- | --- |
  | Remove it; the row keeps printing the tick figures (`what_a_tick_costs_while_typing` prints the note rows each tick decodes) | no red that means load; the decode pins already hold the claim | the growth that is not a decode (above) is then only printed, never asserted |
  | Keep it, and say what it catches: cost that grows over the session, not a decode; make it harder for load to fail (more ticks per window, the minimum rather than the median, or a bound set from runs at a known load) | keeps an assert on growth, which nothing else holds | a timing ratio still; how much load it then survives has to be measured |
  | Rebuild it to catch the decode: compare a tick with the note open against one with no note open, or assert the decode count the tick arm already records | the check matches its name | a decode count duplicates the pins; an open-against-closed timing is a new ratio a busy host can break |

  Leaning, for the preparer to test: the second, since the decode is
  held by the pins and the growth by nothing.
- **Whether the count check is the same.**
  `the_count_a_keystroke_runs_costs_the_same_late_in_a_session` went
  red at 13.83x under its own mutation in `T088`'s review, so it does
  catch its regression. Whether it also fails under load in release
  was not seen in `T088`'s runs; it is out of scope unless the preparer
  finds the same problem there.

## Related

- `T088` (in review): moved this check into the measurement row and
  wrote its `#[ignore]` reason and the row's guard table. This task
  starts from that text, so it depends on `T088`.
- `T085` (ready, v2.1): adds measurement arms to the same file and runs
  the row; its plan keeps the file's guards and bounds as they are. A
  rebase between the two is likely in the module comment and the
  toolbox row.

## Placement

None for now. v2.1 takes only work that loses data or blocks one of
its tasks, and this does neither: the decode it fails to catch is held
by the ordinary suite. The preparer of such a task would pick `v4`,
the first milestone after v2.1 that draws on code health (`E07`);
`v2.2` and `v3` are single-purpose. If the maintainer admits it to
v2.1, it goes after `T085`, the next task to run the row.

# Goal

The measurement row's tick check fails only for what it says it stands
for, and does not fail on a busy machine with the code unchanged; or it
is gone, and the row says which tests hold the tick's claim.

# Acceptance Criteria

1. The tick check is removed, or it fails under the regression its
   name and comment claim, shown by a release run with a mutation that
   breaks that claim.
2. If a timing check remains, five release runs of it by name, with
   the code unchanged and a load of 10 or more read beside each, are
   green; the runs and the loads are in the log.
3. The check's comment, the module comment and `doc/toolbox.md`'s
   guard table say what the check catches and what it does not, and
   name the decode-count tests for the decode; no page says the tick
   check catches a decode it passes.
4. The core gate in `core/CLAUDE.md` is clean.

# Evidence

At `T088`'s tip `9446ff21` (branch
`test/T088-busy-machine-fails-core-tests`):

- `core/crates/keepclone-core/tests/keystroke_over_a_session.rs:473`
  the tick check, bound 2.0; `:543` `keystrokes_with_ticks`, which
  times the sync pass and the transfer pass together; `:757`
  `ticks_median`, ticks 1-5 against `TICKS - 5..TICKS`; `:644-645`
  33 keystrokes a tick.
- `doc/toolbox.md:337`, the guard table's tick row, naming the three
  decode-count tests; `:339`, the advice to read a failing guard
  beside the load.
- `T088`'s `40-log.md`, "Review round 1": the mutations and the tick
  check's ratios under them. Outputs in the lead's scratchpad,
  `T088-review-guard-under-transfer-mutation.txt`,
  `T088-review-guard-under-refresh-mutation.txt`,
  `T088-review-guard-debug-under-transfer-mutation.txt`,
  `T088-review-guard-debug-under-refresh-mutation.txt`.
- `T088`'s `50-result.md`, Tests: the release row with the tick check
  at 2.08x, load 11-14, and its rerun at 1.13x.
- `T088`'s `30-plan.md`, Risks: a cost that grows and is not a decode
  is held by no ordinary test.
