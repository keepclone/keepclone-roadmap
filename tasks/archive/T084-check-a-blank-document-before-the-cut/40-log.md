# Log — T084

## Start

```yaml
branch: fix/T084-check-a-blank-document-before-the-cut
base:   2b7ba28 (main; B118 landed, for_editing in loro/document.rs;
        horizon.rs and map_record.rs as the plan read them)
status: the lead keeps 00-meta.yml's status; not edited here
```

## Baseline at 2b7ba28, before any edit

```yaml
cargo fmt --check: clean
cargo clippy --all-targets -- -D warnings: clean
grep is_empty / decode_import_blob_meta:
  map_record.rs:267 decode_import_blob_meta, :269 is_empty   # meta first
  horizon.rs:71 decode_import_blob_meta, :73 is_empty        # meta first
grep -rn decode_import_blob_meta core/crates: horizon.rs:71, map_record.rs:267
cairn context horizon.rs, traps: "Loro parks a checkpoint cut after
  missing history as pending" (one)
cargo test: 1200 passed, 0 failed, 46 ignored
```

## The case table at the base

T2 was written first and run against 2b7ba28's order: green, with one
row pinned otherwise than the plan wrote it (below). `reaches_cut`'s
own answer per row is read from `import`'s answer (an error only where
it is not `Some(true)`) and, for rows 4 and M2, from T1, which is red
at the base with `left: None, right: Some(true)` in both twins.

| # | test | `import` at base = after |
| --- | --- | --- |
| 1 | `a_local_export_keeps_the_history_a_delta_is_exported_from`, and every `from_local` in the suite | Ok |
| 2 | `a_compacted_row_opens_as_the_note_it_was_compacted_from` (new), `a_horizon_checkpoint_merges_a_delta_written_inside_the_horizon` | Ok |
| 3 | `a_delta_from_the_start_opens_into_a_blank_document` (new), `reopened_for_editing.rs` | Ok |
| 4 | `an_unreadable_row_leaves_a_blank_document_blank_to_open_a_good_one`, `an_unreadable_row_opens_nothing_from_local` (new; garbage, flipped byte, truncated), `a_checkpoint_that_is_no_checkpoint_opens_nothing` | MalformedBytes, still blank, then opens the good row |
| 5 | `a_blank_document_holding_a_waiting_delta_parks_a_checkpoint_too` (new) | **Ok {applied: false, pending: true}**, version still empty, no lines |
| 6 | `full_history_imports_a_checkpoint_cut_at_the_horizon` | Ok |
| 7 | `a_document_compacted_at_the_horizon_takes_that_checkpoint_as_nothing` (new) | Ok, nothing applied, version unchanged |
| 8 | `a_device_behind_the_cut_is_refused_the_horizon_checkpoint` | BehindCut |
| 9 | `a_document_holding_history_takes_another_devices_full_row` (new), every delta test | Ok |
| 10 | `bytes_that_are_no_delta_are_refused_and_change_nothing` | MalformedBytes |
| M1 | `a_blank_record_opens_from_a_cut` (new), `two_devices()` | Ok |
| M2 | `an_unreadable_row_leaves_a_blank_record_blank_to_open_a_good_one` (new), `bytes_that_are_no_row_of_a_record_are_refused` | MalformedBytes, still blank, then opens |
| M3, M4 | `a_record_holding_other_history_refuses_a_cut_and_takes_its_own_back` | Ok nothing applied; BehindCut |

**Row 5 answers otherwise than "as today" suggested, and is pinned as
it answers.** A blank document holding only a parked delta does not
open a horizon checkpoint: Loro parks it too (`Ok`, pending, nothing
applied). `can_reset_with_snapshot` asks `OpLog::is_empty`, which is
`dag.is_empty() && arena.can_import_snapshot()`, and the parked delta
has already registered its containers in the arena. Our version counts
only applied changes, so `reaches_cut` reads it as blank before and
after the reorder; the order changes nothing here. Whether a real path
reaches it (a fresh device given a delta before its checkpoint) is not
this task's: a finding.

Two test-design fixes on the way, neither a behaviour: a version is
compared with `same_version`, never as bytes (the compacted row's
encoding follows peer order); and row 5's first draft assumed the
checkpoint opens.

## Mutations

```yaml
T1, metadata read moved back above the blank check (both twins):
  a_blank_document_is_answered_without_reading_the_bytes FAILED
  a_blank_record_is_answered_without_reading_the_bytes FAILED
  (left: None, right: Some(true)); the "holding history" twins pass
T2, the blank check answering Some(true) for every document (`|| true`):
  a_device_behind_the_cut_is_refused_the_horizon_checkpoint FAILED
    left: Ok(ImportOutcome { applied: false, pending: true }),
    right: Err(BehindCut)                                   # row 8
  a_record_holding_other_history_refuses_a_cut_and_takes_its_own_back
    FAILED, left: Ok(applied: true), right: Err(BehindCut)  # M4
  every other test green
T2, the blank check inverted (`!is_empty()`):
  lib 4/4 FAILED; map_record 6 FAILED; sync_surface 17 FAILED, among
  them rows 2, 5, 7, 8 (every document opened from a shallow snapshot
  is refused BehindCut). Rows 6 and 9 stay green.
```

**Correction to the plan's expectation:** it said the inverted check
turns "rows 6-9" red. Inverting sends every document holding history
straight to `Some(true)` and every blank one to the metadata, so the
rows that go red are the blank ones given a shallow snapshot (2, 5, and
7 and M1-M4 through their setups) plus row 8; rows 6 and 9 answer
`Some(true)` either way and stay green. The mutation is still caught,
by more rows than the plan named.

## Measurement

Host: 12 CPUs, shared with another agent's builds; the load is read
beside each run. Release, `--test-threads=1`, the toolbox row.

```yaml
before (2b7ba28): load 10.3 at start, 3.7 at end; guard ratio 0.90
after, run 1: load 16.9 at start, 22.3 at end; guard ratio 1.02
  the shallow decode moved +100% at 1200-1600: load-bound, repeated
after, run 2: load 18.2 at start; guard FAILED at ratio 1.54
  ("a keystroke in the reopened note costs 1.54 times"): load-bound,
  the reorder only removes work; repeated
after, run 3: load 4.0 at start, 2.4 at end; guard ratio 0.91; all 6 ok
```

`from_local (a decode)`, µs, median of 50 (`where_the_store_spends_a_
keystroke_over_a_session`):

| keystrokes | 0 | 400 | 800 | 1200 | 1600 |
| --- | --- | --- | --- | --- | --- |
| fresh, before | 174.8 | 820.6 | 1529.3 | 2296.2 | 3017.2 |
| fresh, after (run 3) | 224.9 | 784.9 | 1417.6 | 2079.3 | 2892.7 |
| shallow, before | 209.8 | 841.2 | 1586.1 | 2273.3 | 3550.5 |
| shallow, after (run 3) | 179.0 | 752.7 | 1398.3 | 2125.7 | 2881.6 |

Reopen, µs at 400/800/1200/1600 (`where_a_reopened_session_spends_a_
keystroke`), before -> after (run 3):

```text
reopened by from_local           818 1573 2359 3050 -> 783 1541 2371 2974
reopened for editing            1026 1811 2812 3742 -> 933 1674 2398 3498
  the kept copy too             1072 1295 1493 1744 -> 923 1085 1245 1420
compacted, from_local            771 1469 2126 3013 -> 670 1281 1991 2750
compacted, for editing          1475 2628 4122 5326 -> 1345 2447 3576 5209
  the kept copy too             1524 2001 2522 4182 -> 2082 1801 2339 2998
```

The harness cannot reach the metadata read (keepclone-core does not
depend on loro), so its share was timed directly by a scratch probe in
keepclone-document's tests (`tests/T084-probe.rs`, run once in release
and deleted, never committed): the same row decoded and its metadata
read, interleaved, 50 each, at every mark; and the row's full updates
(what `for_editing` imports) imported into a blank LoroDoc and their
metadata read.

```text
fresh row           N=0    400    800   1200   1600
from_local (after)  109.9  871.8 1693.7 2586.8 3618.3
meta(snapshot)       45.1   49.5   63.6   81.9   97.9   share 41% 6% 4% 3% 3%
import(updates)      52.0  135.1  207.9  278.8  357.5
meta(updates)        28.5   47.2   62.2   76.6   91.5
shallow row
from_local (after)   80.6  860.2 1644.0 2526.3 3449.0
meta(snapshot)       21.5   47.1   63.9   83.5  102.8   share 27% 5% 4% 3% 3%
```

So a typed-in row's decode pays 3-6% for the read, inside the ±30%
band; the toolbox row cannot see it alone, and its before/after moves
(-4% to -19% past N=0) are mostly the load. A fresh row pays about
40%, and the full-row updates import of `for_editing` a quarter to a
half. V5: landed regardless, as the plan says. The figures are in the
trap (`document.md`, "Loro's blob metadata is a decode of the blob").

## Gate

The first full `cargo test` after the change failed one timing guard,
`a_tick_costs_the_same_late_in_a_session` ("the tick 5.20 ms -> 12.62
ms ... costs 2.43 times the first"), at load 16.2; run alone it passed,
and the full suite rerun passed: 1213 passed, 0 failed, 46 ignored (the
base's 1200 plus 4 unit tests and 9 integration tests). A tidy of two
tests' arrange lines after that rerun was followed by fmt, clippy and
the `sync_surface` binary again, all clean.

## Review (the lead's findings, applied)

- Rebased onto 1856b1a (T086 landed, keepclone-core only): no
  conflict. New tip 22b9660, the one commit amended.
- **F1, corrected:** "still blank" in rows 4 and M2 above does not
  exercise Loro's reset. All three unreadable rows (garbage, a flipped
  byte, a truncation) are refused by `parse_header_and_body`, garbage
  on the magic bytes and the other two on the xxh32 envelope checksum,
  before any decode. The reset after a decode that fails inside a
  valid envelope (`fast_snapshot.rs:250-254`) is read from the source,
  and no test reaches it: forging xxh32 is not worth a dependency. The
  trap now says so.
- **F2:** row 5 is a defect, filed by the lead as B143 ("Keep a note
  whole on a device that reads a surviving delta before its
  checkpoint", depends on T084; its fix flips the assertion). The
  test's comment and the trap's "'Blank' is an empty version…"
  paragraph say it is pinned as it answers today and that B143 fixes
  it. No code change.
- After: `cargo fmt --check` clean; `cargo test -p keepclone-document`
  421 passed, 0 failed, 0 ignored (16 binaries); `cairn context
  horizon.rs` lists both traps, "Loro parks a checkpoint cut after
  missing history as pending" and "Loro's blob metadata is a decode of
  the blob".
